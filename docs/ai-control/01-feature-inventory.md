# FaceFusion 功能清单

本文给 AI 控制接口做盘点。运行时目录以 `list_features` 为准，状态真源是 `state_manager`（`cli` / `ui` 两份内存）。优先级：P0 必须能由代理完成一次换脸准备和任务编排，P1 覆盖其余处理选项，P2 是界面或基准类能力。

通用入口：

| 功能 | 优先级 | UI | CLI | 状态键 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 图形界面 | P0 | `facefusion/uis/layouts/default.py` | `run` | `command=run` | 现有 Gradio 界面保持可用 |
| 无界面处理 | P0 | 即时运行按钮最终走同一处理 | `headless-run` | 步骤参数 | 代理用 `run_instant`，默认可 dry-run |
| 批量处理 | P1 | 无独立页 | `batch-run` | `source_pattern` `target_pattern` `output_pattern` | `plan_batch` / `run_batch` |
| 下载模型 | P1 | `uis/components/download.py` | `force-download` | `download_scope` `download_providers` | 默认只改参数，`execute=true` 才下载 |
| 基准测试 | P2 | `uis/layouts/benchmark.py` | `benchmark` | `benchmark_*` | 可改参数；接口不直接跑基准循环 |
| 任务列表与编辑 | P0 | `job_list.py` `job_manager.py` `job_runner.py` | `job-*` | `jobs_path` 及任务文件 | 见任务表 |
| AI 控制服务 | P0 | 不占用现有按钮 | `mcp`，或 `run --ai-http` | `command=mcp`（独立进程） | 新增，不替换 UI |
| 退出 | P0 | `uis/components/quit.py` | 关闭进程 | 无 | `quit` 默认只停 AI 服务 |

## 路径与素材

| 功能 | 优先级 | UI | CLI | 状态键 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 配置文件 | P1 | `facefusion.ini` | `--config-path` | `config_path` | 语言/主题 persist 才回写，且会重排 ini |
| 临时目录 | P1 | `temp_frame.py` | `--temp-path` | `temp_path` | `clear_temp` 只删当前目标的临时帧目录 |
| 任务目录 | P0 | 任务面板 | `--jobs-path` | `jobs_path` | 其下有 drafted/queued/completed/failed |
| 源文件 | P0 | `source.py` | `--source-paths` | `source_paths` | 换脸、对口型需要；可清空 |
| 目标文件 | P0 | `target.py` | `--target-path` | `target_path` | 图片或视频 |
| 输出路径 | P0 | `output.py` | `--output-path` | `output_path` | 文件或目录 |

## 人脸检测、关键点、选择、跟踪、遮罩

| 功能 | 优先级 | UI | CLI | 状态键 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 检测模型 | P0 | `face_detector.py` | `--face-detector-model` | `face_detector_model` | many / retinaface / scrfd / yolo_face / yunet |
| 检测尺寸 | P0 | 同上 | `--face-detector-size` | `face_detector_size` | 合法值随模型变化 |
| 检测边距 | P1 | 同上 | `--face-detector-margin` | `face_detector_margin` | 上右下左；可传一个整数展开 |
| 检测角度 | P1 | 同上 | `--face-detector-angles` | `face_detector_angles` | 0/90/180/270 |
| 检测阈值 | P0 | 同上 | `--face-detector-score` | `face_detector_score` | 0 到 1，步长 0.05 |
| 关键点模型 | P1 | `face_landmarker.py` | `--face-landmarker-model` | `face_landmarker_model` | |
| 关键点阈值 | P1 | 同上 | `--face-landmarker-score` | `face_landmarker_score` | |
| 选脸模式 | P0 | `face_selector.py` | `--face-selector-mode` | `face_selector_mode` | many / one / reference |
| 选脸顺序 | P1 | 同上 | `--face-selector-order` | `face_selector_order` | |
| 性别过滤 | P1 | 同上 | `--face-selector-gender` | `face_selector_gender` | |
| 人种过滤 | P1 | 同上 | `--face-selector-race` | `face_selector_race` | |
| 年龄范围 | P1 | 同上 | `--face-selector-age-start/end` | `face_selector_age_start` `face_selector_age_end` | 0–100 |
| 参考脸序号 | P1 | 同上 | `--reference-face-position` | `reference_face_position` | |
| 参考脸距离 | P1 | 同上 | `--reference-face-distance` | `reference_face_distance` | |
| 参考帧 | P1 | 同上，预览滑条也会写它 | `--reference-frame-number` | `reference_frame_number` | `preview_frame` 会同步写入 |
| 跟踪阈值 | P1 | `face_tracker.py` | `--face-tracker-score` | `face_tracker_score` | |
| 遮挡模型 | P1 | `face_masker.py` | `--face-occluder-model` | `face_occluder_model` | |
| 解析模型 | P1 | 同上 | `--face-parser-model` | `face_parser_model` | |
| 遮罩类型 | P1 | 同上 | `--face-mask-types` | `face_mask_types` | box / occlusion / area / region |
| 遮罩区域 | P1 | 同上 | `--face-mask-areas` | `face_mask_areas` | |
| 解析部位 | P1 | 同上 | `--face-mask-regions` | `face_mask_regions` | |
| 遮罩模糊 | P1 | 同上 | `--face-mask-blur` | `face_mask_blur` | |
| 遮罩边距 | P1 | 同上 | `--face-mask-padding` | `face_mask_padding` | 上右下左 |
| 人声分离 | P1 | `voice_extractor.py` | `--voice-extractor-model` | `voice_extractor_model` | |

