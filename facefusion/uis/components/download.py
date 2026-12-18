from typing import List, Optional, Tuple, Union

import gradio

import facefusion.choices
from facefusion import content_analyser, face_classifier, face_detector, face_landmarker, face_masker, face_recognizer, state_manager, translator, voice_extractor
from facefusion.download_status import render_progress_markup
from facefusion.filesystem import get_file_name, resolve_file_paths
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


def render_status() -> None:
	STATUS_HTMLS.append(gradio.HTML(
		value = render_progress_markup(),
		elem_classes = [ 'download-status' ]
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
	DOWNLOAD_PROVIDERS_CHECKBOX_GROUP.change(update_download_providers, inputs = DOWNLOAD_PROVIDERS_CHECKBOX_GROUP, outputs = DOWNLOAD_PROVIDERS_CHECKBOX_GROUP)
	DOWNLOAD_SCOPE_DROPDOWN.change(update_download_scope, inputs = DOWNLOAD_SCOPE_DROPDOWN)
	DOWNLOAD_SELECTED_BUTTON.click(download_selected_models, outputs = LOCAL_MODELS_MARKDOWN, concurrency_id = 'model_download', show_progress = 'minimal')
	DOWNLOAD_SCOPE_BUTTON.click(download_scope_models, inputs = DOWNLOAD_SCOPE_DROPDOWN, outputs = LOCAL_MODELS_MARKDOWN, concurrency_id = 'model_download', show_progress = 'minimal')
	REFRESH_MODELS_BUTTON.click(describe_local_models, outputs = LOCAL_MODELS_MARKDOWN, show_progress = 'hidden')
	OPEN_MODELS_BUTTON.click(open_models_directory, outputs = MODELS_PATH_TEXTBOX, show_progress = 'hidden')

	if STATUS_HTMLS:
		gradio.Timer(0.5).tick(broadcast_status, outputs = STATUS_HTMLS, queue = False, show_progress = 'hidden', show_api = False)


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
