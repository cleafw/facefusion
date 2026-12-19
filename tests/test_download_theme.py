import tempfile
from pathlib import Path

import gradio

from facefusion import state_manager, translator
from facefusion.download_status import bind_file_name, render_progress_markup, reset
from facefusion.model_store import get_models_directory
from facefusion.uis.components import shell_nav, theme
from facefusion.uis.core import get_css, get_theme
from facefusion.uis.ui_helper import labeled_choices


class FakeProgress:
	def __init__(self) -> None:
		self.desc = 'downloading'
		self.n = 40
		self.total = 100
		self.unit = 'B'


def test_models_directory_is_assets_models() -> None:
	directory = Path(get_models_directory())

	assert directory.name == 'models'
	assert directory.parent.name == '.assets'


def test_download_progress_markup_includes_file_and_percent() -> None:
	reset()
	progress = FakeProgress()
	bind_file_name(progress, 'alphaface_256.onnx')

	from facefusion.download_status import observe_tqdm
	observe_tqdm(progress)
	markup = render_progress_markup()

	assert 'alphaface_256.onnx' in markup
	assert '40%' in markup
	assert 'ff-task-bar' in markup
	reset()


def test_download_progress_markup_includes_speed_and_eta() -> None:
	import time

	from facefusion import download_status
	from facefusion.download_status import observe_tqdm

	reset()
	progress = FakeProgress()
	progress.n = 1048576
	progress.total = 10 * 1048576
	bind_file_name(progress, 'modnet.onnx')
	download_status._RATE['file_name'] = 'modnet.onnx'
	download_status._RATE['n'] = 0
	download_status._RATE['t'] = time.time() - 1
	download_status._RATE['rate'] = 0
	observe_tqdm(progress)
	markup = render_progress_markup()

	assert 'modnet.onnx' in markup
	assert '10%' in markup
	assert 'MB/s' in markup
	assert '00:09' in markup
	reset()

	from facefusion.download_status import start_file
	start_file('modnet.onnx')
	progress = FakeProgress()
	progress.n = 0
	progress.total = 10 * 1048576
	bind_file_name(progress, 'modnet.onnx')
	observe_tqdm(progress)
	assert download_status._RATE['t'] > 0
	reset()


def test_workflow_labels_in_chinese() -> None:
	translator.set_language('zh')
	choices = labeled_choices([ 'instant_runner', 'job_runner', 'job_manager' ], 'uis.ui_workflow_labels')

	assert choices[0] == ('即时运行', 'instant_runner')
	assert choices[1] == ('任务运行', 'job_runner')
	assert choices[2] == ('任务管理', 'job_manager')
	assert translator.get('about.contact') == '联系我'
	assert translator.get('uis.workflow_strategy_labels.disk') == '磁盘'


def test_theme_round_trip() -> None:
	with tempfile.TemporaryDirectory() as temporary_directory:
		_test_theme_round_trip(Path(temporary_directory))


def _test_theme_round_trip(tmp_path : Path) -> None:
	config_path = tmp_path / 'facefusion.ini'
	config_path.write_text('[uis]\nui_theme = dark\n', encoding = 'utf-8')
	state_manager.init_item('config_path', str(config_path))

	assert theme.read_ui_theme() == 'dark'
	theme.write_ui_theme('light')
	assert theme.read_ui_theme() == 'light'
	assert 'const dark = false' in theme.theme_boot_script()
	get_theme()


def test_overrides_css_reads_utf8_on_windows() -> None:
	css = get_css()

	assert 'FaceFusion Studio Theme' in css
	assert 'Clean Flat Cards' in css
	assert '—' in css
	assert 'opacity: 0.9' not in css
	assert 'z-index: 2147483647 !important;' in css
	assert 'caret-color: transparent !important;' in css
	assert 'white-space: nowrap !important;' in css
	assert '.ff-runbar-drawer:not(:has(.shell-job-mode:not(.is-inactive)))' in css
	assert '.ff-ws-tab-panel.is-inactive' in css


def test_about_renders_contact_without_membership_cta() -> None:
	translator.set_language('zh')
	state_manager.init_item('language', 'zh')
	state_manager.init_item('config_path', 'facefusion.ini')

	with gradio.Blocks() as demo:
		from facefusion.uis.components import about
		about.render()

	button_values = []
	links = []
	markdowns = []

	for block in demo.blocks.values():
		if isinstance(block, gradio.Button):
			button_values.append(block.value)
			links.append(getattr(block, 'link', None))
		if isinstance(block, gradio.Markdown):
			markdowns.append(block.value or '')

	joined = '\n'.join(button_values + markdowns)

	assert '联系我' in button_values
	assert '退出' in button_values
	assert '成为会员' not in button_values
	assert '资助 AI 工作站' not in button_values
	assert '加入社区' not in button_values
	assert '极简' not in joined
	assert any('V1.0' in value for value in markdowns)
	assert any('FaceFusion' in value for value in markdowns)
	assert all(not link or 'facefusion.io' not in str(link) for link in links)


