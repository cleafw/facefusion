from typing import List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.download import cancel_active_downloads
from facefusion.download_status import finish
from facefusion.filesystem import get_file_name, resolve_file_paths
from facefusion.processor_download import schedule_processor_downloads
from facefusion.processors.core import get_processors_modules
from facefusion.uis.core import register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors

PROCESSORS_CHECKBOX_GROUP : Optional[gradio.CheckboxGroup] = None
DOWNLOAD_PROCESSORS_BUTTON : Optional[gradio.Button] = None


def render() -> None:
	global PROCESSORS_CHECKBOX_GROUP
	global DOWNLOAD_PROCESSORS_BUTTON

	PROCESSORS_CHECKBOX_GROUP = gradio.CheckboxGroup(
		label = translator.get('uis.processors_checkbox_group'),
		info = translator.get('uis.processors_checkbox_group_info'),
		choices = sort_processor_choices(state_manager.get_item('processors')),
		value = state_manager.get_item('processors'),
		elem_classes = 'processor-choices'
	)
	gradio.Markdown(
		value = translator.get('uis.download_processors_hint') or '',
		elem_classes = [ 'shell-hint' ]
	)
	DOWNLOAD_PROCESSORS_BUTTON = gradio.Button(
		value = translator.get('uis.download_processors_button'),
		size = 'sm'
	)
	register_ui_component('processors_checkbox_group', PROCESSORS_CHECKBOX_GROUP)


def listen() -> None:
	PROCESSORS_CHECKBOX_GROUP.change(update_processors, inputs = PROCESSORS_CHECKBOX_GROUP, outputs = PROCESSORS_CHECKBOX_GROUP, queue = False, show_progress = 'hidden')
	DOWNLOAD_PROCESSORS_BUTTON.click(request_processor_download, queue = False, show_progress = 'hidden')


def request_processor_download() -> None:
	processors = coerce_ui_processors(state_manager.get_item('processors'))

	if not processors:
		finish(translator.get('uis.download_no_processors'))
		return

	schedule_processor_downloads(processors, delay = 0)


def update_processors(processors : List[str]):
	selected = coerce_ui_processors(processors)
	previous = list(state_manager.get_item('processors') or [])

	if selected != previous:
		removed = [ processor for processor in previous if processor not in selected ]

		if removed:
			cancel_active_downloads()

		for processor_module in get_processors_modules(removed):
			if hasattr(processor_module, 'clear_inference_pool'):
				processor_module.clear_inference_pool()

		state_manager.set_item('processors', selected)

		if selected:
			schedule_processor_downloads(selected)
		else:
			schedule_processor_downloads([], delay = 0)

	if list(processors or []) != selected:
		return gradio.update(value = selected)

	return gradio.skip()


def sort_processors(processors : List[str]) -> List[str]:
	available_processors = [ get_file_name(file_path) for file_path in resolve_file_paths('facefusion/processors/modules') ]
	current_processors = []

	for processor in processors + available_processors:
		if processor in available_processors and processor not in current_processors:
			current_processors.append(processor)

	return current_processors


def sort_processor_choices(processors : List[str]) -> List[Tuple[str, str]]:
	return [ (resolve_processor_label(processor_id), processor_id) for processor_id in sort_processors(processors) ]


def resolve_processor_label(processor_id : str) -> str:
	label = translator.get('uis.processor_labels.' + processor_id)
	return label or processor_id
