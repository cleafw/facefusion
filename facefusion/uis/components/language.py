import os
import sys
from configparser import ConfigParser
from typing import Optional

import gradio

from facefusion import state_manager, translator
from facefusion.types import Language
from facefusion.uis.ui_helper import fixed_dropdown, labeled_choices

LANGUAGE_VALUES = [ 'zh', 'en' ]

LANGUAGE_DROPDOWN : Optional[gradio.Dropdown] = None


def render() -> None:
	global LANGUAGE_DROPDOWN

	LANGUAGE_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.language_dropdown'),
		choices = labeled_choices(LANGUAGE_VALUES, 'uis.language_labels'),
		value = state_manager.get_item('language') or translator.get_language(),
		show_label = False,
		scale = 0,
		min_width = 0,
		elem_classes = [ 'shell-control', 'chrome-select' ]
	)


def listen() -> None:
	LANGUAGE_DROPDOWN.change(update_language, inputs = LANGUAGE_DROPDOWN)


def update_language(language : Language) -> None:
	current_language = state_manager.get_item('language') or translator.get_language()

	if language == current_language:
		return

	persist_language(language)
	state_manager.set_item('language', language)
	translator.set_language(language)
	restart_with_language(language)


def persist_language(language : Language) -> None:
	config_path = state_manager.get_item('config_path') or 'facefusion.ini'
	config_parser = ConfigParser()
	config_parser.read(config_path, encoding = 'utf-8')

	if not config_parser.has_section('misc'):
		config_parser.add_section('misc')

	config_parser.set('misc', 'language', language)

	with open(config_path, 'w', encoding = 'utf-8') as config_file:
		config_parser.write(config_file)


def restart_with_language(language : Language) -> None:
	filtered_argv = []
	skip_next = False

	for argument in sys.argv:
		if skip_next:
			skip_next = False
			continue
		if argument == '--language':
			skip_next = True
			continue
		if argument.startswith('--language='):
			continue
		filtered_argv.append(argument)

	filtered_argv.extend([ '--language', language ])
	os.execv(sys.executable, [ sys.executable ] + filtered_argv)
