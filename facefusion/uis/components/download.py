from typing import Any, List, Optional, Tuple, Union

import gradio
from gradio.context import Context

import facefusion.choices
from facefusion import content_analyser, face_classifier, face_detector, face_landmarker, face_masker, face_recognizer, state_manager, translator, voice_extractor
from facefusion.download import cancel_active_downloads
from facefusion.download_status import bump_models_revision, get_models_revision, render_progress_markup
from facefusion.filesystem import get_file_name, resolve_file_paths
from facefusion.model_availability import get_registered_model_dropdowns
from facefusion.model_store import describe_local_models, download_scope_models, download_selected_models, get_models_directory, open_models_directory
from facefusion.processors.core import get_processors_modules
from facefusion.types import DownloadProvider, DownloadScope
from facefusion.uis.ui_helper import fixed_dropdown, labeled_choices

DOWNLOAD_PROVIDERS_CHECKBOX_GROUP : Optional[gradio.CheckboxGroup] = None
DOWNLOAD_SCOPE_DROPDOWN : Optional[gradio.Dropdown] = None
MODELS_PATH_TEXTBOX : Optional[gradio.Textbox] = None
LOCAL_MODELS_MARKDOWN : Optional[gradio.Markdown] = None
DOWNLOAD_SELECTED_BUTTON : Optional[gradio.Button] = None
DOWNLOAD_SCOPE_BUTTON : Optional[gradio.Button] = None
REFRESH_MODELS_BUTTON : Optional[gradio.Button] = None
OPEN_MODELS_BUTTON : Optional[gradio.Button] = None
STATUS_HTMLS : List[gradio.HTML] = []
CANCEL_BUTTONS : List[gradio.Button] = []
_LAST_SEEN_REVISION : int = -1


def _in_current_blocks(component : Any) -> bool:
	blocks = Context.root_block
	if blocks is None:
		return True
	return getattr(component, '_id', None) in getattr(blocks, 'blocks', {})


def render_status() -> None:
	with gradio.Row(elem_classes = [ 'ff-status-row' ]):
		STATUS_HTMLS.append(gradio.HTML(
			value = render_progress_markup(),
			elem_classes = [ 'download-status' ]
		))
		CANCEL_BUTTONS.append(gradio.Button(
			value = translator.get('uis.download_cancel_button') or 'Cancel',
			size = 'sm',
			elem_classes = [ 'ff-download-cancel' ]
		))


def render(include_status : bool = True) -> None:
	global DOWNLOAD_PROVIDERS_CHECKBOX_GROUP
	global DOWNLOAD_SCOPE_DROPDOWN
	global MODELS_PATH_TEXTBOX
	global LOCAL_MODELS_MARKDOWN
	global DOWNLOAD_SELECTED_BUTTON
	global DOWNLOAD_SCOPE_BUTTON
	global REFRESH_MODELS_BUTTON
	global OPEN_MODELS_BUTTON

	if include_status:
		render_status()

	MODELS_PATH_TEXTBOX = gradio.Textbox(
		label = translator.get('uis.models_path_textbox'),
		info = translator.get('uis.models_path_info'),
		value = get_models_directory(),
		interactive = False,
		max_lines = 1
	)
	DOWNLOAD_PROVIDERS_CHECKBOX_GROUP = gradio.CheckboxGroup(
		label = translator.get('uis.download_providers_checkbox_group'),
		info = translator.get('uis.download_providers_info'),
		choices = facefusion.choices.download_providers,
		value = state_manager.get_item('download_providers')
	)
	DOWNLOAD_SCOPE_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.download_scope_dropdown'),
		info = translator.get('uis.download_scope_info'),
		choices = labeled_choices(facefusion.choices.download_scopes, 'uis.download_scope_labels'),
		value = state_manager.get_item('download_scope') or 'lite'
	)
	with gradio.Row():
		DOWNLOAD_SELECTED_BUTTON = gradio.Button(
			value = translator.get('uis.download_selected_button'),
			size = 'sm'
		)
		DOWNLOAD_SCOPE_BUTTON = gradio.Button(
			value = translator.get('uis.download_scope_button'),
			variant = 'primary',
			size = 'sm'
		)
		REFRESH_MODELS_BUTTON = gradio.Button(
			value = translator.get('uis.refresh_models_button'),
			size = 'sm'
		)
		OPEN_MODELS_BUTTON = gradio.Button(
			value = translator.get('uis.open_models_button'),
			size = 'sm'
		)
	LOCAL_MODELS_MARKDOWN = gradio.Markdown(
		value = describe_local_models(),
		elem_classes = [ 'model-help' ]
	)


