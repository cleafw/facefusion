import os
from configparser import ConfigParser
from typing import List, Optional

import gradio

from facefusion import state_manager, translator

UI_VIEWS = [ 'workspace', 'process', 'models', 'advanced', 'about' ]
NAV_BUTTONS : List[gradio.Button] = []
VIEW_COLUMNS : List[gradio.Column] = []


def read_ui_view() -> str:
	config_path = state_manager.get_item('config_path') or 'facefusion.ini'
	config_parser = ConfigParser()

	if os.path.exists(config_path):
		config_parser.read(config_path, encoding = 'utf-8')

	if config_parser.has_option('uis', 'ui_view'):
		value = config_parser.get('uis', 'ui_view').strip()
		if value in UI_VIEWS:
			return value

	return 'workspace'


def write_ui_view(ui_view : str) -> None:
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

	if current_view not in UI_VIEWS:
		current_view = read_ui_view()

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


def listen() -> None:
	if len(NAV_BUTTONS) != len(UI_VIEWS) or len(VIEW_COLUMNS) != len(UI_VIEWS):
		return

	outputs = VIEW_COLUMNS + NAV_BUTTONS

	for button, view_id in zip(NAV_BUTTONS, UI_VIEWS):
		button.click(switch_to(view_id), outputs = outputs, queue = False, show_progress = 'hidden')


def switch_to(view_id : str):
	def switch():
		return apply_view(view_id)

	return switch


def apply_view(view_id : str):
	if view_id not in UI_VIEWS:
		view_id = 'workspace'

	write_ui_view(view_id)
	updates = []

	# Keep every view mounted. visible=False unmounts children, and Gradio then
	# fires their change handlers with an empty input list.
	for view in UI_VIEWS:
		updates.append(gradio.update(visible = True, elem_classes = view_classes(view, view == view_id)))

	for view in UI_VIEWS:
		selected = view == view_id
		updates.append(gradio.update(
			variant = 'primary' if selected else 'secondary',
			elem_classes = [ 'shell-nav-button', 'is-selected' ] if selected else [ 'shell-nav-button' ]
		))

	return tuple(updates)
