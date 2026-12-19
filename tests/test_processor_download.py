import tempfile
from pathlib import Path

import gradio

from facefusion import state_manager, translator
from facefusion.download_status import bind_file_name, render_progress_markup, reset, set_queue
from facefusion.uis.components import panel_layout, processors, shell_nav, workspace_tabs
from facefusion.uis import processor_selection
import facefusion.processor_download as processor_download


SELECTED = [ 'face_swapper', 'background_remover', 'face_enhancer' ]


class FakeProgress:
	def __init__(self) -> None:
		self.desc = 'downloading'
		self.n = 40
		self.total = 100
		self.unit = 'B'


def _config(ui_view : str) -> tempfile.TemporaryDirectory:
	directory = tempfile.TemporaryDirectory()
	config_path = Path(directory.name) / 'facefusion.ini'
	config_path.write_text('[uis]\nui_theme = dark\nui_view = ' + ui_view + '\n', encoding = 'utf-8')
	state_manager.init_item('config_path', str(config_path))
	return directory


def test_hidden_empty_selection_keeps_stored_processors() -> None:
	directory = _config('workspace')
	try:
		workspace_tabs.set_active_tab('media')
		state_manager.init_item('processors', list(SELECTED))
		assert processor_selection.coerce_ui_processors([]) == SELECTED
		assert processor_selection.coerce_ui_processors(None) == SELECTED
		assert processor_selection.coerce_ui_processors([ 'face_swapper', 'face_enhancer' ]) == [ 'face_swapper', 'face_enhancer' ]

		shell_nav.write_ui_view('models')
		workspace_tabs.set_active_tab('process')
		assert processor_selection.coerce_ui_processors([]) == SELECTED
	finally:
		workspace_tabs.reset_tab()
		directory.cleanup()


def test_process_tab_on_workspace_can_clear_selection() -> None:
	directory = _config('workspace')
	try:
		workspace_tabs.set_active_tab('process')
		state_manager.init_item('processors', list(SELECTED))
		assert processor_selection.coerce_ui_processors([]) == []
	finally:
		workspace_tabs.reset_tab()
		directory.cleanup()


def test_nav_does_not_update_hidden_columns() -> None:
	directory = _config('workspace')
	try:
		updates = shell_nav.apply_view('models')
		assert len(updates) == len(shell_nav.UI_VIEWS)
		assert all('visible' not in update for update in updates)
		script = shell_nav.nav_script('models')
		assert 'is-inactive' in script
		assert 'shell-view-' in script
		assert 'visible=False' not in script
		assert shell_nav.read_ui_view() == 'models'
	finally:
		directory.cleanup()


def test_checkbox_change_keeps_every_selected_processor() -> None:
	directory = _config('workspace')
	scheduled = []
	original_schedule = processors.schedule_processor_downloads
	original_modules = processors.get_processors_modules
	try:
		workspace_tabs.set_active_tab('process')
		state_manager.init_item('processors', [ 'face_swapper' ])
		processors.schedule_processor_downloads = lambda processors, delay = 0.4: scheduled.append(list(processors))
		processors.get_processors_modules = lambda names: []
		result = processors.update_processors(list(SELECTED))
		assert state_manager.STATE_SET['ui']['processors'] == SELECTED
		assert scheduled == [ SELECTED ]
		assert type(result) is type(gradio.skip())

		scheduled.clear()
		state_manager.init_item('processors', list(SELECTED))
		workspace_tabs.set_active_tab('media')
		restored = processors.update_processors([])
		assert state_manager.STATE_SET['ui']['processors'] == SELECTED
		assert scheduled == []
		assert restored['value'] == SELECTED
	finally:
		processors.schedule_processor_downloads = original_schedule
		processors.get_processors_modules = original_modules
		workspace_tabs.reset_tab()
		directory.cleanup()


def test_download_queue_covers_every_selected_processor() -> None:
	translator.set_language('zh')
	reset()
	seen = []

	def checker(processor : str) -> bool:
		seen.append(processor)
		return processor != 'background_remover'

	try:
		ready = processor_download.download_processor_batch(list(SELECTED), checker = checker)
		assert seen == SELECTED
		assert ready is False
		markup = render_progress_markup()
		assert '去背景' in markup or '没有下完' in markup
	finally:
		reset()


def test_queue_markup_shows_position_file_and_percent() -> None:
	translator.set_language('zh')
	reset()
	set_queue(2, 3, '人脸增强')
	progress = FakeProgress()
	bind_file_name(progress, 'gfpgan_1.4.onnx')
	from facefusion.download_status import observe_tqdm
	observe_tqdm(progress)
	markup = render_progress_markup()
	assert '2/3' in markup
	assert '人脸增强' in markup
	assert 'gfpgan_1.4.onnx' in markup
	assert '40%' in markup
	reset()


def test_debounce_keeps_the_latest_selection() -> None:
	calls = []
	original = processor_download.download_processor_batch

	def fake(processors, checker = None):
		calls.append(list(processors))
		return True

	processor_download.reset_download_queue()
	processor_download.download_processor_batch = fake
	try:
		first = processor_download.schedule_processor_downloads([ 'face_swapper' ], delay = 0.25)
		second = processor_download.schedule_processor_downloads(list(SELECTED), delay = 0.25)
		first.join(2)
		second.join(2)
		assert calls == [ SELECTED ]
	finally:
		processor_download.download_processor_batch = original
		processor_download.reset_download_queue()


def test_hidden_resync_keeps_step_panels() -> None:
	translator.set_language('zh')
	directory = _config('workspace')
	try:
		workspace_tabs.set_active_tab('media')
		state_manager.init_item('processors', list(SELECTED))
		state_manager.init_item('target_path', None)
		panel_layout.PANEL_ACCORDIONS.clear()
		panel_layout.PROCESSOR_OPTION_PANELS.clear()
		panel_layout.PANEL_SHOWN.clear()

		with gradio.Blocks():
			with panel_layout.section('face_swapper', follows_processors = True):
				gradio.Markdown('swap')
			with panel_layout.section('background_remover', follows_processors = True):
				gradio.Markdown('background')
			with panel_layout.section('face_enhancer', follows_processors = True):
				gradio.Markdown('enhance')

		updates = panel_layout.sync_processor_option_panels([])
		assert [ update['visible'] for update in updates ] == [ True, True, True ]
		assert state_manager.get_item('processors') == SELECTED
	finally:
		workspace_tabs.reset_tab()
		directory.cleanup()


def test_download_button_label() -> None:
	translator.set_language('zh')
	state_manager.init_item('processors', [ 'face_swapper' ])
	state_manager.init_item('config_path', 'facefusion.ini')

	with gradio.Blocks():
		processors.render()

	assert processors.DOWNLOAD_PROCESSORS_BUTTON.value == '下载已选步骤模型'
	assert '第一次只保留' in translator.get('uis.download_processors_hint')


if __name__ == '__main__':
	test_hidden_empty_selection_keeps_stored_processors()
	test_process_tab_on_workspace_can_clear_selection()
	test_nav_does_not_update_hidden_columns()
	test_checkbox_change_keeps_every_selected_processor()
	test_download_queue_covers_every_selected_processor()
	test_queue_markup_shows_position_file_and_percent()
	test_debounce_keeps_the_latest_selection()
	test_hidden_resync_keeps_step_panels()
	test_download_button_label()
	print('processor-download checks passed')
