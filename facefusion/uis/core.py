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


def model_badge_boot_script() -> str:
	return """
() => {
	const isLocal = (text) => /^(?:[\\u2713\\u2714]\\s*)?\\[(已下载|Local)\\]/.test(text);
	const isRemote = (text) => /^(?:[\\u2713\\u2714]\\s*)?\\[(需下载|Download)\\]/.test(text);
	const tagNode = (node, text) => {
		if (!node || !node.classList) return;
		const clean = (text || '').trim();
		const local = isLocal(clean);
		const remote = !local && isRemote(clean);
		node.classList.toggle('ff-model-local', local);
		node.classList.toggle('ff-model-remote', remote);
	};
	const syncModelBadges = () => {
		document.querySelectorAll('ul.options li.item').forEach((item) => {
			tagNode(item, item.textContent || '');
		});
		document.querySelectorAll('.wrap-inner').forEach((wrap) => {
			const input = wrap.querySelector('input');
			if (input) tagNode(wrap, input.value || '');
		});
	};
	syncModelBadges();
	let badgeTimer = null;
	const scheduleSync = () => {
		requestAnimationFrame(syncModelBadges);
		clearTimeout(badgeTimer);
		badgeTimer = setTimeout(syncModelBadges, 35);
	};
	const observer = new MutationObserver(scheduleSync);
	if (document.body) {
		observer.observe(document.body, { childList: true, subtree: true, characterData: true, attributes: true, attributeFilter: ['value', 'class'] });
	}
	document.addEventListener('click', scheduleSync, true);
	document.addEventListener('focusin', scheduleSync, true);
	document.addEventListener('change', scheduleSync, true);
}
"""


def compose_boot_scripts(*scripts : str) -> str:
	def body(script : str) -> str:
		text = script.strip()

		if text.startswith('() =>'):
			text = text[5:].strip()

		if text.startswith('{') and text.endswith('}'):
			text = text[1:-1].strip()

		return text

	parts = [ '(() => {\n' + body(script) + '\n})();' for script in scripts if script ]
	return '() => {\n' + '\n'.join(parts) + '\n}'


