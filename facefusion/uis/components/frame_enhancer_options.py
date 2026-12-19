from typing import Any, List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_int_step
from facefusion.model_availability import register_model_dropdown, register_model_prepare_event
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.frame_enhancer import choices as frame_enhancer_choices
from facefusion.processors.modules.frame_enhancer.types import FrameEnhancerModel
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import begin_model_switch, finish_model_prepare, fixed_dropdown, model_dropdown_choices

FRAME_ENHANCER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
FRAME_ENHANCER_BLEND_SLIDER : Optional[gradio.Slider] = None
FRAME_ENHANCER_MODULE = 'facefusion.processors.modules.frame_enhancer'


def _choices() -> List[Tuple[str, str]]:
	return model_dropdown_choices(frame_enhancer_choices.frame_enhancer_models, load_processor_module('frame_enhancer'), locale_module = FRAME_ENHANCER_MODULE)


def model_dropdown_update(visible : Optional[Any] = None) -> gradio.Dropdown:
	dropdown_options : dict =\
	{
		'choices': _choices(),
		'value': state_manager.get_item('frame_enhancer_model')
	}
	if visible is not None:
		dropdown_options['visible'] = visible
	return fixed_dropdown(**dropdown_options)


def render() -> None:
	global FRAME_ENHANCER_MODEL_DROPDOWN
	global FRAME_ENHANCER_BLEND_SLIDER

	has_frame_enhancer = 'frame_enhancer' in state_manager.get_item('processors')
	FRAME_ENHANCER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', FRAME_ENHANCER_MODULE),
		info = translator.get('uis.model_dropdown_info', FRAME_ENHANCER_MODULE),
		choices = _choices(),
		value = state_manager.get_item('frame_enhancer_model'),
		visible = has_frame_enhancer
	)
	FRAME_ENHANCER_BLEND_SLIDER = gradio.Slider(
		label = translator.get('uis.blend_slider', FRAME_ENHANCER_MODULE),
		info = translator.get('uis.blend_slider_info', FRAME_ENHANCER_MODULE),
		value = state_manager.get_item('frame_enhancer_blend'),
		step = calculate_int_step(frame_enhancer_choices.frame_enhancer_blend_range),
		minimum = frame_enhancer_choices.frame_enhancer_blend_range[0],
		maximum = frame_enhancer_choices.frame_enhancer_blend_range[-1],
		visible = has_frame_enhancer
	)
	register_ui_component('frame_enhancer_model_dropdown', FRAME_ENHANCER_MODEL_DROPDOWN)
	register_ui_component('frame_enhancer_blend_slider', FRAME_ENHANCER_BLEND_SLIDER)
	register_model_dropdown('frame_enhancer_model_dropdown', FRAME_ENHANCER_MODEL_DROPDOWN, model_dropdown_update)


def listen() -> None:
	ready_state = gradio.State(False)
	change_event = FRAME_ENHANCER_MODEL_DROPDOWN.change(update_frame_enhancer_model, inputs = FRAME_ENHANCER_MODEL_DROPDOWN, outputs = FRAME_ENHANCER_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')
	prepare_event = change_event.then(prepare_frame_enhancer_model, outputs = [ FRAME_ENHANCER_MODEL_DROPDOWN, ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('frame_enhancer_model_dropdown', prepare_event, ready_state)
	FRAME_ENHANCER_BLEND_SLIDER.release(update_frame_enhancer_blend, inputs = FRAME_ENHANCER_BLEND_SLIDER)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ FRAME_ENHANCER_MODEL_DROPDOWN, FRAME_ENHANCER_BLEND_SLIDER ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Tuple[Any, Any]:
	processors = coerce_ui_processors(processors)
	visibility = mount_visibility('frame_enhancer' in processors)
	return model_dropdown_update(visible = visibility), gradio.update(visible = visibility)


def update_frame_enhancer_model(frame_enhancer_model : FrameEnhancerModel) -> gradio.Dropdown:
	frame_enhancer_module = load_processor_module('frame_enhancer')
	begin_model_switch(frame_enhancer_module, 'frame_enhancer_model', frame_enhancer_model, frame_enhancer_choices.frame_enhancer_models)
	return model_dropdown_update()


def prepare_frame_enhancer_model() -> Tuple[Any, bool]:
	frame_enhancer_module = load_processor_module('frame_enhancer')
	expected_model = state_manager.get_item('frame_enhancer_model')

	if finish_model_prepare(frame_enhancer_module, 'frame_enhancer_model', expected_model):
		return model_dropdown_update(), True
	return gradio.skip(), False


def update_frame_enhancer_blend(frame_enhancer_blend : float) -> None:
	state_manager.set_item('frame_enhancer_blend', int(frame_enhancer_blend))
