import tempfile
from pathlib import Path

import gradio

from facefusion import state_manager, translator
from facefusion.uis.components import panel_layout


def test_missing_dock_defaults_to_face_selector() -> None:
	with tempfile.TemporaryDirectory() as temporary_directory:
		config_path = Path(temporary_directory) / 'facefusion.ini'
		config_path.write_text('[uis]\nui_theme = dark\n', encoding = 'utf-8')
		state_manager.init_item('config_path', str(config_path))

		assert panel_layout.read_dock_ids() == [ 'face_selector' ]
		assert panel_layout.panel_is_open('face_selector') is True
		assert panel_layout.panel_is_open('age_modifier') is False
		assert panel_layout.panel_is_open('source') is True


def test_dock_order_round_trip_keeps_theme() -> None:
	with tempfile.TemporaryDirectory() as temporary_directory:
		config_path = Path(temporary_directory) / 'facefusion.ini'
		config_path.write_text('[uis]\nui_theme = dark\n', encoding = 'utf-8')
		state_manager.init_item('config_path', str(config_path))

		order = panel_layout.merge_dock_selection([ 'face_selector' ], [ 'age_modifier', 'face_selector' ])
		assert order == [ 'face_selector', 'age_modifier' ]
		order = panel_layout.move_dock_id(order, 'age_modifier', -1)
		assert order == [ 'age_modifier', 'face_selector' ]

		panel_layout.write_dock_ids(order)
		panel_layout.write_open_ids({ 'source', 'preview_options' })
		saved = config_path.read_text(encoding = 'utf-8')

		assert panel_layout.read_dock_ids() == [ 'age_modifier', 'face_selector' ]
		assert panel_layout.read_open_ids() == { 'preview_options', 'source' }
		assert 'ui_theme = dark' in saved
		assert 'ui_dock = age_modifier,face_selector' in saved

		panel_layout.write_dock_ids([])
		assert panel_layout.read_dock_ids() == []


def _reset_panels() -> None:
	panel_layout.PANEL_ACCORDIONS.clear()
	panel_layout.PROCESSOR_OPTION_PANELS.clear()
	panel_layout.PANEL_SHOWN.clear()


def test_section_renders_without_unmounting() -> None:
	translator.set_language('zh')
	with tempfile.TemporaryDirectory() as temporary_directory:
		config_path = Path(temporary_directory) / 'facefusion.ini'
		config_path.write_text('[uis]\nui_theme = dark\n', encoding = 'utf-8')
		state_manager.init_item('config_path', str(config_path))
		_reset_panels()

		with gradio.Blocks():
			with panel_layout.section('face_selector', dockable = True):
				gradio.Markdown('age')
			panel_layout.render_dock()

		accordion = panel_layout.PANEL_ACCORDIONS['face_selector']
		assert accordion.open is True
		assert accordion.elem_id == 'ff-panel-face_selector'
		assert 'ff-dockable' in accordion.elem_classes


def test_step_options_follow_selected_processors() -> None:
	translator.set_language('zh')
	with tempfile.TemporaryDirectory() as temporary_directory:
		config_path = Path(temporary_directory) / 'facefusion.ini'
		config_path.write_text('[uis]\nui_theme = dark\nui_panels_open = age_modifier\n', encoding = 'utf-8')
		video_path = Path(temporary_directory) / 'clip.mp4'
		video_path.write_bytes(b'')
		state_manager.init_item('config_path', str(config_path))
		state_manager.init_item('processors', [ 'face_swapper' ])
		state_manager.init_item('target_path', None)
		_reset_panels()

		with gradio.Blocks():
			with panel_layout.section('age_modifier', dockable = True, follows_processors = True):
				gradio.Markdown('age')
			with panel_layout.section('face_swapper', dockable = True, follows_processors = True):
				gradio.Markdown('swap')
			with panel_layout.section('voice_extractor', dockable = True, follows_processors = True):
				gradio.Markdown('voice')

		age = panel_layout.PANEL_ACCORDIONS['age_modifier']
		swap = panel_layout.PANEL_ACCORDIONS['face_swapper']
		voice = panel_layout.PANEL_ACCORDIONS['voice_extractor']
		assert age.visible == 'hidden'
		assert age.open is False
		assert swap.visible is True
		assert swap.open is True
		assert voice.visible == 'hidden'
		assert panel_layout.processor_option_visible('voice_extractor', [ 'lip_syncer' ]) is False

		state_manager.init_item('target_path', str(video_path))
		assert panel_layout.processor_option_visible('voice_extractor', [ 'lip_syncer' ]) is True

		hidden_age, shown_swap, hidden_voice = panel_layout.sync_processor_option_panels([ 'face_swapper' ])
		assert hidden_age['visible'] == 'hidden'
		assert hidden_age['open'] is False
		assert shown_swap['visible'] is True
		assert 'open' not in shown_swap
		assert hidden_voice['visible'] == 'hidden'

		opened_age, still_swap, still_voice = panel_layout.sync_processor_option_panels([ 'face_swapper', 'age_modifier' ])
		assert opened_age['visible'] is True
		assert opened_age['open'] is True
		assert still_swap['visible'] is True
		assert 'open' not in still_swap
		assert still_voice['visible'] == 'hidden'

		_, _, opened_voice = panel_layout.sync_processor_option_panels([ 'lip_syncer' ])
		assert opened_voice['visible'] is True
		assert opened_voice['open'] is True


def test_labels_and_boot_script() -> None:
	translator.set_language('zh')
	state_manager.init_item('config_path', 'facefusion.ini')

	assert panel_layout.panel_label('face_selector') == '选脸（顺序、年龄）'
	assert panel_layout.panel_label('age_modifier') == '年龄'
	script = panel_layout.boot_script()
	assert 'ffApplyDock' in script
	assert 'ff-preview-dock' in script
	assert 'visible=False' not in script


if __name__ == '__main__':
	test_missing_dock_defaults_to_face_selector()
	test_dock_order_round_trip_keeps_theme()
	test_section_renders_without_unmounting()
	test_step_options_follow_selected_processors()
	test_labels_and_boot_script()
	print('panel-layout checks passed')
