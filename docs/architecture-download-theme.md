# 下载路径、进度与主题

状态：已接受  
范围：FaceFusion fork 的 Gradio 5 默认界面  
默认语言：`zh`

## 结论

模型文件固定写在项目根目录的 `.assets/models`。以当前仓库为例，绝对路径是 `D:\Leaf\AI_Work\Project\MyProject\facefusion\.assets\models`。界面可以查看、打开这个目录，也可以批量下载和放入本地文件，但不能把下载目标改成任意其他文件夹。

页顶有一条进度条，工作台、素材与处理和模型页都能看到。下载、抽帧、处理、合并都会更新它，不再只出现在黑色终端里。勾选处理器或更换模型触发的下载也走同一条进度条，并带上文件名、百分比、速度和剩余时间。空闲时页顶这条会收起，避免占高度。

## ADR-001 — 模型目录保持代码里的固定位置

- 每个模型在 `create_static_model_set()` 里写死 `resolve_relative_path('../.assets/models/<文件名>')`
- `resolve_relative_path()` 相对 `facefusion/filesystem.py` 所在目录解析，所以上一级的 `.assets/models` 就是项目根目录下的模型库
- 配置里已有 `temp_path`、`jobs_path`，没有 `models_path`。推理代码也没有统一的模型根目录钩子
- 因此不新增一个“看起来能改、实际不生效”的路径设置
- 界面用只读文本框显示当前绝对路径，并提供「打开模型目录」
- 换磁盘的办法是给这个目录做联接，而不是改配置：

```text
mklink /J .assets\models D:\你的模型目录
```

## ADR-002 — 进度从 tqdm 送到页面进度条

- `conditional_download()` 仍用 tqdm 写终端，同时把当前文件名和字节数放进 `download_status`
- 抽帧、处理、合并、分析也走 tqdm。`terminal.py` 里已有的 `tqdm.update` 补丁会把这些任务一并送进同一条状态
- 中间栏的 `gr.HTML` 由 `gr.Timer(0.5)` 刷新。这个计时器设置 `queue=False`，这样「开始」或批量下载占着队列时，进度条仍然能更新
- 空闲时显示一句说明。有总量时显示百分比和进度条；还不知道总量时显示一条滑动条
- 终端文本框保留，用来看日志。进度本身以页面上的条为准
- 素材与处理里勾选处理器，或更换模型，都会调用原来的 `pre_check()`，从而进入 `conditional_download()`。这条路径和「下载当前所用」一样会更新 `download_status`
- 页顶进度条挂在壳层里，不放进会被菜单藏起来的某一屏。计时器仍然 `queue=False`，下载占着队列时页面照样刷新
- 这些下载事件使用 `show_progress='hidden'`，避免控件上只剩 Gradio 自带的「processing」计时，而看不到文件名和百分比
- 下载循环大约每 0.2 秒采样一次字节数，用来计算速度和剩余时间

## ADR-003 — 批量下载和本地文件

- 「下载当前所用」对已选处理器调用现有的 `pre_check()`。这和点「开始」时要拉的模型是同一批，包括检测、关键点、遮挡和当前换脸模型
- 「批量下载」调用原来的 `download_models(scope)`，也就是命令行 `force-download` 的同一条路径
- `lite` 在界面上叫「常用范围」，`full` 叫「完整范围」。多数模块的模型表并不按 scope 裁剪，只有深度换脸会少下一部分。完整范围可能很大
- 本地文件不需要单独的“载入”按钮。`.onnx` 和同名 `.hash` 放进模型目录后，校验通过就会跳过下载并直接使用
- 「刷新本地模型」只扫描目录，列出 onnx 以及是否带有 hash。它不把外来文件注册成新模型名。文件名必须和程序登记的名字一致

## ADR-004 — 浅色 / 深色，对齐 evidlane

- 色值来自 `nodeweave-ecosystem/src/styles/tokens.css`
- 浅色：页面 `#dce7e7`，卡片 `#f8fbfa`，文字 `#173841`，强调色 `#007d80`
- 深色沿用 Evidlane 自己的蓝绿深色，不用 NodeWeave 后来的近黑底：页面 `#101b21`，卡片 `#17272c`，文字 `#e7f5f2`，强调色 `#67ddd3`，主按钮文字 `#071f2e`
- 不用奶油色/赤陶土，也不用紫色霓虹。分类色里的紫只属于 nodeweave 节点类别，不拿来做 FaceFusion 主色
- 选择写入 `facefusion.ini` 的 `[uis] ui_theme`，值为 `dark` 或 `light`。默认 `dark`
- Gradio 主题同时提供浅色和深色 token。页面加载脚本按配置给 `body` 加上或去掉 `dark`。切换时立刻改 class，并写回 ini，不重启进程
- 圆角使用 8px / 12px，对应 evidlane 的 `--radius-sm` 和 `--radius-md`
- 这取代了上一轮“保留红色主按钮”的决定

## ADR-005 — 去掉会员按钮，加上联系我

- `about.py` 不再随机打开资助、成为会员、加入社区
- 页头保留版本按钮，并增加「联系我」
- 链接与 NeuralNote 相同：`https://space.bilibili.com/40005809`
- 英文界面文案是 Contact me

## ADR-006 — 工作流显示名和内部值分开

- 界面工作流的值仍是 `instant_runner`、`job_runner`、`job_manager`
- 中文显示为「即时运行」「任务运行」「任务管理」，并用 `info` 说明三者的差别
- 工作流策略的值仍是 `memory`、`disk`，显示为「内存」「磁盘」
- 任务运行、任务管理里的操作值仍是 `job-run` 这类英文 id，下拉框显示中文
- `workflow_mode`（自动、图到图、图到视频）只存在于命令行，默认界面没有这个下拉框

## 未做

- 没有把模型根目录做成可配置项。要改路径，需要替换所有写死的 `../.assets/models/...`，这次没有动推理代码
- 常用范围不等于“只下当前这一两个模型”。只下当前所用模型，请点「下载当前所用」
- 进度条依赖进程内状态。另一个终端里单独跑的 `force-download` 不会出现在已经打开的网页上
