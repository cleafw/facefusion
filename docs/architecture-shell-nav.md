# 界面壳层与主导航

状态：已接受  
范围：FaceFusion fork 的 Gradio 5 默认界面  
默认语言：`zh`  
补充：[architecture-workspace-ia.md](architecture-workspace-ia.md)

## 决定

1. **常驻壳层**：名称 **FaceFusion**、版本 **V1.0**、语言、主题、「联系我」（Bilibili）和「退出」。点「退出」先弹窗确认，再关闭 Gradio 并释放端口。
2. **顶栏 4 个主视图**（同一时间仅显示一项，CSS `.is-inactive` 控制显隐）：
   - **工作台 (`workspace`)**：2 栏 Studio 布局。左栏为多标签设置面板（`源与目标` | `素材与处理` | `选脸与蒙版`），右栏为顶部运行栏（`即时运行` / `任务运行` / `任务管理` + `开始`/`清除`）+ 实时预览画布 + 底部预览控制（`预览对照`、`预览分辨率`、`预览帧`）。
   - **模型与下载 (`models`)**：`.assets/models` 目录、批量下载与本地模型清单。
   - **高级设置 (`advanced`)**：左栏运行与资源（`工作流策略`、`执行后端`、`线程数`、`显存`、`临时帧`、`输出选项`），右栏检测与跟踪（`裁剪帧`、`跟踪`、`检测`、`关键点`）。
   - **关于 (`about`)**：分支说明、许可证署名与 AI 控制接口文档入口。
3. **兼容与状态持久化**：
   - 主题写入 `[uis] ui_theme`，折叠面板状态写入 `[uis] ui_panels_open`。
   - 每次启动都重置为 `workspace` + 左栏 `media` Tab；旧配置中残留的 `ui_view = process` 或 `ui_view = media` 自动回退到 `workspace`。
   - `webcam`、`jobs`、`benchmark` 布局沿用统一页眉。

## Gradio 5.50 工程约束

- 顶栏视图与工作台左栏 Tab 全部以 `visible = True` 常驻 DOM，仅由 CSS `.is-inactive` 控制显示与隐藏。
- 切换视图或 Tab 时只更新按钮高亮与客户端 DOM class，不对隐藏列执行 `gr.update`，防止 Gradio 5.50 对隐藏复选框组提交空列表。
- `coerce_ui_processors()` 仅在 `ui_view == 'workspace'` 且工作台左栏处于 `process` Tab 时允许清空处理器列表，提供双重保护。
