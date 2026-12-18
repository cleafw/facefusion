# AI 控制测试报告

结论：**PASS**。3 项测试全部通过。测试调用的是真实 HTTP MCP 和 stdio 子进程，不是替换掉的假服务。

命令：

```text
E:\Environment\Conda\miniconda3\python.exe -m pytest tests/test_ai_control.py -v --tb=line
```

环境：Python 3.12.4，pytest 9.2.0。运行前把项目启动脚本使用的 `ffmpeg` 放进 PATH。

结果：

```text
tests/test_ai_control.py::test_http_mcp_drives_state PASSED
tests/test_ai_control.py::test_http_token_and_quit PASSED
tests/test_ai_control.py::test_stdio_mcp_roundtrip PASSED
3 passed in 3.78s
```

覆盖的验收点：

| 测试 | 实际做了什么 | 结果 |
| --- | --- | --- |
| `test_http_mcp_drives_state` | `POST /mcp`：initialize、tools/list、设置语言/处理器/源/目标/输出/换脸模型、拒绝非法阈值、主题、预览、执行后端、dry-run 即时运行和批量计划、任务创建到删除、下载计划、停止、资源读取、REST `/api/call`、SSE endpoint。并核对 `cli` 与 `ui` 两份状态，且 `facefusion.ini` 修改时间不变 | PASS |
| `test_http_token_and_quit` | 无令牌返回 401；带 Bearer 的 `ping` 成功；`quit` 后端口不再接受连接 | PASS |
| `test_stdio_mcp_roundtrip` | 子进程 `python -m facefusion.ai_control`：initialize、`set_processors`、`get_state` 读到 `command=mcp`、`quit` 后退出码 0 | PASS |

未执行：`run_instant(dry_run=false)` 和 `download_models(execute=true)`。本次没有加载换脸模型，也没有下载。这两条路径仍接到现有的 `process_step` 和 `download_models`，需要素材与模型就绪后再人工跑。

测试期间向该 Conda 环境安装了 pytest 9.2.0，并把已有的 pluggy 从 1.0.0 升到了 1.7.0。这是测试运行器的依赖，不是 FaceFusion 运行依赖。
