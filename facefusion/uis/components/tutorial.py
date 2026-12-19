import os
from typing import List, Optional

import gradio

from facefusion import config, state_manager, translator

TUTORIAL_ACCORDION : Optional[gradio.Accordion] = None
TUTORIAL_DISMISS_BUTTON : Optional[gradio.Button] = None


def render() -> None:
	global TUTORIAL_ACCORDION
	global TUTORIAL_DISMISS_BUTTON

	with gradio.Accordion(label = translator.get('uis.tutorial_accordion'), open = resolve_show_guide(), elem_classes = 'tutorial-accordion') as TUTORIAL_ACCORDION:
		gradio.Markdown(
			value = translator.get('uis.tutorial_markdown'),
			elem_classes = 'tutorial-copy'
		)
		TUTORIAL_DISMISS_BUTTON = gradio.Button(
			value = translator.get('uis.tutorial_dismiss_button'),
			size = 'sm'
		)
	with gradio.Accordion(label = translator.get('uis.glossary_accordion'), open = False, elem_classes = 'glossary-accordion'):
		gradio.Markdown(
			value = translator.get('uis.glossary_markdown'),
			elem_classes = 'tutorial-copy'
		)


def listen() -> None:
	TUTORIAL_DISMISS_BUTTON.click(dismiss_guide, outputs = TUTORIAL_ACCORDION)


def dismiss_guide() -> gradio.Accordion:
	persist_show_guide(False)
	return gradio.Accordion(open = False)


def resolve_show_guide() -> bool:
	show_guide = config.get_bool_value('uis', 'show_guide', 'False')
	if show_guide is None:
		return False
	return show_guide


def persist_show_guide(show_guide : bool) -> None:
	config_path = state_manager.get_item('config_path') or 'facefusion.ini'
	value = 'true' if show_guide else 'false'
	lines = read_config_lines(config_path)
	updated_lines = upsert_show_guide(lines, value)

	with open(config_path, 'w', encoding = 'utf-8', newline = '') as config_file:
		config_file.writelines(updated_lines)


def read_config_lines(config_path : str) -> List[str]:
	if not os.path.exists(config_path):
		return []

	with open(config_path, 'r', encoding = 'utf-8') as config_file:
		return config_file.readlines()


def upsert_show_guide(lines : List[str], value : str) -> List[str]:
	updated_lines = list(lines)
	section_start = None
	section_end = len(updated_lines)
	key_index = None

	for index, line in enumerate(updated_lines):
		stripped = line.strip()
		if stripped.startswith('[') and stripped.endswith(']'):
			if section_start is not None:
				section_end = index
				break
			if stripped.lower() == '[uis]':
				section_start = index
		elif section_start is not None and stripped.split('=', 1)[0].strip().lower() == 'show_guide':
			key_index = index

	new_line = 'show_guide = ' + value + detect_newline(updated_lines)
	if key_index is not None:
		updated_lines[key_index] = new_line
		return ensure_trailing_newline(updated_lines)
	if section_start is not None:
		insert_at = section_end
		while insert_at > section_start + 1 and not updated_lines[insert_at - 1].strip():
			insert_at -= 1
		updated_lines.insert(insert_at, new_line)
		return ensure_trailing_newline(updated_lines)
	if updated_lines and not updated_lines[-1].endswith('\n'):
		updated_lines[-1] = updated_lines[-1] + '\n'
	if updated_lines and updated_lines[-1].strip():
		updated_lines.append('\n')
	updated_lines.extend([ '[uis]\n', new_line ])
	return updated_lines


def detect_newline(lines : List[str]) -> str:
	for line in lines:
		if line.endswith('\r\n'):
			return '\r\n'
	return '\n'


def ensure_trailing_newline(lines : List[str]) -> List[str]:
	newline = detect_newline(lines)
	if lines and not lines[-1].endswith('\n'):
		lines[-1] = lines[-1] + newline
	return lines
