import json
import os
import re
from configparser import ConfigParser
from contextlib import contextmanager
from html import escape
from threading import Lock
from typing import Iterator, List, Optional

import gradio

from facefusion import state_manager, translator
from facefusion.filesystem import is_video
from facefusion.uis.core import get_ui_component, get_ui_components
from facefusion.uis.processor_selection import coerce_ui_processors
from facefusion.uis.ui_helper import fixed_dropdown

# Panels the user can pin under the preview. Order is the checkbox order.
DOCKABLE_PANELS =\
[
	'face_selector',
	'preview_options',
	'processors',
	'face_swapper',
	'age_modifier',
	'face_enhancer',
	'face_editor',
	'expression_restorer',
	'background_remover',
	'deep_swapper',
	'frame_enhancer',
	'frame_colorizer',
	'lip_syncer',
	'face_debugger',
	'voice_extractor',
	'face_detector',
	'face_landmarker',
	'face_masker',
	'face_tracker',
	'trim_frame',
	'output_options',
	'execution',
	'execution_thread_count',
	'memory',
	'temp_frame',
	'workflow'
]
DEFAULT_OPEN =\
{
	'source',
	'target',
	'output',
	'ui_workflow',
	'instant_runner',
	'processors',
	'face_selector',
	'download_tools',
	'about_page'
}
DEFAULT_DOCK =\
[
	'face_selector'
]
PANEL_ID_PATTERN = re.compile(r'^[a-z][a-z0-9_]*$')
PANEL_ACCORDIONS = {}
# Step-option accordions. voice_extractor is not its own processor; it follows lip sync on a video.
PROCESSOR_OPTION_PANELS = set()
PANEL_SHOWN = {}
INI_LOCK = Lock()
DOCK_CHECKBOX : Optional[gradio.CheckboxGroup] = None
DOCK_ORDER : Optional[gradio.Dropdown] = None
DOCK_UP : Optional[gradio.Button] = None
DOCK_DOWN : Optional[gradio.Button] = None
DOCK_STATE : Optional[gradio.Textbox] = None
DOCK_APPLY_JS = """
(orderText) => {
	if (window.ffApplyDock) window.ffApplyDock(orderText, true);
	return orderText;
}
"""


def panel_label(panel_id : str) -> str:
	return translator.get('uis.panel_labels.' + panel_id) or panel_id


def parse_ids(value : str) -> List[str]:
	parsed = []

	for piece in (value or '').split(','):
		panel_id = piece.strip()
		if PANEL_ID_PATTERN.match(panel_id) and panel_id not in parsed:
			parsed.append(panel_id)

	return parsed


def merge_dock_selection(previous : List[str], selected : Optional[List[str]]) -> List[str]:
	chosen = [ panel_id for panel_id in (selected or []) if panel_id in DOCKABLE_PANELS ]
	order = [ panel_id for panel_id in previous if panel_id in chosen ]

	for panel_id in chosen:
		if panel_id not in order:
			order.append(panel_id)

	return order


def move_dock_id(order : List[str], panel_id : str, direction : int) -> List[str]:
	if panel_id not in order:
		return list(order)

	index = order.index(panel_id)
	target = index + direction

	if target < 0 or target >= len(order):
		return list(order)

	updated = list(order)
	updated[index], updated[target] = updated[target], updated[index]
	return updated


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


def read_dock_ids() -> List[str]:
	raw = _read_uis('ui_dock')

	if raw is None:
		return list(DEFAULT_DOCK)

	if raw in [ '', '-' ]:
		return []

	return [ panel_id for panel_id in parse_ids(raw) if panel_id in DOCKABLE_PANELS ]


def write_open_ids(panel_ids : set) -> None:
	ordered = [ panel_id for panel_id in sorted(panel_ids) if PANEL_ID_PATTERN.match(panel_id) ]
	_write_uis('ui_panels_open', ','.join(ordered) if ordered else '-')


