import json
import os
import tempfile
from typing import Any, Dict, List, Optional

from facefusion.ai_control import protocol
from facefusion.metadata import get as get_metadata


ENDPOINTS =\
[
	{ 'method': 'GET', 'path': '/api/docs', 'description': '接口文档 JSON，含 markdown、tools、endpoints。查询 format=markdown 时返回原文。' },
	{ 'method': 'GET', 'path': '/api/ai-docs', 'description': '与 /api/docs 相同。' },
	{ 'method': 'GET', 'path': '/api/docs.md', 'description': '原始 Markdown，下载文件名为 API.md。' },
	{ 'method': 'GET', 'path': '/health', 'description': '存活检查。' },
	{ 'method': 'GET', 'path': '/api/status', 'description': '语言、路径、处理器和进度。' },
	{ 'method': 'GET', 'path': '/api/state', 'description': '状态。查询参数 keys 可重复；省略则返回全部。' },
	{ 'method': 'GET', 'path': '/api/features', 'description': '功能目录。查询参数 priority 可选 P0、P1、P2。' },
	{ 'method': 'GET', 'path': '/api/jobs', 'description': '任务列表。查询参数 status 可选。' },
	{ 'method': 'GET', 'path': '/api/choices', 'description': '某个状态键的合法值。查询参数 key 必填。' },
	{ 'method': 'GET', 'path': '/mcp/sse', 'description': 'SSE。首个事件是 endpoint，数据为 /mcp，之后心跳。' },
	{ 'method': 'POST', 'path': '/mcp', 'description': '一条 MCP JSON-RPC。方法有 initialize、ping、tools/list、tools/call、resources/list、resources/read。' },
	{ 'method': 'POST', 'path': '/api/call', 'description': '调用一个工具。正文是 {"name","arguments"}。' }
]


def canonical_markdown_path() -> str:
	return os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'docs', 'ai-control', 'API.md'))


def http_is_running() -> bool:
	from facefusion.ai_control.transport import current_http_base

	return current_http_base() is not None


def public_docs_url() -> str:
	from facefusion.ai_control.transport import current_http_base

	base = current_http_base() or 'http://127.0.0.1:7861'
	return base.rstrip('/') + '/api/docs'


def render_markdown(tools : Optional[List[Dict[str, Any]]] = None) -> str:
	if tools is None:
		tools = protocol.tool_definitions()

	parts =\
	[
		_intro().rstrip(),
		_endpoint_table().rstrip(),
		_calling().strip(),
		_tools_markdown(tools).strip(),
		_resources_markdown().strip()
	]
	return '\n\n'.join(parts).rstrip() + '\n'


def catalog(base_url : Optional[str] = None) -> Dict[str, Any]:
	tools = protocol.tool_definitions()
	markdown = render_markdown(tools)
	root = base_url.rstrip('/') if base_url else None
	version = get_metadata('version') or '0'

	return\
	{
		'ok': True,
		'name': 'facefusion',
		'version': version,
		'markdown': markdown,
		'tools': tools,
		'endpoints': ENDPOINTS,
		'resources': protocol.RESOURCES,
		'docs_url': (root + '/api/docs') if root else None,
		'markdown_url': (root + '/api/docs.md') if root else None,
		'openapi': _openapi(root, tools, version)
	}


def export_api_markdown(path : Optional[str] = None) -> str:
	target = path or canonical_markdown_path()
	text = render_markdown()

	try:
		_write_if_changed(target, text)
		return target
	except OSError:
		fallback = os.path.join(tempfile.gettempdir(), 'facefusion-API.md')
		_write_if_changed(fallback, text)
		return fallback


def _write_if_changed(path : str, text : str) -> None:
	folder = os.path.dirname(path)

	if folder:
		os.makedirs(folder, exist_ok = True)

	existing = ''

	if os.path.isfile(path):
		with open(path, encoding = 'utf-8') as handle:
			existing = handle.read().replace('\r\n', '\n')

	if existing == text:
		return

	with open(path, 'w', encoding = 'utf-8', newline = '\n') as handle:
		handle.write(text)