def test_shell_view_persists_without_dropping_theme() -> None:
	with tempfile.TemporaryDirectory() as temporary_directory:
		config_path = Path(temporary_directory) / 'facefusion.ini'
		config_path.write_text('[uis]\nui_theme = dark\n', encoding = 'utf-8')
		state_manager.init_item('config_path', str(config_path))

		assert shell_nav.read_ui_view() == 'workspace'
		shell_nav.write_ui_view('models')
		assert shell_nav.read_ui_view() == 'models'
		saved = config_path.read_text(encoding = 'utf-8')
		assert 'ui_view = models' in saved
		assert 'ui_theme = dark' in saved
		shell_nav.write_ui_view('not-a-view')
		assert shell_nav.read_ui_view() == 'models'


def test_launch_always_opens_workspace() -> None:
	with tempfile.TemporaryDirectory() as temporary_directory:
		config_path = Path(temporary_directory) / 'facefusion.ini'
		config_path.write_text('[uis]\nui_theme = dark\nui_view = models\n', encoding = 'utf-8')
		state_manager.init_item('config_path', str(config_path))

		assert shell_nav.read_ui_view() == 'models'
		assert shell_nav.prepare_launch_view() == 'workspace'
		assert shell_nav.read_ui_view() == 'workspace'
		saved = config_path.read_text(encoding = 'utf-8')
		assert 'ui_view = workspace' in saved
		assert 'ui_theme = dark' in saved

		config_path.write_text('[uis]\nui_theme = dark\nui_view = process\n', encoding = 'utf-8')
		assert shell_nav.read_ui_view() == 'workspace'


def test_download_panel_and_workflow_render() -> None:
	translator.set_language('zh')
	state_manager.init_item('download_providers', [ 'huggingface' ])
	state_manager.init_item('download_scope', 'lite')
	state_manager.init_item('ui_workflow', 'instant_runner')
	state_manager.init_item('workflow_strategy', 'memory')
	state_manager.init_item('config_path', 'facefusion.ini')
	state_manager.init_item('language', 'zh')

	from facefusion.uis.components import download, ui_workflow, workflow

	download.STATUS_HTMLS.clear()

	with gradio.Blocks() as demo:
		download.render_status()
		download.render(include_status = False)
		ui_workflow.render()
		workflow.render()
		download.listen()

	labels = []
	for block in demo.blocks.values():
		label = getattr(block, 'label', None)
		if label:
			labels.append(label)

	assert '模型目录' in labels
	assert '界面工作流' in labels
	assert '工作流策略' in labels
	assert any(getattr(block, 'value', None) == '下载当前所用' for block in demo.blocks.values())
	translator.set_language('en')


def test_frame_progress_hides_fake_first_frame_and_stale_eta() -> None:
	import time
	from types import SimpleNamespace

	from facefusion import download_status

	translator.set_language('zh')
	download_status.reset()
	progress = SimpleNamespace(n = 0, total = 293, desc = '处理中', unit = 'frame')
	download_status.observe_tqdm(progress)
	progress.n = 1
	download_status.observe_tqdm(progress)
	first_frame_markup = download_status.render_progress_markup()

	assert '1/293 frame' in first_frame_markup
	assert 'frame/s' not in first_frame_markup
	assert '剩余' not in first_frame_markup

	download_status._STATUS['current'] = 10
	download_status._STATUS['rate'] = 12.5
	download_status._STATUS['updated_at'] = time.time() - 20
	stale_markup = download_status.render_progress_markup()

	assert '10/293 frame' in stale_markup
	assert 'frame/s' not in stale_markup
	assert '剩余' not in stale_markup
	download_status.reset()
	translator.set_language('en')


if __name__ == '__main__':
	test_models_directory_is_assets_models()
	test_download_progress_markup_includes_file_and_percent()
	test_download_progress_markup_includes_speed_and_eta()
	test_workflow_labels_in_chinese()
	test_theme_round_trip()
	test_about_renders_contact_without_membership_cta()
	test_shell_view_persists_without_dropping_theme()
	test_launch_always_opens_workspace()
	test_download_panel_and_workflow_render()
	print('download-theme checks passed')