def write_dock_ids(panel_ids : List[str]) -> None:
	ordered = [ panel_id for panel_id in panel_ids if panel_id in DOCKABLE_PANELS ]
	_write_uis('ui_dock', ','.join(ordered) if ordered else '-')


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


def _order_choices(order : List[str]) -> List[tuple]:
	if not order:
		return [ (translator.get('uis.dock_empty_choice') or '-', '') ]

	return [ (panel_label(panel_id), panel_id) for panel_id in order ]


def _order_update(order : List[str], value : Optional[str] = None) -> gradio.Dropdown:
	if not order:
		return fixed_dropdown(choices = _order_choices(order), value = '')

	if value not in order:
		value = order[0]

	return fixed_dropdown(choices = _order_choices(order), value = value)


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
def section(panel_id : str, dockable : bool = False, default_open : Optional[bool] = None, follows_processors : bool = False) -> Iterator[gradio.Accordion]:
	classes = [ 'ff-panel', 'ff-id-' + panel_id ]

	if dockable:
		classes.append('ff-dockable')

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
		if dockable:
			note = translator.get('uis.dock_placeholder') or 'Pinned under the preview'
			gradio.HTML(
				value = '<div class="ff-dock-note">' + escape(note) + '</div>',
				elem_classes = [ 'ff-dock-placeholder' ]
			)
		with gradio.Accordion(label = panel_label(panel_id), open = open_state, visible = visible, elem_id = 'ff-panel-' + panel_id, elem_classes = classes) as accordion:
			PANEL_ACCORDIONS[panel_id] = accordion
			yield accordion


def render_dock() -> None:
	global DOCK_CHECKBOX
	global DOCK_ORDER
	global DOCK_UP
	global DOCK_DOWN
	global DOCK_STATE

	order = read_dock_ids()

	with gradio.Column(elem_id = 'ff-preview-dock', elem_classes = [ 'ff-preview-dock' ]):
		gradio.Markdown(
			value = translator.get('uis.dock_empty') or '',
			elem_classes = [ 'ff-dock-empty' ]
		)
	with gradio.Accordion(label = translator.get('uis.dock_title') or 'Preview dock', open = False, elem_id = 'ff-dock-settings', elem_classes = [ 'ff-dock-settings' ]):
		gradio.Markdown(
			value = translator.get('uis.dock_info') or '',
			elem_classes = [ 'shell-hint' ]
		)
		DOCK_CHECKBOX = gradio.CheckboxGroup(
			label = translator.get('uis.dock_checkbox'),
			choices = [ (panel_label(panel_id), panel_id) for panel_id in DOCKABLE_PANELS ],
			value = order,
			elem_id = 'ff-dock-choices'
		)
		with gradio.Row():
			DOCK_ORDER = fixed_dropdown(
				label = translator.get('uis.dock_order'),
				choices = _order_choices(order),
				value = order[0] if order else '',
				elem_id = 'ff-dock-order',
				scale = 3
			)
			DOCK_UP = gradio.Button(
				value = translator.get('uis.dock_up') or 'Up',
				size = 'sm',
				scale = 1
			)
			DOCK_DOWN = gradio.Button(
				value = translator.get('uis.dock_down') or 'Down',
				size = 'sm',
				scale = 1
			)
	DOCK_STATE = gradio.Textbox(
		value = ','.join(order),
		interactive = False,
		elem_id = 'ff-dock-state',
		elem_classes = [ 'ff-dock-state' ],
		show_label = False
	)


def update_dock_selection(selected : Optional[List[str]]) -> tuple:
	order = merge_dock_selection(read_dock_ids(), selected)
	write_dock_ids(order)
	return _order_update(order), ','.join(order)


def move_dock_up(panel_id : str) -> tuple:
	return move_dock(panel_id, -1)


def move_dock_down(panel_id : str) -> tuple:
	return move_dock(panel_id, 1)


def sync_dock_order(order_text : Optional[str]) -> None:
	return None


