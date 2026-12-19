import json
import os
from configparser import ConfigParser
from typing import List, Optional

import gradio

from facefusion import state_manager, translator

UI_VIEWS = [ 'workspace', 'models', 'advanced', 'about' ]
LEGACY_VIEW_MAP =\
{
	'process': 'workspace',
	'media': 'workspace'
}
LAUNCH_VIEW = 'workspace'
NAV_BUTTONS : List[gradio.Button] = []
VIEW_COLUMNS : List[gradio.Column] = []


def read_ui_view() -> str:
	config_path = state_manager.get_item('config_path') or 'facefusion.ini'
	config_parser = ConfigParser()

	if os.path.exists(config_path):
		config_parser.read(config_path, encoding = 'utf-8')

	if config_parser.has_option('uis', 'ui_view'):
		value = config_parser.get('uis', 'ui_view').strip()
		value = LEGACY_VIEW_MAP.get(value, value)
		if value in UI_VIEWS:
			return value

	return LAUNCH_VIEW


def prepare_launch_view() -> str:
	# A new process always opens on the workspace. Session tab switches may
	# still write ui_view, but that value is not the next launch default.
	write_ui_view(LAUNCH_VIEW)
	return LAUNCH_VIEW


def write_ui_view(ui_view : str) -> None:
	ui_view = LEGACY_VIEW_MAP.get(ui_view, ui_view)
	if ui_view not in UI_VIEWS:
		return

	config_path = state_manager.get_item('config_path') or 'facefusion.ini'
	config_parser = ConfigParser()

	if os.path.exists(config_path):
		config_parser.read(config_path, encoding = 'utf-8')

	if not config_parser.has_section('uis'):
		config_parser.add_section('uis')

	config_parser.set('uis', 'ui_view', ui_view)

	with open(config_path, 'w', encoding = 'utf-8') as config_file:
		config_parser.write(config_file)


def render(current_view : Optional[str] = None) -> None:
	global NAV_BUTTONS

	current_view = LEGACY_VIEW_MAP.get(current_view or '', current_view or '')
	if current_view not in UI_VIEWS:
		current_view = LAUNCH_VIEW

	NAV_BUTTONS = []

	with gradio.Row(elem_classes = [ 'shell-nav' ]):
		for view_id in UI_VIEWS:
			selected = view_id == current_view
			classes = [ 'shell-nav-button', 'is-selected' ] if selected else [ 'shell-nav-button' ]
			NAV_BUTTONS.append(gradio.Button(
				value = translator.get('uis.shell_nav_labels.' + view_id) or view_id,
				variant = 'primary' if selected else 'secondary',
				size = 'sm',
				elem_id = 'shell-nav-' + view_id,
				elem_classes = classes
			))


def view_classes(view_id : str, active : bool) -> List[str]:
	classes = [ 'shell-view', 'shell-view-' + view_id ]

	if not active:
		classes.append('is-inactive')

	return classes


def register_views(columns : List[gradio.Column]) -> None:
	global VIEW_COLUMNS

	VIEW_COLUMNS = columns


def nav_script(view_id : str) -> str:
	return """
() => {
	const viewId = __VIEW__;
	const views = [ 'workspace', 'models', 'advanced', 'about' ];
	views.forEach((id) => {
		const column = document.getElementById('shell-view-' + id);
		if (column) column.classList.toggle('is-inactive', id !== viewId);
		const control = document.getElementById('shell-nav-' + id);
		if (!control) return;
		control.classList.toggle('is-selected', id === viewId);
		const button = control.matches('button') ? control : control.querySelector('button');
		if (!button) return;
		button.classList.toggle('primary', id === viewId);
		button.classList.toggle('secondary', id !== viewId);
		button.classList.toggle('is-selected', id === viewId);
	});
}
""".replace('__VIEW__', json.dumps(view_id))


def listen() -> None:
	if len(NAV_BUTTONS) != len(UI_VIEWS) or len(VIEW_COLUMNS) != len(UI_VIEWS):
		return

	for button, view_id in zip(NAV_BUTTONS, UI_VIEWS):
		button.click(switch_to(view_id), js = nav_script(view_id), outputs = NAV_BUTTONS, queue = False, show_progress = 'hidden')


def switch_to(view_id : str):
	def switch():
		return apply_view(view_id)

	return switch


def apply_view(view_id : str):
	view_id = LEGACY_VIEW_MAP.get(view_id, view_id)
	if view_id not in UI_VIEWS:
		view_id = 'workspace'

	write_ui_view(view_id)
	updates = []

	# Do not gr.update the view columns. They stay mounted and CSS hides the
	# inactive ones. Updating a display:none column makes Gradio resubmit the
	# processor checkboxes as an empty list and the step options disappear.
	for view in UI_VIEWS:
		selected = view == view_id
		updates.append(gradio.update(
			variant = 'primary' if selected else 'secondary',
			elem_classes = [ 'shell-nav-button', 'is-selected' ] if selected else [ 'shell-nav-button' ]
		))

	return tuple(updates)