## 处理器

处理器总开关：UI `processors.py`，CLI `--processors`，状态键 `processors`，P0。可选模块：`face_swapper`、`face_enhancer`、`face_editor`、`face_debugger`、`age_modifier`、`background_remover`、`deep_swapper`、`expression_restorer`、`frame_enhancer`、`frame_colorizer`、`lip_syncer`。

| 功能 | 优先级 | UI | CLI | 状态键 |
| --- | --- | --- | --- | --- |
| 换脸模型 / 像素提升 / 权重 | P0 | `face_swapper_options.py` | `--face-swapper-model` `--face-swapper-pixel-boost` `--face-swapper-weight` | `face_swapper_model` `face_swapper_pixel_boost` `face_swapper_weight` |
| 人脸增强模型 / 混合 / 权重 | P1 | `face_enhancer_options.py` | `--face-enhancer-*` | `face_enhancer_model` `face_enhancer_blend` `face_enhancer_weight` |
| 表情编辑模型与 14 个滑条 | P1 | `face_editor_options.py` | `--face-editor-*` | `face_editor_model` 以及 eyebrow、gaze、eye、lip、mouth、head pitch/yaw/roll |
| 调试叠加项 | P1 | `face_debugger_options.py` | `--face-debugger-items` | `face_debugger_items` |
| 年龄模型与方向 | P1 | `age_modifier_options.py` | `--age-modifier-*` | `age_modifier_model` `age_modifier_direction` |
| 抠图模型与两种 RGBA | P1 | `background_remover_options.py` | `--background-remover-*` | `background_remover_model` `background_remover_fill_color` `background_remover_despill_color` |
| 免源脸模型与融合 | P1 | `deep_swapper_options.py` | `--deep-swapper-*` | `deep_swapper_model` `deep_swapper_morph` |
| 表情恢复模型、强度、区域 | P1 | `expression_restorer_options.py` | `--expression-restorer-*` | `expression_restorer_model` `expression_restorer_factor` `expression_restorer_areas` |
| 画面增强模型与混合 | P1 | `frame_enhancer_options.py` | `--frame-enhancer-*` | `frame_enhancer_model` `frame_enhancer_blend` |
| 上色模型、尺寸、混合 | P1 | `frame_colorizer_options.py` | `--frame-colorizer-*` | `frame_colorizer_model` `frame_colorizer_size` `frame_colorizer_blend` |
| 对口型模型与权重 | P1 | `lip_syncer_options.py` | `--lip-syncer-*` | `lip_syncer_model` `lip_syncer_weight` |

`set_option` 可以写上表每一个键。`list_choices` 返回当前合法值；换脸像素提升和检测尺寸随模型变化。

## 帧、输出、工作流、执行

