# AI 控制验收要求

下列条款是实现和自动化测试的合同。测试必须向真实的 MCP HTTP 或 stdio 发请求，再核对返回值以及 `state_manager` 或任务文件。不接受只调用被替换掉的假服务。

## 传输

- AC-T1：`POST /mcp` 的 `initialize` 返回 `protocolVersion`、`serverInfo.name=facefusion`，以及 tools/resources 能力。
- AC-T2：`tools/list` 的名称顺序与实现登记的 39 个工具一致，且包含 `set_language`、`set_processors`、`set_face_swapper_model`、`run_instant`、`list_jobs`、`quit`。
- AC-T3：`tools/call` 成功时 `isError=false`，`content[0].text` 与 `structuredContent` 是同一份 JSON。
- AC-T4：非法参数返回 `isError=true` 和 `error.code`，而不是把异常抛出进程。
- AC-T5：stdio 子进程完成 initialize、写入、读回和 quit，退出码为 0。stdout 只有 JSON。
- AC-T6：`GET /mcp/sse` 首个事件是 `event: endpoint`，数据为 `/mcp`。
- AC-T7：`POST /api/call` 与 `GET /api/status` 调用同一服务。
- AC-T8：设置 bearer token 后，无令牌请求返回 401，带令牌的 `ping` 成功。
- AC-T9：`quit` 且 `terminate_app=false` 后，HTTP 端口停止接受连接，测试进程本身不退出。

## 状态

- AC-S1：`list_features` 覆盖 `StateKey` 的每一个键，以及每个处理器的模型键。
- AC-S2：`set_language` 同时写入 `cli` 和 `ui`，并切换翻译器。`persist=false` 不改 `facefusion.ini` 的修改时间。
- AC-S3：`set_processors`、`set_source`、`set_target`、`set_output` 读回的值与写入一致。
- AC-S4：换到 `simswap_unofficial_512` 时，像素提升若不再合法，变为 `512x512`。再设置 `inswapper_128`、`128x128` 和权重 `0.5` 后三者同时生效。
- AC-S5：`face_detector_score=0.65` 成功；`0.51` 被拒绝且原值保持 `0.65`。单个整数边距展开为四元组。
- AC-S6：`set_theme` 的 `light` 出现在 `get_status`，且不回写 ini。
- AC-S7：`set_ui` 能设置工作流、预览和摄像头模式；`preview_frame=3` 可被 `plan_preview` 读到。
- AC-S8：`set_execution` 只能使用 `list_choices` 给出的本机后端，并能设置线程数与显存策略。

## 计划与任务

- AC-J1：对已存在的 png 源和目标，`plan_preview` 与 `run_instant(dry_run=true)` 返回 `ready=true`、`executed=false`，且不创建任务文件。
- AC-J2：`plan_batch` / `run_batch(dry_run=true)` 按通配展开步骤，不提交任务。
- AC-J3：`create_job`、`add_job_step`、`insert_job_step`、`remove_job_step`、`remix_job_step`、`submit_job` 后，任务出现在 `queued`。
- AC-J4：`run_job(dry_run=true)` 报告该任务在队列中，并保持队列不变。失败重试的 dry-run 对仍在队列中的任务返回不匹配。
- AC-J5：`delete_jobs` 不带 `confirm=true` 时拒绝。`delete_job` 之后队列中不再有该任务。
- AC-J6：`download_models(execute=false)` 只保存 `lite` 与提供者，不把下载标记为已执行。
- AC-J7：`stop_processing` 把进程状态设为 `stopping`。`clear_temp` 返回成功且不删除源文件。
- AC-J8：`resources/read facefusion://status` 能读到当前语言。

## 明确不做的通过条件

完整换脸推理、模型下载和摄像头推流不作为本次自动化通过条件。`dry_run=false` 或 `execute=true` 会进入现有处理代码，调用方需要自行保证模型和素材就绪。