def move_dock(panel_id : str, direction : int) -> tuple:
	order = move_dock_id(read_dock_ids(), panel_id or '', direction)
	write_dock_ids(order)
	value = None

	if panel_id in order:
		value = panel_id

	return _order_update(order, value), ','.join(order)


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

	if DOCK_CHECKBOX and DOCK_ORDER and DOCK_STATE and DOCK_UP and DOCK_DOWN:
		DOCK_CHECKBOX.change(update_dock_selection, inputs = DOCK_CHECKBOX, outputs = [ DOCK_ORDER, DOCK_STATE ], queue = False, show_progress = 'hidden')
		DOCK_UP.click(move_dock_up, inputs = DOCK_ORDER, outputs = [ DOCK_ORDER, DOCK_STATE ], queue = False, show_progress = 'hidden')
		DOCK_DOWN.click(move_dock_down, inputs = DOCK_ORDER, outputs = [ DOCK_ORDER, DOCK_STATE ], queue = False, show_progress = 'hidden')
		DOCK_STATE.change(sync_dock_order, inputs = DOCK_STATE, js = DOCK_APPLY_JS, queue = False, show_progress = 'hidden')


def persist_open(panel_id : str):
	def persist() -> None:
		mark_open(panel_id)

	return persist


def persist_closed(panel_id : str):
	def persist() -> None:
		mark_closed(panel_id)

	return persist


def boot_script() -> str:
	initial = json.dumps(read_dock_ids())
	return """
() => {
	window.ffDockIds = __INITIAL__;
	window.ffDockUserSet = false;
	const normalize = (ids) => (ids || []).map((id) => String(id).trim()).filter(Boolean);
	const readBox = () => {
		const root = document.getElementById('ff-dock-state');
		if (!root) return '';
		const field = root.querySelector('textarea, input');
		return field && typeof field.value === 'string' ? field.value : '';
	};
	window.ffApplyDock = (ids, fromUser) => {
		if (fromUser) window.ffDockUserSet = true;
		let clean = ids;
		if (typeof clean === 'string') clean = clean.split(',');
		clean = normalize(clean);
		window.ffDockIds = clean;
		const dock = document.getElementById('ff-preview-dock');
		if (!dock || window.ffDockApplying) return;
		const workspace = document.getElementById('shell-view-workspace');
		const workspaceActive = !!(workspace && !workspace.classList.contains('is-inactive'));
		const wanted = new Set(workspaceActive ? clean : []);
		window.ffDockApplying = true;
		try {
			document.querySelectorAll('.ff-dockable').forEach((panel) => {
				const id = (panel.id || '').replace(/^ff-panel-/, '');
				const slot = document.getElementById('ff-slot-' + id);
				if (!id || !slot || wanted.has(id)) return;
				if (panel.parentElement !== slot) slot.appendChild(panel);
				slot.classList.remove('is-docked');
			});
			if (workspaceActive) {
				clean.forEach((id) => {
					const panel = document.getElementById('ff-panel-' + id) || document.querySelector('.ff-id-' + id);
					const slot = document.getElementById('ff-slot-' + id);
					if (!panel || !panel.classList.contains('ff-dockable')) return;
					if (panel.parentElement !== dock) dock.appendChild(panel);
					if (slot) slot.classList.add('is-docked');
				});
			}
		} finally {
			window.ffDockApplying = false;
		}
	};
	const kick = () => {
		if (window.ffDockUserSet) window.ffApplyDock(window.ffDockIds || []);
		else {
			const text = readBox();
			window.ffApplyDock(text ? text.split(',') : (window.ffDockIds || []));
		}
	};
	[80, 300, 900, 1800].forEach((delay) => setTimeout(kick, delay));
	const root = document.querySelector('.shell') || document.body;
	let timer = null;
	if (root) {
		const observer = new MutationObserver(() => {
			if (window.ffDockApplying) return;
			clearTimeout(timer);
			timer = setTimeout(() => window.ffApplyDock(window.ffDockIds || []), 80);
		});
		observer.observe(root, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
	}
}
""".replace('__INITIAL__', initial)