| 功能 | 优先级 | UI | CLI | 状态键 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 裁剪起止帧 | P1 | `trim_frame.py` | `--trim-frame-start/end` | `trim_frame_start` `trim_frame_end` | 可空 |
| 临时帧格式 / 像素格式 | P1 | `temp_frame.py` | `--temp-frame-format` `--temp-pixel-format` | `temp_frame_format` `temp_pixel_format` | |
| 帧分配数量 | P2 | CLI | `--target-frame-amount` | `target_frame_amount` | |
| 图片质量与缩放 | P1 | `output_options.py` | `--output-image-*` | `output_image_quality` `output_image_scale` | |
| 音频编码、质量、音量 | P1 | 同上 | `--output-audio-*` | `output_audio_encoder` `output_audio_quality` `output_audio_volume` | 编码器取本机 ffmpeg |
| 视频编码、预设、质量、缩放、帧率 | P1 | 同上 | `--output-video-*` | `output_video_*` | 帧率可空，表示沿用目标 |
| 工作流模式 | P0 | `workflow.py` | `--workflow-mode` | `workflow_mode` | auto / image-to-image / image-to-video |
| 工作流策略 | P1 | 同上 | `--workflow-strategy` | `workflow_strategy` | disk / memory |
| 推理设备与后端 | P0 | `execution.py` | `--execution-device-ids` `--execution-providers` | `execution_device_ids` `execution_providers` | 后端只能选本机可用项 |
| 线程数 | P1 | `execution_thread_count.py` | `--execution-thread-count` | `execution_thread_count` | 1–32 |
| 显存策略 | P1 | `memory.py` | `--video-memory-strategy` | `video_memory_strategy` | strict / moderate / tolerant |
| 日志级别 | P1 | `terminal.py` | `--log-level` | `log_level` | |
| 遇错即停 | P1 | CLI | `--halt-on-error` | `halt_on_error` | 批量提交/运行使用 |

## 界面、预览、摄像头、下载、任务

| 功能 | 优先级 | UI | CLI / 配置 | 状态键 | 说明 |
| --- | --- | --- | --- | --- | --- |
| 语言 | P0 | `language.py` | `--language`，`[misc] language` | `language` | en / zh。接口不重启进程 |
| 主题 | P1 | `theme.py` | `[uis] ui_theme` | 会话 `ui_theme` | dark / light。默认不写 ini |
| 壳层分页 | P1 | `shell_nav.py` | `[uis] ui_view` | 会话 `ui_view` | workspace / process / models / advanced / about。不热切换已打开标签 |
| 引导 | P2 | 布局 | `[uis] show_guide` | 会话 `show_guide` | |
| 打开浏览器 | P2 | CLI | `--open-browser` | `open_browser` | |
| UI 布局 | P1 | `uis/layouts` | `--ui-layouts` | `ui_layouts` | default / jobs / webcam / benchmark |
| UI 工作流 | P1 | `ui_workflow.py` | `--ui-workflow` | `ui_workflow` | instant_runner / job_runner / job_manager |
| 预览模式、分辨率、帧 | P1 | `preview_options.py` `preview.py` | 帧对应参考帧 | 会话 `preview_mode` `preview_resolution` `preview_frame` | `plan_preview` 不渲染画面 |
| 摄像头 | P2 | `webcam_options.py` `webcam.py` | 仅 UI | 会话 `webcam_*` | 不扫描设备，也不在接口里开推流 |
| 下载范围与源 | P1 | `download.py` | `--download-scope` `--download-providers` | `download_scope` `download_providers` | lite / full；github / huggingface |
| 下载进度 | P1 | 顶栏进度 | 无 | `download_status.snapshot()` | `get_download_status` |
| 基准模式、分辨率、次数 | P2 | `benchmark_options.py` | `--benchmark-*` | `benchmark_mode` `benchmark_resolutions` `benchmark_cycle_count` | |
| 创建/提交/删除任务 | P0 | 任务面板 | `job-create` `job-submit` `job-delete` 及 `-all` | 任务 JSON | `delete_jobs` 必须 `confirm=true` |
| 增删改步骤 | P0 | 任务面板 | `job-add-step` `job-insert-step` `job-remove-step` `job-remix-step` | 步骤参数来自当前状态 | |
| 运行/重试任务 | P1 | `job_runner.py` | `job-run` `job-run-all` `job-retry` `job-retry-all` | 队列或失败目录 | `dry_run=true` 不调用模型 |
| 即时开始 / 停止 / 清空 | P0 | `instant_runner.py` | 同 headless | 当前步骤参数 | `run_instant` / `stop_processing` / `clear_temp` |
| 关于、教程、面板折叠 | P2 | `about.py` `tutorial.py` `panel_layout.py` | `[uis] ui_panels_open` | 无处理状态 | 不提供热更新工具。面板折叠只影响界面，不影响处理 |

命令行里的 `job_id`、`job_status`、`step_index` 也会出现在状态里，供最近一次任务操作记录。真正的任务内容在 `jobs_path` 的 JSON 文件中。
