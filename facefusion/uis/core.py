import importlib
import logging
import os
import warnings
from types import ModuleType
from typing import Any, Dict, List, Optional

import gradio
from gradio.themes import Size

import facefusion.uis.overrides as uis_overrides
from facefusion import logger, metadata, state_manager, translator
from facefusion.uis.components.theme import theme_boot_script
from facefusion.exit_helper import hard_exit
from facefusion.filesystem import resolve_relative_path
from facefusion.uis.types import Component, ComponentName

UI_COMPONENTS: Dict[ComponentName, Component] = {}
UI_LAYOUT_MODULES : List[ModuleType] = []
UI_LAYOUT_METHODS =\
[
	'pre_check',
	'render',
	'listen',
	'run'
]


def load_ui_layout_module(ui_layout : str) -> Any:
	try:
		ui_layout_module = importlib.import_module('facefusion.uis.layouts.' + ui_layout)
		for method_name in UI_LAYOUT_METHODS:
			if not hasattr(ui_layout_module, method_name):
				raise NotImplementedError
	except ModuleNotFoundError as exception:
		logger.error(translator.get('ui_layout_not_loaded').format(ui_layout = ui_layout), __name__)
		logger.debug(exception.msg, __name__)
		hard_exit(1)
	except NotImplementedError:
		logger.error(translator.get('ui_layout_not_implemented').format(ui_layout = ui_layout), __name__)
		hard_exit(1)
	return ui_layout_module


def get_ui_layouts_modules(ui_layouts : List[str]) -> List[ModuleType]:
	if not UI_LAYOUT_MODULES:
		for ui_layout in ui_layouts:
			ui_layout_module = load_ui_layout_module(ui_layout)
			UI_LAYOUT_MODULES.append(ui_layout_module)
	return UI_LAYOUT_MODULES


def get_ui_component(component_name : ComponentName) -> Optional[Component]:
	if component_name in UI_COMPONENTS:
		return UI_COMPONENTS[component_name]
	return None


def get_ui_components(component_names : List[ComponentName]) -> Optional[List[Component]]:
	ui_components = []

	for component_name in component_names:
		component = get_ui_component(component_name)
		if component:
			ui_components.append(component)
	return ui_components


def register_ui_component(component_name : ComponentName, component: Component) -> None:
	UI_COMPONENTS[component_name] = component


def init() -> None:
	os.environ['GRADIO_ANALYTICS_ENABLED'] = '0'
	os.environ['GRADIO_TEMP_DIR'] = os.path.join(state_manager.get_item('temp_path'), 'gradio')

	logging.getLogger('asyncio').setLevel(logging.CRITICAL)
	warnings.filterwarnings('ignore', category = UserWarning, module = 'gradio')
	gradio.processing_utils._check_allowed = uis_overrides.mock
	gradio.processing_utils.convert_video_to_playable_mp4 = uis_overrides.convert_video_to_playable_mp4
	gradio.components.Number.raise_if_out_of_bounds = uis_overrides.mock #type:ignore[method-assign]


def compose_boot_scripts(theme_js : str, panel_js : str) -> str:
	def body(script : str) -> str:
		text = script.strip()

		if text.startswith('() =>'):
			text = text[5:].strip()

		if text.startswith('{') and text.endswith('}'):
			text = text[1:-1].strip()

		return text

	return '() => {\n' + body(theme_js) + '\n' + body(panel_js) + '\n}'


def launch() -> None:
	from facefusion.uis.components.panel_layout import boot_script as panel_boot_script

	ui_layouts_total = len(state_manager.get_item('ui_layouts'))
	with gradio.Blocks(theme = get_theme(), css = get_css(), js = compose_boot_scripts(theme_boot_script(), panel_boot_script()), title = metadata.get('name') + ' ' + metadata.get('version'), fill_width = True) as ui:
		for ui_layout in state_manager.get_item('ui_layouts'):
			ui_layout_module = load_ui_layout_module(ui_layout)

			if ui_layouts_total > 1:
				with gradio.Tab(ui_layout):
					ui_layout_module.render()
					ui_layout_module.listen()
			else:
				ui_layout_module.render()
				ui_layout_module.listen()

	from facefusion.uis.components.quit import bind_blocks

	bind_blocks(ui)

	for ui_layout in state_manager.get_item('ui_layouts'):
		ui_layout_module = load_ui_layout_module(ui_layout)
		ui_layout_module.run(ui)


