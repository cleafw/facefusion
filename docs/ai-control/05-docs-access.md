# 接口文档怎么给人和别的 AI

## 状态

已采用。

## 背景

人和别的 AI 都要能看到同一份控制接口说明。只在仓库里放一份手写 Markdown，工具一改就会和 `protocol.py` 分叉，而且另一个 AI 无法自己来取。

## 决定

唯一生成器是 `facefusion.ai_control.docs`。用法、启动方式和约束写在生成器里；工具名称、说明和 `inputSchema` 每次从 `tool_definitions()` 展开，和 MCP `tools/list` 相同。

仓库里的 `docs/ai-control/API.md` 是这份生成结果的快照。HTTP 和关于页不另维护第二份正文。

三个入口：

1. **查看。** 关于页的「查看接口文档」在本进程里渲染 Markdown。不要求 AI HTTP 已经启动。
2. **给其他 AI 的地址。** `GET /api/docs`（别名 `GET /api/ai-docs`）返回 JSON：`markdown`、`tools`、`endpoints`、`resources`、`openapi`。`GET /api/docs?format=markdown` 或 `Accept: text/markdown` 只返回 Markdown。关于页展示并复制这个 URL。
3. **下载。** 关于页「下载接口文档」保存 `API.md`。`GET /api/docs.md` 返回同一份原文，并带附件文件名。

没开 `--ai-http` 时，查看和下载仍然走进程内的生成器。页面会说明：实时地址要 `python facefusion.py run --ai-http` 或 `python facefusion.py mcp --ai-http`。默认写成 `http://127.0.0.1:7861/api/docs`；端口或主机不同时，关于页写实际绑定地址。

文档接口和其余 HTTP 使用同一套限制：默认只听环回地址；设置了 `--ai-token` 就必须带 `Authorization: Bearer <token>`。

## 不采用

- 只维护静态 README，让人把文件贴给另一个 AI。对方不能自己 GET。
- 让关于页跨域去请求 7861。生成器就在界面进程里，HTTP 没开也能看、也能下载。
- 把全部状态键写进文档。合法值随模型和本机 ffmpeg 变化，调用方用 `list_features` 和 `list_choices` 现查。
