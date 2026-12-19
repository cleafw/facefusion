import os
from configparser import ConfigParser
from typing import Optional

import gradio

from facefusion import state_manager, translator
from facefusion.uis.ui_helper import fixed_dropdown, labeled_choices

THEME_DROPDOWN : Optional[gradio.Dropdown] = None
UI_THEMES = [ 'dark', 'light' ]
BILIBILI_URL = 'https://space.bilibili.com/40005809'

RANGE_THUMB_CSS = """
input[type="range"]::-webkit-slider-thumb {
	appearance: none;
	background: var(--ff-accent) !important;
	background-color: var(--ff-accent) !important;
	border: 2px solid var(--ff-surface-raised) !important;
	box-shadow: 0 1px 3px rgba(0, 0, 0, 0.22) !important;
	border-radius: 50%;
	height: 1.08rem;
	width: 1.08rem;
}
input[type="range"]::-moz-range-thumb {
	background: var(--ff-accent) !important;
	background-color: var(--ff-accent) !important;
	border: 2px solid var(--ff-surface-raised) !important;
	box-shadow: 0 1px 3px rgba(0, 0, 0, 0.22) !important;
	border-radius: 50%;
	height: 1.08rem;
	width: 1.08rem;
}
"""

THEME_APPLY_JS = """
(mode) => {
	const apply = (value) => {
		const dark = value === 'dark';
		document.body.classList.toggle('dark', dark);
		document.documentElement.classList.toggle('dark', dark);
		document.querySelectorAll('.gradio-container').forEach((el) => el.classList.toggle('dark', dark));
		document.documentElement.dataset.theme = dark ? 'dark' : 'light';
		document.documentElement.style.colorScheme = dark ? 'dark' : 'light';
		let style = document.getElementById('ff-range-thumb');
		if (!style) {
			style = document.createElement('style');
			style.id = 'ff-range-thumb';
			document.head.appendChild(style);
		}
		style.textContent = `RANGE_THUMB_PLACEHOLDER`;
	};
	apply(mode);
	return mode;
}
""".replace('RANGE_THUMB_PLACEHOLDER', RANGE_THUMB_CSS.replace('\n', ' '))


def read_ui_theme() -> str:
	config_path = state_manager.get_item('config_path') or 'facefusion.ini'
	config_parser = ConfigParser()

	if os.path.exists(config_path):
		config_parser.read(config_path, encoding = 'utf-8')

	if config_parser.has_option('uis', 'ui_theme'):
		value = config_parser.get('uis', 'ui_theme').strip()
		if value in UI_THEMES:
			return value

	return 'dark'


def theme_boot_script() -> str:
	mode = read_ui_theme()
	return """
() => {{
	const apply = () => {{
		const dark = {dark};
		document.body.classList.toggle('dark', dark);
		document.documentElement.classList.toggle('dark', dark);
		document.querySelectorAll('.gradio-container').forEach((el) => el.classList.toggle('dark', dark));
		document.documentElement.dataset.theme = dark ? 'dark' : 'light';
		document.documentElement.style.colorScheme = dark ? 'dark' : 'light';
		let style = document.getElementById('ff-range-thumb');
		if (!style) {{
			style = document.createElement('style');
			style.id = 'ff-range-thumb';
			document.head.appendChild(style);
		}}
		style.textContent = '{thumb_css}';
	}};
	apply();
	setTimeout(apply, 50);
	setTimeout(apply, 300);
	setTimeout(apply, 1000);
}}
""".format(dark = 'true' if mode == 'dark' else 'false', thumb_css = RANGE_THUMB_CSS.replace('\n', ' ').replace("'", "\\'"))


def render() -> None:
	global THEME_DROPDOWN

	THEME_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.ui_theme_dropdown'),
		choices = labeled_choices(UI_THEMES, 'uis.ui_theme_labels'),
		value = read_ui_theme(),
		show_label = False,
		scale = 0,
		min_width = 0,
		elem_classes = [ 'shell-control', 'chrome-select' ]
	)


def listen() -> None:
	THEME_DROPDOWN.change(persist_ui_theme, inputs = THEME_DROPDOWN, outputs = THEME_DROPDOWN, js = THEME_APPLY_JS)


def persist_ui_theme(ui_theme : str) -> dict:
	if ui_theme not in UI_THEMES:
		ui_theme = read_ui_theme()

	write_ui_theme(ui_theme)
	return gradio.update(value = ui_theme)


def write_ui_theme(ui_theme : str) -> None:
	config_path = state_manager.get_item('config_path') or 'facefusion.ini'
	config_parser = ConfigParser()

	if os.path.exists(config_path):
		config_parser.read(config_path, encoding = 'utf-8')

	if not config_parser.has_section('uis'):
		config_parser.add_section('uis')

	config_parser.set('uis', 'ui_theme', ui_theme)

	with open(config_path, 'w', encoding = 'utf-8') as config_file:
		config_parser.write(config_file)