def get_theme() -> gradio.Theme:
	return gradio.themes.Base(
		primary_hue = gradio.themes.Color(
			name = 'evidlane',
			c50 = '#e7f6f6',
			c100 = '#c9ecec',
			c200 = '#99d8da',
			c300 = '#5cddb3',
			c400 = '#2aa89a',
			c500 = '#007d80',
			c600 = '#006b6e',
			c700 = '#267e65',
			c800 = '#08324b',
			c900 = '#06263a',
			c950 = '#041820'
		),
		secondary_hue = gradio.themes.Color(
			name = 'evidlane-navy',
			c50 = '#f8fbfa',
			c100 = '#edf3f2',
			c200 = '#dce7e7',
			c300 = '#bddcda',
			c400 = '#8ebfbc',
			c500 = '#4d6b70',
			c600 = '#365c66',
			c700 = '#173841',
			c800 = '#08324b',
			c900 = '#06263a',
			c950 = '#101010'
		),
		neutral_hue = gradio.themes.Color(
			name = 'evidlane-neutral',
			c50 = '#f8fbfa',
			c100 = '#edf3f2',
			c200 = '#dce7e7',
			c300 = '#bddcda',
			c400 = '#8ebfbc',
			c500 = '#4d6b70',
			c600 = '#365c66',
			c700 = '#173841',
			c800 = '#242424',
			c900 = '#1c1c1c',
			c950 = '#101010'
		),
		radius_size = Size(
			xxs = '8px',
			xs = '8px',
			sm = '8px',
			md = '12px',
			lg = '12px',
			xl = '12px',
			xxl = '12px'
		),
		font = [ 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', 'Noto Sans SC', 'sans-serif' ]
	).set(
		body_background_fill = '#dce7e7',
		body_background_fill_dark = '#101b21',
		body_text_color = '#173841',
		body_text_color_dark = '#e7f5f2',
		body_text_color_subdued = '#4d6b70',
		body_text_color_subdued_dark = '#c1dcda',
		body_text_size = '0.95rem',
		background_fill_primary = '#dce7e7',
		background_fill_primary_dark = '#101b21',
		background_fill_secondary = '#edf3f2',
		background_fill_secondary_dark = '#17272c',
		block_background_fill = '#f8fbfa',
		block_background_fill_dark = '#17272c',
		block_border_width = '1px',
		block_border_color = '#bddcda',
		block_border_color_dark = '#295d5a',
		block_label_background_fill = '#e4f3f1',
		block_label_background_fill_dark = '#1a3336',
		block_label_border_width = 'none',
		block_label_margin = '0.5rem',
		block_label_radius = '*radius_md',
		block_label_text_color = '#173841',
		block_label_text_size = '0.9rem',
		block_label_text_color_dark = '#e7f5f2',
		block_label_text_weight = '600',
		block_title_background_fill = '#e4f3f1',
		block_title_background_fill_dark = '#1a3336',
		block_title_padding = '*block_label_padding',
		block_title_radius = '*block_label_radius',
		block_title_text_color = '#173841',
		block_title_text_color_dark = '#e7f5f2',
		block_title_text_size = '0.95rem',
		block_title_text_weight = '600',
		block_padding = '0.65rem',
		border_color_accent = '#007d80',
		border_color_accent_dark = '#67ddd3',
		border_color_accent_subdued = '#bddcda',
		border_color_accent_subdued_dark = '#295d5a',
		border_color_primary = '#bddcda',
		border_color_primary_dark = '#295d5a',
		color_accent = '#007d80',
		color_accent_soft = 'rgba(0, 125, 128, 0.12)',
		color_accent_soft_dark = 'rgba(103, 221, 211, 0.14)',
		link_text_color = '#007d80',
		link_text_color_dark = '#67ddd3',
		link_text_color_hover = '#006b6e',
		link_text_color_hover_dark = '#8be9dc',
		button_large_padding = '2rem 0.5rem',
		button_large_text_weight = 'normal',
		button_primary_background_fill = '#007d80',
		button_primary_background_fill_hover = '#006b6e',
		button_primary_background_fill_dark = '#67ddd3',
		button_primary_background_fill_hover_dark = '#8be9dc',
		button_primary_text_color = '#f6fffe',
		button_primary_text_color_dark = '#071f2e',
		button_secondary_background_fill = '#ffffff',
		button_secondary_background_fill_dark = '#1a3336',
		button_secondary_background_fill_hover = '#e4f3f1',
		button_secondary_background_fill_hover_dark = '#173938',
		button_secondary_text_color = '#173841',
		button_secondary_text_color_dark = '#e7f5f2',
		button_small_padding = '0.75rem',
		button_small_text_size = '0.875rem',
		checkbox_background_color = '#ffffff',
		checkbox_background_color_dark = '#071f2e',
		checkbox_background_color_selected = '#007d80',
		checkbox_background_color_selected_dark = '#67ddd3',
		checkbox_label_background_fill = '#f8fbfa',
		checkbox_label_background_fill_dark = '#1a3336',
		checkbox_label_background_fill_hover = '#e4f3f1',
		checkbox_label_background_fill_hover_dark = '#173938',
		checkbox_label_background_fill_selected = '#007d80',
		checkbox_label_background_fill_selected_dark = '#67ddd3',
		checkbox_label_text_color_selected = '#f6fffe',
		checkbox_label_text_color_selected_dark = '#071f2e',
		error_background_fill = '#ffffff',
		error_background_fill_dark = '#17272c',
		error_text_color = '#b42334',
		error_text_color_dark = '#c44758',
		input_background_fill = '#ffffff',
		input_background_fill_dark = '#071f2e',
		input_border_color = '#bddcda',
		input_border_color_dark = '#295d5a',
		shadow_drop = 'none',
		slider_color = '#007d80',
		slider_color_dark = '#67ddd3'
	)


def get_css() -> str:
	overrides_css_path = resolve_relative_path('uis/assets/overrides.css')
	return open(overrides_css_path).read()
