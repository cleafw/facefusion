import json
import os
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from facefusion import state_manager, translator
from facefusion.ai_control import docs as api_docs
from facefusion.ai_control.protocol import tool_definitions
from facefusion.ai_control.transport import clear_http_base, start_background


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse = True)
def project_root():
	previous = os.getcwd()
	os.chdir(ROOT)
	yield
	os.chdir(previous)


@pytest.fixture
def api_server(tmp_path):
	server, thread = start_background('127.0.0.1', 0, jobs_path = str(tmp_path / 'jobs'))
	base = 'http://127.0.0.1:{port}'.format(port = server.server_address[1])

	try:
		yield base
	finally:
		try:
			server.shutdown()
		except Exception:
			pass

		thread.join(5)
		server.server_close()
		clear_http_base()


def _get(url, accept = None, token = None):
	headers = {}

	if accept:
		headers['Accept'] = accept

	if token:
		headers['Authorization'] = 'Bearer ' + token

	request = urllib.request.Request(url, headers = headers)

	with urllib.request.urlopen(request, timeout = 60) as response:
		return response.status, dict(response.headers.items()), response.read()


def test_markdown_matches_live_tools_and_canonical_file() -> None:
	tools = tool_definitions()
	markdown = api_docs.render_markdown()

	assert markdown.startswith('# FaceFusion AI 控制接口\n')
	assert 'POST /api/call' in markdown
	assert 'GET http://127.0.0.1:7861/api/docs' in markdown
	assert '共 {count} 个'.format(count = len(tools)) in markdown

	for tool in tools:
		assert '\n### {name}\n'.format(name = tool['name']) in markdown

	path = Path(api_docs.export_api_markdown())
	assert path == Path(api_docs.canonical_markdown_path())
	assert path.read_text(encoding = 'utf-8').replace('\r\n', '\n') == markdown
	assert api_docs.http_is_running() is False
	assert api_docs.public_docs_url() == 'http://127.0.0.1:7861/api/docs'


def test_http_docs_catalog_and_markdown_download(api_server) -> None:
	status, headers, raw = _get(api_server + '/api/docs')
	assert status == 200
	assert 'application/json' in headers['Content-Type']
	payload = json.loads(raw.decode('utf-8'))
	names = [ item['name'] for item in payload['tools'] ]
	assert payload['ok'] is True
	assert names == [ item['name'] for item in tool_definitions() ]
	assert payload['markdown'] == api_docs.render_markdown()
	assert payload['docs_url'] == api_server + '/api/docs'
	assert payload['markdown_url'] == api_server + '/api/docs.md'
	assert payload['openapi']['openapi'] == '3.0.3'
	assert payload['openapi']['paths']['/api/call']['post']['summary']
	assert { item['path'] for item in payload['endpoints'] } >= { '/api/docs', '/api/docs.md', '/api/call' }
	assert 'get_status' in payload['markdown']

	alias = json.loads(_get(api_server + '/api/ai-docs')[2].decode('utf-8'))
	assert [ item['name'] for item in alias['tools'] ] == names

	status, headers, raw = _get(api_server + '/api/docs.md')
	assert status == 200
	assert headers['Content-Type'].startswith('text/markdown')
	assert 'API.md' in headers['Content-Disposition']
	assert raw.decode('utf-8') == api_docs.render_markdown()

	plain = _get(api_server + '/api/docs?format=markdown')
	assert plain[1]['Content-Type'].startswith('text/markdown')
	assert 'Content-Disposition' not in plain[1]
	assert plain[2].decode('utf-8').startswith('# FaceFusion AI 控制接口')

	accepted = _get(api_server + '/api/docs', accept = 'text/markdown')
	assert accepted[2].decode('utf-8') == api_docs.render_markdown()
	assert api_docs.public_docs_url() == api_server + '/api/docs'


def test_docs_require_token_when_configured(tmp_path) -> None:
	server, thread = start_background('127.0.0.1', 0, jobs_path = str(tmp_path / 'jobs'), token = 'secret-token')
	base = 'http://127.0.0.1:{port}'.format(port = server.server_address[1])

	try:
		with pytest.raises(urllib.error.HTTPError) as caught:
			_get(base + '/api/docs')

		assert caught.value.code == 401
		status, _headers, raw = _get(base + '/api/docs.md', token = 'secret-token')
		assert status == 200
		assert b'get_status' in raw
	finally:
		try:
			server.shutdown()
		except Exception:
			pass

		thread.join(5)
		server.server_close()
		clear_http_base()


def test_about_page_has_view_copy_and_download() -> None:
	import gradio

	from facefusion.uis.components import about

	translator.set_language('zh')
	state_manager.init_item('language', 'zh')
	state_manager.init_item('config_path', str(ROOT / 'facefusion.ini'))
	clear_http_base()

	with gradio.Blocks() as demo:
		about.render()
		about.render_page()
		about.listen()

	labels = []
	values = []

	for block in demo.blocks.values():
		label = getattr(block, 'label', None)
		value = getattr(block, 'value', None)

		if isinstance(label, str):
			labels.append(label)

		if isinstance(value, str):
			values.append(value)

	joined = '\n'.join(labels + values)
	assert '查看接口文档' in joined
	assert '复制文档地址' in joined
	assert '下载接口文档' in joined
	assert 'http://127.0.0.1:7861/api/docs' in joined
	assert 'run --ai-http' in joined
	assert 'mcp --ai-http' in joined
	assert about.DOCS_PANEL is not None
	assert about.DOCS_PANEL.visible is False

	opened, panel, body = about.show_api_docs(False)
	assert opened is True
	assert 'get_status' in str(body)
	assert 'visible' in str(panel).lower() or getattr(panel, 'get', lambda *_args : None)('visible') is not False
	assert about.mark_docs_copied('http://127.0.0.1:7861/api/docs') == '已复制'
	assert translator.get('about.docs_view') == '查看接口文档'
	translator.set_language('en')
	assert translator.get('about.docs_view') == 'View API docs'
	assert translator.get('about.docs_copy') == 'Copy docs URL'
	assert translator.get('about.docs_download') == 'Download API docs'
	translator.set_language('zh')
