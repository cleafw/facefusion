# AI 控制架构

代理不点击 Gradio。它通过 MCP 工具或同进程 HTTP 调用 `facefusion.ai_control.service`，由服务校验取值并写入 `state_manager`。处理、任务和下载仍走现有的 `core`、`job_manager` 和 `job_runner`。

## 会话

有两种进程，内存互不相通：

1. **独立控制进程**。`python facefusion.py mcp` 或 `python -m facefusion.ai_control`。进程用 CLI 默认值初始化自己的状态，`command` 为 `mcp`。适合无界面代理。
2. **嵌在界面里的 HTTP**。`python facefusion.py run --ai-http`。接口和 Gradio 同进程。`embedded=true` 时，读取优先看 `ui` 状态，这样能看见界面刚刚改过、但还没同步到 `cli` 的值。

写入时两份状态一起更新。界面下一次真正执行（即时运行、任务步骤）读的是 `ui` 状态；独立进程读的是 `cli` 状态。因为写入是双份的，两边一致。

已打开的 Gradio 控件不会因为接口改了状态就自己变样子。这是明确的非目标。代理要的是下一次处理使用新参数，而不是去刮 DOM。

## 组件

| 模块 | 职责 |
| --- | --- |
| `catalog.py` | 功能目录：状态键、类型、合法值、UI/CLI 出处、优先级 |
| `service.py` | 校验、写入、任务、预览计划、dry-run、下载开关 |
| `protocol.py` | MCP JSON-RPC：`initialize`、`tools/list`、`tools/call`、`resources/*`、`ping` |
| `docs.py` | 从工具表生成接口文档：Markdown、JSON 目录、`docs/ai-control/API.md` |
| `transport.py` | stdio 换行 JSON，以及本机 HTTP |
| `core.py` / `program.py` | 新命令 `mcp`，以及 `run --ai-http` |

stdio 使用一行一个 JSON 对象，也接受 `Content-Length` 头。日志只写 stderr。HTTP 提供：

- `POST /mcp`：一条 JSON-RPC
- `GET /mcp/sse`：先发 `event: endpoint`，`data: /mcp`，再心跳
- `GET /health`、`GET /api/status|state|features|jobs|choices`
- `POST /api/call`：`{"name","arguments"}`
- `GET /api/docs` 与 `GET /api/ai-docs`：文档 JSON（`markdown`、`tools`）。`GET /api/docs.md` 是 Markdown 文件。详见 `05-docs-access.md`。

默认绑定 `127.0.0.1:7861`。端口可用 `--ai-port` 或 `--port` 修改。

## 工具与资源

工具是动作，资源是只读快照。

| 资源 | 内容 |
| --- | --- |
| `facefusion://status` | 语言、路径、处理器、进度 |
| `facefusion://state` | 全部功能键的当前值 |
| `facefusion://features` | 目录 |
| `facefusion://jobs` | 四个状态目录中的任务 |

P0/P1 都通过下列工具覆盖，不必为每个滑条单独发明工具：`set_option` / `set_options` 写任意目录键；`set_language`、`set_processors`、`set_source`、`set_target`、`set_output`、`set_face_swapper_model`、`set_ui`、`set_execution`、`set_batch_patterns` 是常用快捷方式。`get_status`、`get_state`、`list_features`、`list_choices` 用于观察。`plan_preview`、`plan_batch`、`run_instant`、`run_batch`、`run_job`、`retry_job` 执行或只做计划。任务工具对应现有 `job-*` 命令。`download_models` 在 `execute=false` 时不访问网络。`quit` 默认只停 AI 服务。

`face_detector_size` 与 `face_swapper_pixel_boost` 的合法值依赖当前模型。模型切换后，若旧值不合法，检测尺寸改为新型号的最后一档，像素提升改为第一档。

## 安全

- 默认只听环回地址。
- 若 `--ai-host` 不是 `127.0.0.1`、`localhost` 或 `::1`，启动时向 stderr 警告：接口默认没有登录。
- HTTP 可用 `--ai-token` / `--token`。设置后，请求必须带 `Authorization: Bearer <token>`。stdio 是本机子进程，不使用该令牌。
- `delete_jobs` 必须 `confirm=true`。
- `terminate_app=true` 才会走界面的退出线程。普通 `quit` 不调用 `os._exit`。
- 不把 `.assets/models` 纳入本功能的版本管理。

## 非目标

- 不刮 Gradio DOM，也不保证下拉框即时刷新。
- 不在接口里启动摄像头推流或基准循环。
- 不绕过现有的内容检查和处理器 `pre_check`。真正执行时仍走 `process_step`。
- 不默认下载模型，也不在自动化测试里跑完整推理。
- 独立 MCP 进程不能遥控另一个已经打开的界面进程。要遥控正在看的界面，必须用那个界面进程上的 `--ai-http`。
