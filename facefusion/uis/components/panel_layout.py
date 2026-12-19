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

# Panels the user can pin under the preview. Order is the drag order.
# Processor checkboxes stay on 素材与处理. Step-option panels may still dock.
DOCKABLE_PANELS =\
[
	'face_selector',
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
	'job_runner',
	'job_manager',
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
DOCK_ADD : Optional[gradio.Dropdown] = None
DOCK_STATE : Optional[gradio.Textbox] = None
DOCK_APPLY_JS = """
(orderText) => {
	if (window.ffApplyDock) window.ffApplyDock(orderText, true);
	return [ typeof orderText === 'string' ? orderText : '' ];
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


def normalize_dock_ids(value : Optional[str]) -> List[str]:
	return [ panel_id for panel_id in parse_ids(value or '') if panel_id in DOCKABLE_PANELS ]


def _add_choices(order : List[str], processors : Optional[List[str]] = None) -> List[tuple]:
	choices = [ (translator.get('uis.dock_add_choice') or '-', '') ]
	active_processors = state_manager.get_item('processors') if processors is None else processors

	for panel_id in DOCKABLE_PANELS:
		if panel_id in order:
			continue
		if panel_id in PROCESSOR_OPTION_PANEL_IDS and active_processors is not None and not processor_option_visible(panel_id, active_processors):
			continue
		choices.append((panel_label(panel_id), panel_id))

	return choices


def _add_update(order : List[str], processors : Optional[List[str]] = None) -> gradio.Dropdown:
	return fixed_dropdown(choices = _add_choices(order, processors), value = '')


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
	global DOCK_ADD
	global DOCK_STATE

	order = read_dock_ids()

	with gradio.Column(elem_id = 'ff-preview-dock', elem_classes = [ 'ff-preview-dock' ]):
		gradio.Markdown(
			value = translator.get('uis.dock_empty') or '',
			elem_classes = [ 'ff-dock-empty' ]
		)
	with gradio.Accordion(label = translator.get('uis.dock_title') or 'Preview panels', open = False, elem_id = 'ff-dock-settings', elem_classes = [ 'ff-dock-settings' ]):
		gradio.Markdown(
			value = translator.get('uis.dock_info') or '',
			elem_classes = [ 'shell-hint' ]
		)
		DOCK_ADD = fixed_dropdown(
			label = translator.get('uis.dock_add'),
			choices = _add_choices(order),
			value = '',
			elem_id = 'ff-dock-add'
		)
	DOCK_STATE = gradio.Textbox(
		value = ','.join(order),
		interactive = True,
		elem_id = 'ff-dock-state',
		elem_classes = [ 'ff-dock-state' ],
		show_label = False
	)


def add_dock_panel(panel_id : Optional[str]) -> tuple:
	if not panel_id:
		return gradio.skip(), gradio.skip()

	order = read_dock_ids()

	if panel_id in DOCKABLE_PANELS and panel_id not in order:
		order.append(panel_id)
		write_dock_ids(order)

	return _add_update(order), ','.join(order)


def persist_client_dock(order_text : Optional[str]) -> tuple:
	order = normalize_dock_ids(order_text)
	write_dock_ids(order)
	return _add_update(order), ','.join(order)


def sync_dock_order(order_text : Optional[str]) -> tuple:
	return persist_client_dock(order_text)


def move_dock(panel_id : str, direction : int) -> tuple:
	order = move_dock_id(read_dock_ids(), panel_id or '', direction)
	write_dock_ids(order)
	return _add_update(order), ','.join(order)


def _sync_processor_options_and_dock_add(processors : Optional[List[str]]) -> tuple:
	selected = coerce_ui_processors(processors)
	updates = sync_processor_option_panels(selected)

	if DOCK_ADD is not None:
		return updates + (_add_update(read_dock_ids(), selected),)

	return updates


def _listen_processor_options() -> None:
	outputs = [ PANEL_ACCORDIONS[panel_id] for panel_id in _processor_option_ids() ]
	processors_checkbox_group = get_ui_component('processors_checkbox_group')

	if not outputs or not processors_checkbox_group:
		return

	if DOCK_ADD is not None:
		outputs = outputs + [ DOCK_ADD ]

	processors_checkbox_group.change(_sync_processor_options_and_dock_add, inputs = processors_checkbox_group, outputs = outputs, queue = False, show_progress = 'hidden')

	for ui_component in get_ui_components([ 'target_image', 'target_video' ]):
		for method in [ 'change', 'clear' ]:
			getattr(ui_component, method)(_sync_processor_options_and_dock_add, inputs = processors_checkbox_group, outputs = outputs, queue = False, show_progress = 'hidden')


def _sync_workflow_accordions(ui_workflow : Optional[str]) -> tuple:
	return tuple(
		gradio.update(open = True) if panel_id == ui_workflow else gradio.update()
		for panel_id in [ 'instant_runner', 'job_runner', 'job_manager' ]
	)


def _listen_workflow_accordions() -> None:
	ui_workflow_dropdown = get_ui_component('ui_workflow_dropdown')
	workflow_panels = [ PANEL_ACCORDIONS.get(panel_id) for panel_id in [ 'instant_runner', 'job_runner', 'job_manager' ] ]

	if ui_workflow_dropdown and all(workflow_panels):
		ui_workflow_dropdown.change(_sync_workflow_accordions, inputs = ui_workflow_dropdown, outputs = workflow_panels, queue = False, show_progress = 'hidden')


def listen() -> None:
	for panel_id, accordion in list(PANEL_ACCORDIONS.items()):
		accordion.expand(persist_open(panel_id), queue = False, show_progress = 'hidden')
		accordion.collapse(persist_closed(panel_id), queue = False, show_progress = 'hidden')

	_listen_processor_options()
	_listen_workflow_accordions()

	if DOCK_ADD and DOCK_STATE:
		DOCK_ADD.change(add_dock_panel, inputs = DOCK_ADD, outputs = [ DOCK_ADD, DOCK_STATE ], queue = False, show_progress = 'hidden')
		DOCK_STATE.change(persist_client_dock, inputs = DOCK_STATE, outputs = [ DOCK_ADD, DOCK_STATE ], js = DOCK_APPLY_JS, queue = False, show_progress = 'hidden')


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
	labels = json.dumps(
	{
		'pin': translator.get('uis.dock_pin') or 'Pin under preview',
		'unpin': translator.get('uis.dock_unpin') or 'Put back',
		'grip': translator.get('uis.dock_grip') or 'Drag to reorder'
	}, ensure_ascii = False)
	return """
() => {
	window.ffDockIds = __INITIAL__;
	window.ffDockUserSet = false;
	const labels = __LABELS__;
	const normalize = (ids) => (ids || []).map((id) => String(id).trim()).filter(Boolean);
	const readBox = () => {
		const root = document.getElementById('ff-dock-state');
		if (!root) return '';
		const field = root.querySelector('textarea, input');
		return field && typeof field.value === 'string' ? field.value : '';
	};
	const writeBox = (ids) => {
		const root = document.getElementById('ff-dock-state');
		const field = root && root.querySelector('textarea, input');
		const text = (ids || []).join(',');
		if (!field || field.value === text) return;
		field.value = text;
		field.dispatchEvent(new Event('input', { bubbles: true }));
		field.dispatchEvent(new Event('change', { bubbles: true }));
	};
	const panelId = (panel) => (panel && panel.id || '').replace(/^ff-panel-/, '');
	const persist = (ids) => {
		window.ffDockUserSet = true;
		window.ffDockIds = normalize(ids);
		window.ffApplyDock(window.ffDockIds, true);
		writeBox(window.ffDockIds);
	};
	const decorate = () => {
		const workspace = document.getElementById('shell-view-workspace');
		const workspaceActive = !!(workspace && !workspace.classList.contains('is-inactive'));
		const wanted = new Set(workspaceActive ? (window.ffDockIds || []) : []);
		document.querySelectorAll('.ff-dockable').forEach((panel) => {
			const id = panelId(panel);
			if (!id) return;
			let grip = panel.querySelector(':scope > .ff-dock-grip');
			let action = panel.querySelector(':scope > .ff-dock-action');
			if (!grip) {
				grip = document.createElement('button');
				grip.type = 'button';
				grip.className = 'ff-dock-grip';
				grip.draggable = true;
				grip.title = labels.grip;
				grip.setAttribute('aria-label', labels.grip);
				grip.textContent = '::';
				panel.insertBefore(grip, panel.firstChild);
			}
			if (!action) {
				action = document.createElement('button');
				action.type = 'button';
				action.className = 'ff-dock-action';
				panel.insertBefore(action, grip.nextSibling);
			}
			const pinned = (window.ffDockIds || []).indexOf(id) >= 0;
			const docked = wanted.has(id);
			panel.classList.toggle('is-dock-ready', docked);
			grip.hidden = !docked;
			action.hidden = false;
			action.textContent = pinned ? labels.unpin : labels.pin;
			action.dataset.mode = pinned ? 'unpin' : 'pin';
		});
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
				const id = panelId(panel);
				const slot = document.getElementById('ff-slot-' + id);
				if (!id || !slot || wanted.has(id)) return;
				if (panel.parentElement !== slot) slot.appendChild(panel);
				slot.classList.remove('is-docked');
			});
			if (workspaceActive) {
				const targetPanels = [];
				clean.forEach((id) => {
					const panel = document.getElementById('ff-panel-' + id) || document.querySelector('.ff-id-' + id);
					const slot = document.getElementById('ff-slot-' + id);
					if (!panel || !panel.classList.contains('ff-dockable')) return;
					targetPanels.push({ panel, slot });
				});
				const currentDockPanels = Array.from(dock.children).filter((child) => child.classList && child.classList.contains('ff-dockable'));
				const alreadyInOrder = currentDockPanels.length === targetPanels.length && targetPanels.every((item, index) => currentDockPanels[index] === item.panel);
				if (!alreadyInOrder) {
					targetPanels.forEach(({ panel }) => {
						dock.appendChild(panel);
					});
				}
				targetPanels.forEach(({ slot }) => {
					if (slot) slot.classList.add('is-docked');
				});
			}
			decorate();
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
	document.addEventListener('click', (event) => {
		const button = event.target && event.target.closest && event.target.closest('.ff-dock-action');
		if (!button) return;
		event.preventDefault();
		event.stopPropagation();
		const panel = button.closest('.ff-dockable');
		const id = panelId(panel);
		if (!id) return;
		const order = (window.ffDockIds || []).slice();
		if (button.dataset.mode === 'unpin') persist(order.filter((item) => item !== id));
		else if (order.indexOf(id) < 0) persist(order.concat([ id ]));
	}, true);
	document.addEventListener('dragstart', (event) => {
		const grip = event.target && event.target.closest && event.target.closest('.ff-dock-grip');
		if (!grip) return;
		const panel = grip.closest('.ff-dockable');
		const id = panelId(panel);
		if (!id) return;
		window.ffDockDragging = id;
		if (event.dataTransfer) {
			event.dataTransfer.effectAllowed = 'move';
			event.dataTransfer.setData('text/plain', id);
		}
		panel.classList.add('is-dragging');
	});
	document.addEventListener('dragover', (event) => {
		if (!window.ffDockDragging) return;
		const panel = event.target && event.target.closest && event.target.closest('#ff-preview-dock .ff-dockable');
		if (!panel) return;
		event.preventDefault();
		panel.classList.add('is-drop-target');
	});
	document.addEventListener('dragleave', (event) => {
		const panel = event.target && event.target.closest && event.target.closest('#ff-preview-dock .ff-dockable');
		if (panel) panel.classList.remove('is-drop-target');
	});
	document.addEventListener('drop', (event) => {
		const dragId = window.ffDockDragging;
		const panel = event.target && event.target.closest && event.target.closest('#ff-preview-dock .ff-dockable');
		document.querySelectorAll('.ff-dockable.is-dragging, .ff-dockable.is-drop-target').forEach((node) => {
			node.classList.remove('is-dragging');
			node.classList.remove('is-drop-target');
		});
		window.ffDockDragging = '';
		if (!dragId || !panel) return;
		event.preventDefault();
		const targetId = panelId(panel);
		if (!targetId || targetId === dragId) return;
		const order = (window.ffDockIds || []).slice();
		const from = order.indexOf(dragId);
		const to = order.indexOf(targetId);
		if (from < 0 || to < 0) return;
		order.splice(from, 1);
		order.splice(to, 0, dragId);
		persist(order);
	});
	document.addEventListener('dragend', () => {
		window.ffDockDragging = '';
		document.querySelectorAll('.ff-dockable.is-dragging, .ff-dockable.is-drop-target').forEach((node) => {
			node.classList.remove('is-dragging');
			node.classList.remove('is-drop-target');
		});
	});
	[80, 300, 900, 1800].forEach((delay) => setTimeout(kick, delay));
	const root = document.querySelector('.shell') || document.body;
	let timer = null;
	if (root) {
		const isStatusOnly = (mutations) => mutations.every((mutation) => {
			const node = mutation.target;
			const el = node && node.nodeType === 1 ? node : (node && node.parentElement);
			return !!(el && el.closest && el.closest('.shell-status, .download-status'));
		});
		const observer = new MutationObserver((mutations) => {
			if (window.ffDockApplying || window.ffDockDragging) return;
			if (isStatusOnly(mutations)) return;
			clearTimeout(timer);
			timer = setTimeout(() => window.ffApplyDock(window.ffDockIds || []), 80);
		});
		observer.observe(root, { childList: true, subtree: true, attributes: true, attributeFilter: ['class'] });
	}
}
""".replace('__INITIAL__', initial).replace('__LABELS__', labels)
