import os
from configparser import ConfigParser
from typing import Optional

import gradio

from facefusion import state_manager, translator

THEME_DROPDOWN : Optional[gradio.Dropdown] = None
UI_THEMES = [ 'dark', 'light' ]
BILIBILI_URL = 'https://space.bilibili.com/40005809'

THEME_APPLY_JS = """
(mode) => {
	const apply = (value) => {
		const dark = value === 'dark';
		document.body.classList.toggle('dark', dark);
		document.documentElement.classList.toggle('dark', dark);
		document.querySelectorAll('.gradio-container').forEach((el) => el.classList.toggle('dark', dark));
		document.documentElement.dataset.theme = dark ? 'dark' : 'light';
		document.documentElement.style.colorScheme = dark ? 'dark' : 'light';
	};
	apply(mode);
	return mode;
}
"""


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
	}};
	apply();
	setTimeout(apply, 50);
	setTimeout(apply, 300);
	setTimeout(apply, 1000);
}}
""".format(dark = 'true' if mode == 'dark' else 'false')


def render() -> None:
	global THEME_DROPDOWN

	THEME_DROPDOWN = gradio.Dropdown(
		label = translator.get('uis.ui_theme_dropdown'),
		info = translator.get('uis.ui_theme_info'),
		choices = [ (translator.get('uis.ui_theme_labels.' + theme) or theme, theme) for theme in UI_THEMES ],
		value = read_ui_theme(),
		elem_classes = [ 'shell-control' ]
	)


def listen() -> None:
	THEME_DROPDOWN.change(persist_ui_theme, inputs = THEME_DROPDOWN, outputs = THEME_DROPDOWN, js = THEME_APPLY_JS)


def persist_ui_theme(ui_theme : str) -> gradio.Dropdown:
	if ui_theme not in UI_THEMES:
		ui_theme = read_ui_theme()

	write_ui_theme(ui_theme)
	return gradio.Dropdown(value = ui_theme)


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
