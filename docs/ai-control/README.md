# 用 AI 驱动 FaceFusion

接口是加在现有界面旁边的。`run` 不加参数时，界面和以前一样。状态以 `state_manager` 为准，不通过点击页面来改。

设计、清单和验收见同目录的 `01` 到 `05`。给人看的工具说明是 `API.md`，由 `facefusion.ai_control.docs` 从当前工具表生成。

## 启动

在仓库根目录执行。

只给代理一条 stdio MCP 通道：

```text
python facefusion.py mcp
```

或：

```text
python -m facefusion.ai_control --jobs-path .jobs
```

本机 HTTP（JSON-RPC 在 `POST /mcp`，默认 `127.0.0.1:7861`）：

```text
python facefusion.py mcp --ai-http --ai-port 7861
python -m facefusion.ai_control --http --port 7861
```

界面和接口同一个进程，代理改的状态就是界面下次处理会读到的状态：

```text
python facefusion.py run --ai-http --ai-port 7861
```

stdio 和 HTTP 一起开：

```text
python facefusion.py mcp --ai-http --ai-stdio
```

可选令牌只保护 HTTP：

```text
python facefusion.py mcp --ai-http --ai-token change-me
```

请求头：`Authorization: Bearer change-me`。

默认只绑定环回地址。把 `--ai-host` 改成 `0.0.0.0` 或其他网卡地址时，没有令牌的接口等同于把本地处理能力暴露到网络上。需要对外时同时设置令牌，并且只放在可信网络里。

## 接口文档

三个入口用的是同一份正文。

- 关于页：查看接口文档、复制文档地址、下载接口文档。没开 AI HTTP 时，查看和下载仍然可用。
- 其他 AI：`GET http://127.0.0.1:7861/api/docs`。JSON 里有 `markdown` 和 `tools`。别名是 `/api/ai-docs`。
- 下载原文：`GET http://127.0.0.1:7861/api/docs.md`，或关于页的下载按钮，得到 `API.md`。

设置了 `--ai-token` 时，文档接口同样要带 `Authorization: Bearer <token>`。

## 代理调用示例

stdio 每行一条 JSON-RPC。

```json
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{}}}
{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"set_language","arguments":{"language":"zh"}}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"set_processors","arguments":{"processors":["face_swapper"]}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"set_source","arguments":{"paths":["D:/media/source.png"]}}}
{"jsonrpc":"2.0","id":5,"method":"tools/call","params":{"name":"set_target","arguments":{"path":"D:/media/target.png"}}}
{"jsonrpc":"2.0","id":6,"method":"tools/call","params":{"name":"set_output","arguments":{"path":"D:/media/output.png"}}}
{"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"set_face_swapper_model","arguments":{"model":"inswapper_128","pixel_boost":"128x128"}}}
{"jsonrpc":"2.0","id":8,"method":"tools/call","params":{"name":"run_instant","arguments":{"dry_run":true}}}
```

HTTP 把同一条 JSON 发到 `http://127.0.0.1:7861/mcp`。快捷方式是 `POST /api/call`，正文 `{"name":"get_status","arguments":{}}`。

先用 `list_features` 和 `list_choices` 看某个键允许什么值，再用 `set_option` 写入。`dry_run=true` 只检查素材和任务队列，不会加载模型。确认素材和模型都就绪后，再把 `dry_run` 设为 `false`。

`quit` 默认只关掉 AI 服务。只有 `terminate_app=true` 才会请求退出整个 FaceFusion。

## 测试

用本仓库平时启动界面的 Python，并保证 `ffmpeg` 在 PATH 中：

```text
python -m pytest tests/test_ai_control.py -q
```

测试会启动真实 HTTP 和 stdio 进程，调用工具并核对状态与任务文件。它使用 dry-run，不下载模型，也不跑完整推理。
