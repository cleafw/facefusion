import tempfile
from pathlib import Path

import gradio

from facefusion import state_manager, translator
from facefusion.uis.components import panel_layout, shell_nav, workspace_tabs


def _reset_panels() -> None:
	panel_layout.PANEL_ACCORDIONS.clear()
	panel_layout.PROCESSOR_OPTION_PANELS.clear()
	panel_layout.PANEL_SHOWN.clear()


def test_default_open_panels_and_persistence() -> None:
	with tempfile.TemporaryDirectory() as temporary_directory:
		config_path = Path(temporary_directory) / 'facefusion.ini'
		config_path.write_text('[uis]\nui_theme = dark\n', encoding = 'utf-8')
		state_manager.init_item('config_path', str(config_path))

		assert panel_layout.panel_is_open('source') is True
		assert panel_layout.panel_is_open('target') is True
		assert panel_layout.panel_is_open('output') is True
		assert panel_layout.panel_is_open('processors') is True
		assert panel_layout.panel_is_open('face_selector') is True
		assert panel_layout.panel_is_open('face_masker') is False
		assert panel_layout.panel_is_open('age_modifier') is False

		panel_layout.write_open_ids({ 'source', 'face_masker' })
		saved = config_path.read_text(encoding = 'utf-8')
		assert panel_layout.read_open_ids() == { 'face_masker', 'source' }
		assert 'ui_theme = dark' in saved

		panel_layout.mark_open('target')
		assert 'target' in panel_layout.read_open_ids()
		panel_layout.mark_closed('source')
		assert 'source' not in panel_layout.read_open_ids()


def test_section_renders_clean_accordion_without_dock() -> None:
	translator.set_language('zh')
	with tempfile.TemporaryDirectory() as temporary_directory:
		config_path = Path(temporary_directory) / 'facefusion.ini'
		config_path.write_text('[uis]\nui_theme = dark\n', encoding = 'utf-8')
		state_manager.init_item('config_path', str(config_path))
		_reset_panels()

		with gradio.Blocks():
			with panel_layout.section('face_selector', default_open = True):
				gradio.Markdown('selector')

		accordion = panel_layout.PANEL_ACCORDIONS['face_selector']
		assert accordion.open is True
		assert accordion.elem_id == 'ff-panel-face_selector'
		assert 'ff-dockable' not in accordion.elem_classes
		assert not hasattr(panel_layout, 'render_dock')
		assert panel_layout.boot_script() == ''


def test_step_options_follow_selected_processors() -> None:
	translator.set_language('zh')
	with tempfile.TemporaryDirectory() as temporary_directory:
		config_path = Path(temporary_directory) / 'facefusion.ini'
		config_path.write_text('[uis]\nui_theme = dark\nui_view = workspace\nui_panels_open = age_modifier\n', encoding = 'utf-8')
		video_path = Path(temporary_directory) / 'clip.mp4'
		video_path.write_bytes(b'')
		state_manager.init_item('config_path', str(config_path))
		state_manager.init_item('processors', [ 'face_swapper' ])
		state_manager.init_item('target_path', None)
		workspace_tabs.set_active_tab('process')
		_reset_panels()

		with gradio.Blocks():
			with panel_layout.section('age_modifier', follows_processors = True):
				gradio.Markdown('age')
			with panel_layout.section('face_swapper', follows_processors = True):
				gradio.Markdown('swap')
			with panel_layout.section('voice_extractor', follows_processors = True):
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
		workspace_tabs.reset_tab()


def test_workspace_tabs_switch_via_css_without_unmounting() -> None:
	translator.set_language('zh')
	assert workspace_tabs.WORKSPACE_TABS == [ 'media', 'process', 'face' ]
	assert workspace_tabs.reset_tab() == 'media'

	with gradio.Blocks():
		workspace_tabs.render('media')
		panels = [
			gradio.Column(visible = True, elem_id = 'ws-tab-panel-' + tab_id, elem_classes = workspace_tabs.tab_panel_classes(tab_id, tab_id == 'media'))
			for tab_id in workspace_tabs.WORKSPACE_TABS
		]
		workspace_tabs.register_panels(panels)

	assert [ button.value for button in workspace_tabs.TAB_BUTTONS ] == [ '源与目标', '素材与处理', '选脸与蒙版' ]
	assert 'is-inactive' not in panels[0].elem_classes
	assert 'is-inactive' in panels[1].elem_classes
	assert 'is-inactive' in panels[2].elem_classes

	updates = workspace_tabs.apply_tab('process')
	assert len(updates) == 3
	assert all('visible' not in update for update in updates)
	assert workspace_tabs.get_active_tab() == 'process'
	assert updates[1]['variant'] == 'primary'
	assert updates[0]['variant'] == 'secondary'

	script = workspace_tabs.tab_script('face')
	assert 'ws-tab-panel-' in script
	assert 'ws-tab-btn-' in script
	assert 'is-inactive' in script
	assert 'visible=False' not in script

	translator.set_language('en')
	assert translator.get('uis.workspace_tab_labels.media') == 'Source & Target'
	assert translator.get('uis.workspace_tab_labels.process') == 'Processors'
	assert translator.get('uis.workspace_tab_labels.face') == 'Face & Mask'
	workspace_tabs.reset_tab()