def _intro() -> str:
	return """# FaceFusion AI 控制接口

这份文档同时给人读，也给别的 AI 拉取。工具表每次从当前进程的 `tool_definitions()` 生成，和 MCP `tools/list` 是同一份。状态键很多，而且随本机 ffmpeg、推理后端变化，所以不在这里展开；用 `list_features` 和 `list_choices` 现查。

## 给其他 AI

FaceFusion 用 `--ai-http` 启动后，直接 GET，不要等人把文件贴进对话：

- `GET http://127.0.0.1:7861/api/docs`：JSON。字段 `markdown` 是本文，`tools` 是名称、说明和 `inputSchema`，另外有 `endpoints`、`resources`、`openapi`。
- `GET http://127.0.0.1:7861/api/ai-docs`：与 `/api/docs` 相同。
- `GET http://127.0.0.1:7861/api/docs.md`：原始 Markdown，响应头带 `Content-Disposition: attachment; filename="API.md"`。
- `GET /api/docs?format=markdown`，或请求头 `Accept: text/markdown`：只要 Markdown 正文。

主机和端口以实际启动参数为准。界面「关于」页会写出当前可复制的地址。设置了 `--ai-token` 时，加上 `Authorization: Bearer <token>`。

读完后用 `POST /api/call` 调工具。不要猜枚举值。`dry_run=true` 只检查素材和队列，不加载模型，也不做推理。

## 启动

界面和接口在同一个进程里，写入的状态就是界面下一次处理会读到的状态：

```text
python facefusion.py run --ai-http --ai-port 7861
```

只有接口、没有界面：

```text
python facefusion.py mcp --ai-http --ai-port 7861
```

stdio MCP 没有 HTTP 文档地址：

```text
python facefusion.py mcp
```

默认只绑定 `127.0.0.1`。`--ai-host` 改成其他地址时，同时设置 `--ai-token`，并且只放在可信网络里。

## HTTP
"""


def _calling() -> str:
	return """
## 调用

快捷方式，成功时 `ok` 为 true，结果在 `result`：

```json
POST /api/call
{"name":"get_status","arguments":{}}
```

同一条调用写成 MCP JSON-RPC，发到 `POST /mcp`：

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_status","arguments":{}}}
```

stdio 是一行一个 JSON-RPC，日志只写 stderr。

先 `list_features` 看有哪些键，再 `list_choices` 看某个键允许的值，然后 `set_option` 或下表里的快捷工具写入。确认素材和模型就绪后，再把 `dry_run` 设为 false。

约束：

- `delete_jobs` 必须 `confirm=true`。
- `quit` 默认只停 AI 接口。`terminate_app=true` 才退出整个 FaceFusion。
- `download_models` 在 `execute=false` 时不访问网络。
- 写入会同时更新 cli 和 ui 两份状态。已经打开的 Gradio 控件不会因此自己改外观。
- 独立的 `mcp` 进程不能遥控另一个已经打开的界面进程。要控制正在看的界面，用那个界面进程上的 `--ai-http`。
"""


def _endpoint_table() -> str:
	lines = [ '| 方法 | 路径 | 作用 |', '| --- | --- | --- |' ]

	for item in ENDPOINTS:
		lines.append('| {method} | `{path}` | {description} |'.format(method = item['method'], path = item['path'], description = item['description']))

	return '\n'.join(lines)


def _tools_markdown(tools : List[Dict[str, Any]]) -> str:
	lines =\
	[
		'## 工具',
		'',
		'共 {count} 个。下面的说明和 inputSchema 来自当前进程，调用时把对象作为 `arguments`。'.format(count = len(tools)),
		''
	]

	for tool in tools:
		lines.append('### {name}'.format(name = tool['name']))
		lines.append('')
		lines.append(str(tool['description']))
		lines.append('')
		lines.append('```json')
		lines.append(json.dumps(tool['inputSchema'], ensure_ascii = False, indent = 2))
		lines.append('```')
		lines.append('')

	return '\n'.join(lines)


def _resources_markdown() -> str:
	lines = [ '## 资源', '', '用 MCP `resources/read` 读取，`uri` 如下。', '' ]

	for item in protocol.RESOURCES:
		lines.append('- `{uri}`：{description}'.format(uri = item['uri'], description = item['description']))

	lines.append('')
	return '\n'.join(lines)


def _openapi(base_url : Optional[str], tools : List[Dict[str, Any]], version : str) -> Dict[str, Any]:
	paths : Dict[str, Any] = {}

	for item in ENDPOINTS:
		operation =\
		{
			'summary': item['description'],
			'responses':
			{
				'200': { 'description': item['description'] }
			}
		}
		paths.setdefault(item['path'], {})[item['method'].lower()] = operation

	document : Dict[str, Any] =\
	{
		'openapi': '3.0.3',
		'info':
		{
			'title': 'FaceFusion AI control',
			'version': version
		},
		'paths': paths,
		'x-tools': tools
	}

	if base_url:
		document['servers'] = [ { 'url': base_url } ]

	return document
