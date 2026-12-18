# 下拉框：只选不填，短标签收窄

状态：已接受  
范围：FaceFusion fork 的 Gradio 5 界面，`facefusion/uis` 里的 Dropdown，以及仍在显示代码的固定选项 Radio  
默认语言：`zh`  
不改：`shell_nav` 用 `is-inactive` 隐藏视图的挂载方式

## 讨论

产品、界面和工程对着页眉截图对过一遍。语言和主题是两个很短的选项，却被拉成一条空白输入框，语言还显示 `zh`。

**产品：** 语言和主题只能在给定项里选。用户要看到「中文」「英文」和「浅色」「深色」，不能看到 `zh`、`en`、`light`、`dark`。英文界面对应 Chinese / English 和 Light / Dark。选中后写回状态的仍是 `zh`|`en` 和 `light`|`dark`。不能打出一个列表里没有的值。

**界面：** 页眉这两个控件应和「联系我」「退出」一样紧凑，两个字不要占半行空白。工作流、显存、日志、选脸、预览模式、摄像头模式、基准模式也是给用户看的枚举，显示译文。模型名、编码器、分辨率、像素提升、临时帧格式和摄像头设备号保持原样，那就是它们的名字。

**工程：** Gradio 5.50 的 Dropdown 默认 `filterable=True`，所以关闭时仍是一个能打字的输入框。固定选项一律 `allow_custom_value=False` 且 `filterable=False`（此时输入只读，点开才是列表）。显示名和值用 `(显示名, value)`。页眉加 `chrome-select`，用 CSS 按内容收宽度，并设 `scale=0`。语言切换仍会重启进程。不要把壳层视图改成 `visible=False`，否则子组件会被卸掉。

## 决定

1. 所有固定选项的 Dropdown 都不能自定义、不能按输入过滤。
2. 语言选项顺序是「中文 / 英文」，值是 `zh` / `en`。文案来自 `uis.language_labels`。
3. 主题选项是「深色 / 浅色」，值是 `dark` / `light`。文案来自已有的 `uis.ui_theme_labels`。
4. 页眉控件使用 `shell-control` 和 `chrome-select`，不显示标签行，宽度跟得上「中文」和 “English”。
5. 同一类用户枚举（界面工作流、工作流策略、下载范围、显存、日志、选脸、预览模式、摄像头模式、基准模式）用 `labeled_choices`。界面工作流、策略和下载范围原本已是译文。

## 明确不做

- 不翻译模型 id、编码器、视频预设、分辨率、临时帧格式、摄像头设备号
- 不改 `shell_nav` 的 `is-inactive` 规则，也不把隐藏视图改成 `visible=False`
- 不把任务列表里的任务 ID 改成别的文案

## 验收

- 中文页眉显示「中文」和「深色」，宽度接近旁边的按钮，不能往里打字
- 切到英文后显示 Chinese / English 和 Light / Dark，写回的值仍是 `zh`|`en` 和 `light`|`dark`
- 素材页和高级设置里的下拉同样不能自定义输入
