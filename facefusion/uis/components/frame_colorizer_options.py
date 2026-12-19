from typing import Any, List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_int_step
from facefusion.model_availability import register_model_dropdown, register_model_prepare_event
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.frame_colorizer import choices as frame_colorizer_choices
from facefusion.processors.modules.frame_colorizer.types import FrameColorizerModel
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import begin_model_switch, finish_model_prepare, fixed_dropdown, model_dropdown_choices

FRAME_COLORIZER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
FRAME_COLORIZER_SIZE_DROPDOWN : Optional[gradio.Dropdown] = None
FRAME_COLORIZER_BLEND_SLIDER : Optional[gradio.Slider] = None
FRAME_COLORIZER_MODULE = 'facefusion.processors.modules.frame_colorizer'


def _choices() -> List[Tuple[str, str]]:
	return model_dropdown_choices(frame_colorizer_choices.frame_colorizer_models, load_processor_module('frame_colorizer'), locale_module = FRAME_COLORIZER_MODULE)


def model_dropdown_update(visible : Optional[Any] = None) -> gradio.Dropdown:
	dropdown_options : dict =\
	{
		'choices': _choices(),
		'value': state_manager.get_item('frame_colorizer_model')
	}
	if visible is not None:
		dropdown_options['visible'] = visible
	return fixed_dropdown(**dropdown_options)


def render() -> None:
	global FRAME_COLORIZER_MODEL_DROPDOWN
	global FRAME_COLORIZER_SIZE_DROPDOWN
	global FRAME_COLORIZER_BLEND_SLIDER

	has_frame_colorizer = 'frame_colorizer' in state_manager.get_item('processors')
	FRAME_COLORIZER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', FRAME_COLORIZER_MODULE),
		info = translator.get('uis.model_dropdown_info', FRAME_COLORIZER_MODULE),
		choices = _choices(),
		value = state_manager.get_item('frame_colorizer_model'),
		visible = has_frame_colorizer
	)
	FRAME_COLORIZER_SIZE_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.size_dropdown', FRAME_COLORIZER_MODULE),
		info = translator.get('uis.size_dropdown_info', FRAME_COLORIZER_MODULE),
		choices = frame_colorizer_choices.frame_colorizer_sizes,
		value = state_manager.get_item('frame_colorizer_size'),
		visible = has_frame_colorizer
	)
	FRAME_COLORIZER_BLEND_SLIDER = gradio.Slider(
		label = translator.get('uis.blend_slider', FRAME_COLORIZER_MODULE),
		info = translator.get('uis.blend_slider_info', FRAME_COLORIZER_MODULE),
		value = state_manager.get_item('frame_colorizer_blend'),
		step = calculate_int_step(frame_colorizer_choices.frame_colorizer_blend_range),
		minimum = frame_colorizer_choices.frame_colorizer_blend_range[0],
		maximum = frame_colorizer_choices.frame_colorizer_blend_range[-1],
		visible = has_frame_colorizer
	)
	register_ui_component('frame_colorizer_model_dropdown', FRAME_COLORIZER_MODEL_DROPDOWN)
	register_ui_component('frame_colorizer_size_dropdown', FRAME_COLORIZER_SIZE_DROPDOWN)
	register_ui_component('frame_colorizer_blend_slider', FRAME_COLORIZER_BLEND_SLIDER)
	register_model_dropdown('frame_colorizer_model_dropdown', FRAME_COLORIZER_MODEL_DROPDOWN, model_dropdown_update)


def listen() -> None:
	ready_state = gradio.State(False)
	change_event = FRAME_COLORIZER_MODEL_DROPDOWN.change(update_frame_colorizer_model, inputs = FRAME_COLORIZER_MODEL_DROPDOWN, outputs = FRAME_COLORIZER_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')
	prepare_event = change_event.then(prepare_frame_colorizer_model, outputs = [ FRAME_COLORIZER_MODEL_DROPDOWN, ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('frame_colorizer_model_dropdown', prepare_event, ready_state)
	FRAME_COLORIZER_SIZE_DROPDOWN.change(update_frame_colorizer_size, inputs = FRAME_COLORIZER_SIZE_DROPDOWN)
	FRAME_COLORIZER_BLEND_SLIDER.release(update_frame_colorizer_blend, inputs = FRAME_COLORIZER_BLEND_SLIDER)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ FRAME_COLORIZER_MODEL_DROPDOWN, FRAME_COLORIZER_BLEND_SLIDER, FRAME_COLORIZER_SIZE_DROPDOWN ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Tuple[Any, Any, Any]:
	processors = coerce_ui_processors(processors)
	visibility = mount_visibility('frame_colorizer' in processors)
	return model_dropdown_update(visible = visibility), gradio.update(visible = visibility), gradio.update(visible = visibility)


def update_frame_colorizer_model(frame_colorizer_model : FrameColorizerModel) -> gradio.Dropdown:
	frame_colorizer_module = load_processor_module('frame_colorizer')
	begin_model_switch(frame_colorizer_module, 'frame_colorizer_model', frame_colorizer_model, frame_colorizer_choices.frame_colorizer_models)
	return model_dropdown_update()


def prepare_frame_colorizer_model() -> Tuple[Any, bool]:
	frame_colorizer_module = load_processor_module('frame_colorizer')
	expected_model = state_manager.get_item('frame_colorizer_model')

	if finish_model_prepare(frame_colorizer_module, 'frame_colorizer_model', expected_model):
		return model_dropdown_update(), True
	return gradio.skip(), False


def update_frame_colorizer_size(frame_colorizer_size : str) -> None:
	state_manager.set_item('frame_colorizer_size', frame_colorizer_size)


def update_frame_colorizer_blend(frame_colorizer_blend : float) -> None:
	state_manager.set_item('frame_colorizer_blend', int(frame_colorizer_blend))
