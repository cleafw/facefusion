import json
from typing import List, Optional

import gradio

from facefusion import translator

WORKSPACE_TABS = [ 'media', 'process', 'face' ]
LAUNCH_TAB = 'media'
CURRENT_TAB = LAUNCH_TAB
TAB_BUTTONS : List[gradio.Button] = []
TAB_PANELS : List[gradio.Column] = []


def get_active_tab() -> str:
	return CURRENT_TAB if CURRENT_TAB in WORKSPACE_TABS else LAUNCH_TAB


def set_active_tab(tab_id : str) -> str:
	global CURRENT_TAB

	CURRENT_TAB = tab_id if tab_id in WORKSPACE_TABS else LAUNCH_TAB
	return CURRENT_TAB


def reset_tab() -> str:
	return set_active_tab(LAUNCH_TAB)


def render(current_tab : Optional[str] = None) -> None:
	global TAB_BUTTONS

	active_tab = set_active_tab(current_tab or LAUNCH_TAB)
	TAB_BUTTONS = []

	with gradio.Row(elem_id = 'ff-workspace-tabs', elem_classes = [ 'ff-workspace-tabs' ]):
		for tab_id in WORKSPACE_TABS:
			selected = tab_id == active_tab
			classes = [ 'ff-ws-tab-btn', 'is-selected' ] if selected else [ 'ff-ws-tab-btn' ]
			TAB_BUTTONS.append(gradio.Button(
				value = translator.get('uis.workspace_tab_labels.' + tab_id) or tab_id,
				variant = 'primary' if selected else 'secondary',
				size = 'sm',
				scale = 1,
				min_width = 0,
				elem_id = 'ws-tab-btn-' + tab_id,
				elem_classes = classes
			))


def tab_panel_classes(tab_id : str, active : bool) -> List[str]:
	classes = [ 'ff-ws-tab-panel', 'ff-ws-tab-' + tab_id ]

	if not active:
		classes.append('is-inactive')

	return classes


def register_panels(columns : List[gradio.Column]) -> None:
	global TAB_PANELS

	TAB_PANELS = columns


def tab_script(tab_id : str) -> str:
	return """
() => {
	const tabId = __TAB__;
	const tabs = [ 'media', 'process', 'face' ];
	tabs.forEach((id) => {
		const panel = document.getElementById('ws-tab-panel-' + id);
		if (panel) panel.classList.toggle('is-inactive', id !== tabId);
		const control = document.getElementById('ws-tab-btn-' + id);
		if (!control) return;
		control.classList.toggle('is-selected', id === tabId);
		const button = control.matches('button') ? control : control.querySelector('button');
		if (!button) return;
		button.classList.toggle('primary', id === tabId);
		button.classList.toggle('secondary', id !== tabId);
		button.classList.toggle('is-selected', id === tabId);
	});
	const body = document.getElementById('ff-inspector-body') || document.getElementById('shell-pane-inspector');
	if (body) body.scrollTop = 0;
}
""".replace('__TAB__', json.dumps(tab_id))


def listen() -> None:
	if len(TAB_BUTTONS) != len(WORKSPACE_TABS) or len(TAB_PANELS) != len(WORKSPACE_TABS):
		return

	for button, tab_id in zip(TAB_BUTTONS, WORKSPACE_TABS):
		button.click(switch_to(tab_id), js = tab_script(tab_id), outputs = TAB_BUTTONS, queue = False, show_progress = 'hidden')


def switch_to(tab_id : str):
	def switch():
		return apply_tab(tab_id)

	return switch


def apply_tab(tab_id : str):
	active_tab = set_active_tab(tab_id)
	updates = []

	# Keep all tab panels mounted in DOM and toggle via CSS so Gradio 5.50
	# never unmounts inputs or fires empty change events on tab switches.
	for tab in WORKSPACE_TABS:
		selected = tab == active_tab
		updates.append(gradio.update(
			variant = 'primary' if selected else 'secondary',
			elem_classes = [ 'ff-ws-tab-btn', 'is-selected' ] if selected else [ 'ff-ws-tab-btn' ]
		))

	return tuple(updates)
