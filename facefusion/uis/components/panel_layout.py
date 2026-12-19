import os
import re
from configparser import ConfigParser
from contextlib import contextmanager
from threading import Lock
from typing import Iterator, List, Optional

import gradio

from facefusion import state_manager, translator
from facefusion.filesystem import is_video
from facefusion.uis.core import get_ui_component, get_ui_components
from facefusion.uis.processor_selection import coerce_ui_processors

DEFAULT_OPEN =\
{
	'source',
	'target',
	'output',
	'processors',
	'face_selector',
	'download_tools',
	'about_page'
}
PANEL_ID_PATTERN = re.compile(r'^[a-z][a-z0-9_]*$')
PANEL_ACCORDIONS = {}
# Step-option accordions. voice_extractor is not its own processor; it follows lip sync on a video.
PROCESSOR_OPTION_PANEL_IDS =\
{
	'age_modifier',
	'background_remover',
	'deep_swapper',
	'expression_restorer',
	'face_debugger',
	'face_editor',
	'face_enhancer',
	'face_swapper',
	'frame_colorizer',
	'frame_enhancer',
	'lip_syncer',
	'voice_extractor'
}
PROCESSOR_OPTION_PANELS = set()
PANEL_SHOWN = {}
INI_LOCK = Lock()


def panel_label(panel_id : str) -> str:
	return translator.get('uis.panel_labels.' + panel_id) or panel_id


def parse_ids(value : str) -> List[str]:
	parsed = []

	for piece in (value or '').split(','):
		panel_id = piece.strip()
		if PANEL_ID_PATTERN.match(panel_id) and panel_id not in parsed:
			parsed.append(panel_id)

	return parsed


def _config_path() -> str:
	return state_manager.get_item('config_path') or 'facefusion.ini'


def _load_config() -> ConfigParser:
	config_parser = ConfigParser()
	config_path = _config_path()

	if os.path.exists(config_path):
		config_parser.read(config_path, encoding = 'utf-8')

	return config_parser


def _write_uis(key : str, value : str) -> None:
	with INI_LOCK:
		config_path = _config_path()
		config_parser = ConfigParser()

		if os.path.exists(config_path):
			config_parser.read(config_path, encoding = 'utf-8')

		if not config_parser.has_section('uis'):
			config_parser.add_section('uis')

		config_parser.set('uis', key, value)

		with open(config_path, 'w', encoding = 'utf-8') as config_file:
			config_parser.write(config_file)


def _read_uis(key : str) -> Optional[str]:
	config_parser = _load_config()

	if not config_parser.has_option('uis', key):
		return None

	return config_parser.get('uis', key).strip()


def read_open_ids() -> Optional[set]:
	raw = _read_uis('ui_panels_open')

	if raw is None:
		return None

	if raw in [ '', '-' ]:
		return set()

	return set(parse_ids(raw))


def write_open_ids(panel_ids : set) -> None:
	ordered = [ panel_id for panel_id in sorted(panel_ids) if PANEL_ID_PATTERN.match(panel_id) ]
	_write_uis('ui_panels_open', ','.join(ordered) if ordered else '-')


def panel_is_open(panel_id : str, default_open : Optional[bool] = None) -> bool:
	stored = read_open_ids()

	if stored is None:
		if default_open is not None:
			return default_open

		return panel_id in DEFAULT_OPEN

	return panel_id in stored


def mark_open(panel_id : str) -> None:
	stored = read_open_ids()
	panel_ids = set(DEFAULT_OPEN) if stored is None else set(stored)
	panel_ids.add(panel_id)
	write_open_ids(panel_ids)


def mark_closed(panel_id : str) -> None:
	stored = read_open_ids()
	panel_ids = set(DEFAULT_OPEN) if stored is None else set(stored)
	panel_ids.discard(panel_id)
	write_open_ids(panel_ids)


def processor_option_visible(panel_id : str, processors : Optional[List[str]] = None) -> bool:
	if processors is None:
		processors = state_manager.get_item('processors') or []

	processors = processors or []

	# 人声分离 is the lip-sync companion, not a checkbox on the left.
	if panel_id == 'voice_extractor':
		return 'lip_syncer' in processors and is_video(state_manager.get_item('target_path'))

	return panel_id in processors


def _processor_option_ids() -> List[str]:
	return [ panel_id for panel_id in PANEL_ACCORDIONS if panel_id in PROCESSOR_OPTION_PANELS ]


def _processor_option_update(panel_id : str, processors : List[str]) -> dict:
	shown = processor_option_visible(panel_id, processors)
	was_shown = PANEL_SHOWN.get(panel_id, False)
	PANEL_SHOWN[panel_id] = shown

	# visible='hidden' keeps the controls mounted. visible=False would drop them and fire empty change events.
	if not shown:
		return gradio.update(visible = 'hidden', open = False)

	if not was_shown:
		return gradio.update(visible = True, open = True)

	return gradio.update(visible = True)


def sync_processor_option_panels(processors : Optional[List[str]]) -> tuple:
	selected = coerce_ui_processors(processors)
	return tuple(_processor_option_update(panel_id, selected) for panel_id in _processor_option_ids())


@contextmanager
def section(panel_id : str, default_open : Optional[bool] = None, follows_processors : bool = False) -> Iterator[gradio.Accordion]:
	classes = [ 'ff-panel', 'ff-id-' + panel_id ]
	open_state = panel_is_open(panel_id, default_open)
	visible = True

	if follows_processors:
		PROCESSOR_OPTION_PANELS.add(panel_id)
		shown = processor_option_visible(panel_id)
		PANEL_SHOWN[panel_id] = shown
		# Selected step options start open. The others stay closed and do not take a row.
		open_state = shown
		visible = True if shown else 'hidden'

	with gradio.Column(elem_id = 'ff-slot-' + panel_id, elem_classes = [ 'ff-slot' ]):
		with gradio.Accordion(label = panel_label(panel_id), open = open_state, visible = visible, elem_id = 'ff-panel-' + panel_id, elem_classes = classes) as accordion:
			PANEL_ACCORDIONS[panel_id] = accordion
			yield accordion


def _listen_processor_options() -> None:
	outputs = [ PANEL_ACCORDIONS[panel_id] for panel_id in _processor_option_ids() ]
	processors_checkbox_group = get_ui_component('processors_checkbox_group')

	if not outputs or not processors_checkbox_group:
		return

	processors_checkbox_group.change(sync_processor_option_panels, inputs = processors_checkbox_group, outputs = outputs, queue = False, show_progress = 'hidden')

	for ui_component in get_ui_components([ 'target_image', 'target_video' ]):
		for method in [ 'change', 'clear' ]:
			getattr(ui_component, method)(sync_processor_option_panels, inputs = processors_checkbox_group, outputs = outputs, queue = False, show_progress = 'hidden')


def listen() -> None:
	for panel_id, accordion in list(PANEL_ACCORDIONS.items()):
		accordion.expand(persist_open(panel_id), queue = False, show_progress = 'hidden')
		accordion.collapse(persist_closed(panel_id), queue = False, show_progress = 'hidden')

	_listen_processor_options()


def persist_open(panel_id : str):
	def persist() -> None:
		mark_open(panel_id)

	return persist


def persist_closed(panel_id : str):
	def persist() -> None:
		mark_closed(panel_id)

	return persist


def boot_script() -> str:
	return ''