def listen() -> None:
	global _LAST_SEEN_REVISION

	_LAST_SEEN_REVISION = get_models_revision()
	active_status_htmls = [ html for html in STATUS_HTMLS if _in_current_blocks(html) ]
	active_cancel_buttons = [ button for button in CANCEL_BUTTONS if _in_current_blocks(button) ]
	active_model_entries = [ (component, refresher) for _name, component, refresher in get_registered_model_dropdowns() if _in_current_blocks(component) ]
	active_model_dropdowns = [ component for component, _refresher in active_model_entries ]

	def refresh_dropdowns() -> Union[Any, Tuple[Any, ...]]:
		updates = [ refresher() for _component, refresher in active_model_entries ]
		if len(updates) == 1:
			return updates[0]
		return tuple(updates)

	def broadcast_tick() -> Union[Any, Tuple[Any, ...]]:
		global _LAST_SEEN_REVISION

		markup = render_progress_markup()
		html_updates : List[Any] = [ markup for _html in active_status_htmls ]
		current_revision = get_models_revision()

		if active_model_entries:
			if current_revision != _LAST_SEEN_REVISION:
				_LAST_SEEN_REVISION = current_revision
				dropdown_updates = [ refresher() for _component, refresher in active_model_entries ]
			else:
				dropdown_updates = [ gradio.skip() for _component, _refresher in active_model_entries ]
			all_updates = html_updates + dropdown_updates
		else:
			all_updates = html_updates

		if len(all_updates) == 1:
			return all_updates[0]
		return tuple(all_updates)

	def cancel_download_action() -> Union[str, Tuple[str, ...]]:
		cancel_active_downloads(reason = translator.get('uis.download_cancelled'))
		markup = render_progress_markup()
		if len(active_status_htmls) == 1:
			return markup
		return tuple(markup for _html in active_status_htmls)

	def refresh_local_models() -> str:
		bump_models_revision()
		return describe_local_models()

	DOWNLOAD_PROVIDERS_CHECKBOX_GROUP.change(update_download_providers, inputs = DOWNLOAD_PROVIDERS_CHECKBOX_GROUP, outputs = DOWNLOAD_PROVIDERS_CHECKBOX_GROUP)
	DOWNLOAD_SCOPE_DROPDOWN.change(update_download_scope, inputs = DOWNLOAD_SCOPE_DROPDOWN)
	selected_event = DOWNLOAD_SELECTED_BUTTON.click(download_selected_models, outputs = LOCAL_MODELS_MARKDOWN, concurrency_id = 'model_download', show_progress = 'minimal')
	scope_event = DOWNLOAD_SCOPE_BUTTON.click(download_scope_models, inputs = DOWNLOAD_SCOPE_DROPDOWN, outputs = LOCAL_MODELS_MARKDOWN, concurrency_id = 'model_download', show_progress = 'minimal')
	refresh_event = REFRESH_MODELS_BUTTON.click(refresh_local_models, outputs = LOCAL_MODELS_MARKDOWN, show_progress = 'hidden')
	OPEN_MODELS_BUTTON.click(open_models_directory, outputs = MODELS_PATH_TEXTBOX, show_progress = 'hidden')

	if active_model_dropdowns:
		selected_event.then(refresh_dropdowns, outputs = active_model_dropdowns, queue = False, show_progress = 'hidden')
		scope_event.then(refresh_dropdowns, outputs = active_model_dropdowns, queue = False, show_progress = 'hidden')
		refresh_event.then(refresh_dropdowns, outputs = active_model_dropdowns, queue = False, show_progress = 'hidden')

	for cancel_button in active_cancel_buttons:
		cancel_button.click(cancel_download_action, outputs = active_status_htmls, queue = False, show_progress = 'hidden')

	if active_status_htmls:
		gradio.Timer(0.5).tick(broadcast_tick, outputs = active_status_htmls + active_model_dropdowns, queue = False, show_progress = 'hidden', show_api = False)


def broadcast_status() -> Union[str, Tuple[str, ...]]:
	markup = render_progress_markup()

	if len(STATUS_HTMLS) == 1:
		return markup

	return tuple(markup for _html in STATUS_HTMLS)


def update_download_scope(download_scope : DownloadScope) -> None:
	state_manager.set_item('download_scope', download_scope or 'lite')


def update_download_providers(download_providers : List[DownloadProvider]) -> gradio.CheckboxGroup:
	common_modules =\
	[
		content_analyser,
		face_classifier,
		face_detector,
		face_landmarker,
		face_recognizer,
		face_masker,
		voice_extractor
	]
	available_processors = [ get_file_name(file_path) for file_path in resolve_file_paths('facefusion/processors/modules') ]
	processor_modules = get_processors_modules(available_processors)

	for module in common_modules + processor_modules:
		if hasattr(module, 'create_static_model_set'):
			module.create_static_model_set.cache_clear()

	download_providers = download_providers or facefusion.choices.download_providers
	state_manager.set_item('download_providers', download_providers)
	return gradio.CheckboxGroup(value = state_manager.get_item('download_providers'))