def launch() -> None:
	from facefusion.uis.components.panel_layout import boot_script as panel_boot_script
	from facefusion.uis.components.preview import preview_boot_script
	from facefusion.uis.components.target import browse_boot_script

	ui_layouts_total = len(state_manager.get_item('ui_layouts'))
	with gradio.Blocks(theme = get_theme(), css = get_css(), js = compose_boot_scripts(theme_boot_script(), panel_boot_script(), model_badge_boot_script(), browse_boot_script(), preview_boot_script()), title = metadata.get('name') + ' ' + metadata.get('version'), fill_width = True) as ui:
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
			name = 'studio-teal',
			c50 = '#f0fdfa',
			c100 = '#ccfbf1',
			c200 = '#99f6e4',
			c300 = '#5eead4',
			c400 = '#2dd4bf',
			c500 = '#14b8a6',
			c600 = '#0d9488',
			c700 = '#0f766e',
			c800 = '#115e59',
			c900 = '#134e4a',
			c950 = '#042f2e'
		),
		secondary_hue = gradio.themes.Color(
			name = 'studio-slate',
			c50 = '#f8fafc',
			c100 = '#f1f5f9',
			c200 = '#e2e8f0',
			c300 = '#cbd5e1',
			c400 = '#94a3b8',
			c500 = '#64748b',
			c600 = '#475569',
			c700 = '#334155',
			c800 = '#1e293b',
			c900 = '#0f172a',
			c950 = '#020617'
		),
		neutral_hue = gradio.themes.Color(
			name = 'studio-neutral',
			c50 = '#f8fafc',
			c100 = '#f1f5f9',
			c200 = '#e2e8f0',
			c300 = '#cbd5e1',
			c400 = '#94a3b8',
			c500 = '#64748b',
			c600 = '#475569',
			c700 = '#334155',
			c800 = '#1c222b',
			c900 = '#161b22',
			c950 = '#0d1117'
		),
		radius_size = Size(
			xxs = '6px',
			xs = '6px',
			sm = '8px',
			md = '10px',
			lg = '12px',
			xl = '14px',
			xxl = '16px'
		),
		font = [ 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', 'Noto Sans SC', 'sans-serif' ]
	).set(
		body_background_fill = '#f3f5f9',
		body_background_fill_dark = '#0d1117',
		body_text_color = '#0f172a',
		body_text_color_dark = '#f1f5f9',
		body_text_color_subdued = '#64748b',
		body_text_color_subdued_dark = '#94a3b8',
		body_text_size = '0.9rem',
		background_fill_primary = '#f3f5f9',
		background_fill_primary_dark = '#0d1117',
		background_fill_secondary = '#f8fafc',
		background_fill_secondary_dark = '#161b22',
		block_background_fill = '#ffffff',
		block_background_fill_dark = '#161b22',
		block_border_width = '1px',
		block_border_color = '#e2e8f0',
		block_border_color_dark = '#2a3240',
		block_label_background_fill = '#f1f5f9',
		block_label_background_fill_dark = '#212834',
		block_label_border_width = 'none',
		block_label_margin = '0.35rem',
		block_label_padding = '0.25rem 0.55rem',
		block_label_radius = '*radius_sm',
		block_label_text_color = '#334155',
		block_label_text_size = '0.82rem',
		block_label_text_color_dark = '#e2e8f0',
		block_label_text_weight = '600',
		block_title_background_fill = '#f1f5f9',
		block_title_background_fill_dark = '#212834',
		block_title_padding = '0.45rem 0.75rem',
		block_title_radius = '*block_label_radius',
		block_title_text_color = '#0f172a',
		block_title_text_color_dark = '#f1f5f9',
		block_title_text_size = '0.88rem',
		block_title_text_weight = '600',
		block_padding = '0.6rem',
		border_color_accent = '#0d9488',
		border_color_accent_dark = '#2dd4bf',
		border_color_accent_subdued = '#cbd5e1',
		border_color_accent_subdued_dark = '#2a3240',
		border_color_primary = '#e2e8f0',
		border_color_primary_dark = '#2a3240',
		color_accent = '#0d9488',
		color_accent_soft = 'rgba(13, 148, 136, 0.10)',
		color_accent_soft_dark = 'rgba(45, 212, 191, 0.14)',
		link_text_color = '#0d9488',
		link_text_color_dark = '#2dd4bf',
		link_text_color_hover = '#0f766e',
		link_text_color_hover_dark = '#5eead4',
		button_large_padding = '0.6rem 1rem',
		button_large_text_weight = '600',
		button_primary_background_fill = '#0d9488',
		button_primary_background_fill_hover = '#0f766e',
		button_primary_background_fill_dark = '#2dd4bf',
		button_primary_background_fill_hover_dark = '#5eead4',
		button_primary_text_color = '#ffffff',
		button_primary_text_color_dark = '#042f2e',
		button_secondary_background_fill = '#ffffff',
		button_secondary_background_fill_dark = '#212834',
		button_secondary_background_fill_hover = '#f1f5f9',
		button_secondary_background_fill_hover_dark = '#2b3444',
		button_secondary_text_color = '#1e293b',
		button_secondary_text_color_dark = '#e2e8f0',
		button_secondary_border_color = '#cbd5e1',
		button_secondary_border_color_dark = '#333d4d',
		button_small_padding = '0.45rem 0.85rem',
		button_small_text_size = '0.84rem',
		checkbox_background_color = '#ffffff',
		checkbox_background_color_dark = '#12171f',
		checkbox_background_color_selected = '#0d9488',
		checkbox_background_color_selected_dark = '#2dd4bf',
		checkbox_label_background_fill = '#ffffff',
		checkbox_label_background_fill_dark = '#1c222b',
		checkbox_label_background_fill_hover = '#f8fafc',
		checkbox_label_background_fill_hover_dark = '#252d3a',
		checkbox_label_background_fill_selected = '#0d9488',
		checkbox_label_background_fill_selected_dark = '#2dd4bf',
		checkbox_label_padding = '0.45rem 0.75rem',
		checkbox_label_text_color = '#1e293b',
		checkbox_label_text_color_dark = '#e2e8f0',
		checkbox_label_text_color_selected = '#ffffff',
		checkbox_label_text_color_selected_dark = '#042f2e',
		error_background_fill = '#fef2f2',
		error_background_fill_dark = '#2a1619',
		error_text_color = '#dc2626',
		error_text_color_dark = '#fca5a5',
		input_background_fill = '#ffffff',
		input_background_fill_dark = '#12171f',
		input_border_color = '#cbd5e1',
		input_border_color_dark = '#303948',
		input_padding = '0.48rem 0.72rem',
		shadow_drop = 'none',
		slider_color = '#0d9488',
		slider_color_dark = '#2dd4bf'
	)


def get_css() -> str:
	overrides_css_path = resolve_relative_path('uis/assets/overrides.css')
	return open(overrides_css_path, encoding = 'utf-8').read()
