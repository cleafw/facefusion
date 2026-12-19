import os
import tempfile
from pathlib import Path
from typing import List, Optional

import gradio

from facefusion import state_manager, translator
from facefusion.choices import image_formats, video_formats
from facefusion.filesystem import create_directory
from facefusion.uis.core import register_ui_component

OUTPUT_PATH_TEXTBOX : Optional[gradio.Textbox] = None
OUTPUT_IMAGE : Optional[gradio.Image] = None
OUTPUT_VIDEO : Optional[gradio.Video] = None
_OUTPUT_FILE_EXTENSIONS = { '.' + extension for extension in (*image_formats, *video_formats) }
_OUTPUT_FILE_EXTENSIONS.update({ '.jpg', '.tif', '.gif', '.mpg' })


def render() -> None:
	global OUTPUT_PATH_TEXTBOX
	global OUTPUT_IMAGE
	global OUTPUT_VIDEO

	output_path = resolve_startup_output_path()
	state_manager.set_item('output_path', output_path)
	OUTPUT_PATH_TEXTBOX = gradio.Textbox(
		label = translator.get('uis.output_path_textbox'),
		value = output_path,
		max_lines = 1
	)
	OUTPUT_IMAGE = gradio.Image(
		label = translator.get('uis.output_image_or_video'),
		visible = False,
		height = 200,
		elem_classes = [ 'ff-media-thumb', 'ff-output-media' ]
	)
	OUTPUT_VIDEO = gradio.Video(
		label = translator.get('uis.output_image_or_video'),
		visible = False,
		height = 200,
		elem_classes = [ 'ff-media-thumb', 'ff-output-media' ]
	)


def listen() -> None:
	OUTPUT_PATH_TEXTBOX.change(update_output_path, inputs = OUTPUT_PATH_TEXTBOX, outputs = OUTPUT_PATH_TEXTBOX)
	register_ui_component('output_image', OUTPUT_IMAGE)
	register_ui_component('output_video', OUTPUT_VIDEO)


def update_output_path(output_path : str) -> dict:
	if not _has_text(output_path):
		resolved = default_output_directory()
		if read_saved_output_path():
			write_saved_output_path('')
		state_manager.set_item('output_path', resolved)
		return gradio.update(value = resolved)

	ensured = ensure_output_path(output_path)

	if not ensured:
		resolved = ensure_output_path(state_manager.get_item('output_path')) or default_output_directory()
		state_manager.set_item('output_path', resolved)
		return gradio.update(value = resolved)

	if _same_path(ensured, state_manager.get_item('output_path')):
		return gradio.update(value = ensured)

	state_manager.set_item('output_path', ensured)
	write_saved_output_path(ensured)
	return gradio.update(value = ensured)


def resolve_startup_output_path() -> str:
	current = state_manager.get_item('output_path')
	ensured = ensure_output_path(current)

	if ensured:
		return ensured

	if not _has_text(current):
		ensured = ensure_output_path(read_saved_output_path())
		if ensured:
			return ensured

	return default_output_directory()


def ensure_output_path(output_path : Optional[str]) -> Optional[str]:
	if not _has_text(output_path):
		return None

	text = str(output_path).strip()
	if text[0] == text[-1] and text[0] in ('"', "'"):
		text = text[1:-1].strip()
	if not text or '\n' in text or '\r' in text:
		return None

	normalized = os.path.normpath(text)

	try:
		if os.path.isdir(normalized) or os.path.isfile(normalized):
			return normalized
		extension = os.path.splitext(normalized)[1].lower()
		if extension in _OUTPUT_FILE_EXTENSIONS:
			parent = os.path.dirname(normalized) or '.'
			if create_directory(parent):
				return normalized
			return None
		if create_directory(normalized):
			return normalized
	except OSError:
		return None

	return None


def default_output_directory() -> str:
	documents_directory = Path.home().joinpath('Documents')

	if documents_directory.exists():
		return str(documents_directory)
	return tempfile.gettempdir()


def read_saved_output_path() -> Optional[str]:
	config_path = _config_path()
	if not os.path.exists(config_path):
		return None

	from facefusion import config

	config.get_static_config_parser.cache_clear()
	return config.get_str_value('paths', 'output_path')


def write_saved_output_path(output_path : str) -> None:
	config_path = _config_path()
	lines = _read_config_lines(config_path)
	stored = output_path.replace('%', '%%')
	updated_lines = _upsert_option(lines, 'paths', 'output_path', stored)

	with open(config_path, 'w', encoding = 'utf-8', newline = '') as config_file:
		config_file.writelines(updated_lines)

	from facefusion import config

	config.get_static_config_parser.cache_clear()


def _config_path() -> str:
	return state_manager.get_item('config_path') or 'facefusion.ini'


def _has_text(value : Optional[str]) -> bool:
	return bool(value is not None and str(value).strip())


def _same_path(left : Optional[str], right : Optional[str]) -> bool:
	if not _has_text(left) or not _has_text(right):
		return False
	return os.path.normcase(os.path.normpath(str(left).strip())) == os.path.normcase(os.path.normpath(str(right).strip()))


def _read_config_lines(config_path : str) -> List[str]:
	if not os.path.exists(config_path):
		return []

	with open(config_path, 'r', encoding = 'utf-8') as config_file:
		return config_file.readlines()


def _upsert_option(lines : List[str], section : str, option : str, value : str) -> List[str]:
	updated_lines = list(lines)
	section_header = '[' + section + ']'
	section_start = None
	section_end = len(updated_lines)
	key_index = None

	for index, line in enumerate(updated_lines):
		stripped = line.strip()
		if stripped.startswith('[') and stripped.endswith(']'):
			if section_start is not None:
				section_end = index
				break
			if stripped.lower() == section_header.lower():
				section_start = index
		elif section_start is not None and '=' in stripped and stripped.split('=', 1)[0].strip().lower() == option.lower():
			key_index = index

	newline = _detect_newline(updated_lines)
	new_line = option + ' = ' + value + newline

	if key_index is not None:
		updated_lines[key_index] = new_line
		return _ensure_trailing_newline(updated_lines)
	if section_start is not None:
		insert_at = section_end
		while insert_at > section_start + 1 and not updated_lines[insert_at - 1].strip():
			insert_at -= 1
		updated_lines.insert(insert_at, new_line)
		return _ensure_trailing_newline(updated_lines)
	if updated_lines and not updated_lines[-1].endswith('\n'):
		updated_lines[-1] = updated_lines[-1] + newline
	if updated_lines and updated_lines[-1].strip():
		updated_lines.append(newline)
	updated_lines.extend([ section_header + newline, new_line ])
	return updated_lines


def _detect_newline(lines : List[str]) -> str:
	for line in lines:
		if line.endswith('\r\n'):
			return '\r\n'
	return '\n'


def _ensure_trailing_newline(lines : List[str]) -> List[str]:
	newline = _detect_newline(lines)
	if lines and not lines[-1].endswith('\n'):
		lines[-1] = lines[-1] + newline
	return lines