def test_shell_nav_has_four_views_and_maps_legacy_views() -> None:
	assert shell_nav.UI_VIEWS == [ 'workspace', 'models', 'advanced', 'about' ]
	assert 'process' not in shell_nav.UI_VIEWS

	with tempfile.TemporaryDirectory() as temporary_directory:
		config_path = Path(temporary_directory) / 'facefusion.ini'
		state_manager.init_item('config_path', str(config_path))

		for legacy in [ 'process', 'media' ]:
			config_path.write_text(f'[uis]\nui_theme = dark\nui_view = {legacy}\n', encoding = 'utf-8')
			assert shell_nav.read_ui_view() == 'workspace'


def test_labels_and_media_queries_are_gradio_safe() -> None:
	translator.set_language('zh')
	state_manager.init_item('config_path', 'facefusion.ini')

	assert panel_layout.panel_label('face_selector') == '选脸（顺序、年龄）'
	assert panel_layout.panel_label('age_modifier') == '年龄'
	css = Path('facefusion/uis/assets/overrides.css').read_text(encoding = 'utf-8')
	assert 'ff-preview-dock' not in css
	assert 'ff-workspace-tabs' in css
	assert 'ff-preview-runbar' in css
	in_media = False
	brace_depth = 0
	for line in css.splitlines():
		stripped = line.strip()
		if stripped.startswith('@media'):
			in_media = True
			brace_depth = 0
		if in_media:
			if ':root' in stripped:
				raise AssertionError(f':root inside @media breaks Gradio CSS scoping: {stripped}')
			brace_depth += stripped.count('{') - stripped.count('}')
			if brace_depth <= 0 and '}' in stripped:
				in_media = False
	translator.set_language('en')


def test_default_layout_two_pane_studio_structure() -> None:
	from facefusion.uis.layouts import default as default_layout
	from facefusion.program import create_program
	from facefusion.core import apply_args

	translator.set_language('zh')
	with tempfile.TemporaryDirectory() as temporary_directory:
		config_path = Path(temporary_directory) / 'facefusion.ini'
		config_path.write_text('[uis]\nui_theme = dark\nui_view = process\n', encoding = 'utf-8')
		program = create_program()
		args = vars(program.parse_args([ 'run', '--config-path', str(config_path), '--jobs-path', str(Path(temporary_directory) / 'jobs') ]))
		apply_args(args, state_manager.init_item)
		_reset_panels()

		with gradio.Blocks() as layout:
			default_layout.render()
			default_layout.listen()
		elem_ids = [ getattr(block, 'elem_id', None) for block in layout.blocks.values() if getattr(block, 'elem_id', None) ]

		assert 'shell-view-workspace' in elem_ids
		assert 'shell-view-models' in elem_ids
		assert 'shell-view-advanced' in elem_ids
		assert 'shell-view-about' in elem_ids
		assert 'shell-view-process' not in elem_ids
		assert 'shell-pane-inspector' in elem_ids
		assert 'shell-pane-preview' in elem_ids
		assert 'shell-job-panel' not in elem_ids
		assert 'ff-workspace-tabs' in elem_ids
		assert 'ws-tab-panel-media' in elem_ids
		assert 'ws-tab-panel-process' in elem_ids
		assert 'ws-tab-panel-face' in elem_ids
		assert 'ff-preview-runbar' in elem_ids
		assert 'ff-runbar-drawer' in elem_ids
		assert 'ff-preview-dock' not in elem_ids
		assert 'ff-dock-settings' not in elem_ids
		assert len(elem_ids) == len(set(elem_ids)), 'Duplicate elem_id found in default layout'
		assert 'ff-panel-face_masker' in elem_ids
		assert 'ff-panel-face_selector' in elem_ids
		assert 'ff-panel-processors' in elem_ids
		assert 'ff-panel-face_swapper' in elem_ids
		workspace_tabs.reset_tab()


if __name__ == '__main__':
	test_default_open_panels_and_persistence()
	test_section_renders_clean_accordion_without_dock()
	test_step_options_follow_selected_processors()
	test_workspace_tabs_switch_via_css_without_unmounting()
	test_shell_nav_has_four_views_and_maps_legacy_views()
	test_labels_and_media_queries_are_gradio_safe()
	print('panel-layout checks passed')
