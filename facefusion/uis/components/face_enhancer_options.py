from typing import Any, List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_float_step, calculate_int_step
from facefusion.model_availability import register_model_dropdown, register_model_prepare_event
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.face_enhancer import choices as face_enhancer_choices
from facefusion.processors.modules.face_enhancer.types import FaceEnhancerModel, FaceEnhancerWeight
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import begin_model_switch, finish_model_prepare, fixed_dropdown, model_dropdown_choices

FACE_ENHANCER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
FACE_ENHANCER_BLEND_SLIDER : Optional[gradio.Slider] = None
FACE_ENHANCER_WEIGHT_SLIDER : Optional[gradio.Slider] = None
FACE_ENHANCER_MODULE = 'facefusion.processors.modules.face_enhancer'


def _choices() -> List[Tuple[str, str]]:
	return model_dropdown_choices(face_enhancer_choices.face_enhancer_models, load_processor_module('face_enhancer'), locale_module = FACE_ENHANCER_MODULE)


def model_dropdown_update(visible : Optional[Any] = None) -> gradio.Dropdown:
	dropdown_options : dict =\
	{
		'choices': _choices(),
		'value': state_manager.get_item('face_enhancer_model')
	}
	if visible is not None:
		dropdown_options['visible'] = visible
	return fixed_dropdown(**dropdown_options)


def render() -> None:
	global FACE_ENHANCER_MODEL_DROPDOWN
	global FACE_ENHANCER_BLEND_SLIDER
	global FACE_ENHANCER_WEIGHT_SLIDER

	has_face_enhancer = 'face_enhancer' in state_manager.get_item('processors')
	FACE_ENHANCER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', FACE_ENHANCER_MODULE),
		info = translator.get('uis.model_dropdown_info', FACE_ENHANCER_MODULE),
		choices = _choices(),
		value = state_manager.get_item('face_enhancer_model'),
		visible = has_face_enhancer
	)
	FACE_ENHANCER_BLEND_SLIDER = gradio.Slider(
		label = translator.get('uis.blend_slider', FACE_ENHANCER_MODULE),
		info = translator.get('uis.blend_slider_info', FACE_ENHANCER_MODULE),
		value = state_manager.get_item('face_enhancer_blend'),
		step = calculate_int_step(face_enhancer_choices.face_enhancer_blend_range),
		minimum = face_enhancer_choices.face_enhancer_blend_range[0],
		maximum = face_enhancer_choices.face_enhancer_blend_range[-1],
		visible = has_face_enhancer
	)
	FACE_ENHANCER_WEIGHT_SLIDER = gradio.Slider(
		label = translator.get('uis.weight_slider', FACE_ENHANCER_MODULE),
		info = translator.get('uis.weight_slider_info', FACE_ENHANCER_MODULE),
		value = state_manager.get_item('face_enhancer_weight'),
		step = calculate_float_step(face_enhancer_choices.face_enhancer_weight_range),
		minimum = face_enhancer_choices.face_enhancer_weight_range[0],
		maximum = face_enhancer_choices.face_enhancer_weight_range[-1],
		visible = has_face_enhancer and load_processor_module('face_enhancer').get_inference_pool() and load_processor_module('face_enhancer').has_weight_input()
	)
	register_ui_component('face_enhancer_model_dropdown', FACE_ENHANCER_MODEL_DROPDOWN)
	register_ui_component('face_enhancer_blend_slider', FACE_ENHANCER_BLEND_SLIDER)
	register_ui_component('face_enhancer_weight_slider', FACE_ENHANCER_WEIGHT_SLIDER)
	register_model_dropdown('face_enhancer_model_dropdown', FACE_ENHANCER_MODEL_DROPDOWN, model_dropdown_update)


def listen() -> None:
	ready_state = gradio.State(False)
	change_event = FACE_ENHANCER_MODEL_DROPDOWN.change(update_face_enhancer_model, inputs = FACE_ENHANCER_MODEL_DROPDOWN, outputs = FACE_ENHANCER_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')
	prepare_event = change_event.then(prepare_face_enhancer_model, outputs = [ FACE_ENHANCER_MODEL_DROPDOWN, FACE_ENHANCER_WEIGHT_SLIDER, ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('face_enhancer_model_dropdown', prepare_event, ready_state)
	FACE_ENHANCER_BLEND_SLIDER.release(update_face_enhancer_blend, inputs = FACE_ENHANCER_BLEND_SLIDER)
	FACE_ENHANCER_WEIGHT_SLIDER.release(update_face_enhancer_weight, inputs = FACE_ENHANCER_WEIGHT_SLIDER)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ FACE_ENHANCER_MODEL_DROPDOWN, FACE_ENHANCER_BLEND_SLIDER, FACE_ENHANCER_WEIGHT_SLIDER ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Tuple[Any, Any, Any]:
	processors = coerce_ui_processors(processors)
	has_face_enhancer = 'face_enhancer' in processors
	weight_shown = False
	if has_face_enhancer:
		face_enhancer_module = load_processor_module('face_enhancer')
		weight_shown = bool(face_enhancer_module.get_inference_pool() and face_enhancer_module.has_weight_input())
	return model_dropdown_update(visible = mount_visibility(has_face_enhancer)), gradio.update(visible = mount_visibility(has_face_enhancer)), gradio.update(visible = mount_visibility(weight_shown))


def update_face_enhancer_model(face_enhancer_model : FaceEnhancerModel) -> gradio.Dropdown:
	face_enhancer_module = load_processor_module('face_enhancer')
	begin_model_switch(face_enhancer_module, 'face_enhancer_model', face_enhancer_model, face_enhancer_choices.face_enhancer_models)
	return model_dropdown_update()


def prepare_face_enhancer_model() -> Tuple[Any, Any, bool]:
	face_enhancer_module = load_processor_module('face_enhancer')
	expected_model = state_manager.get_item('face_enhancer_model')

	if finish_model_prepare(face_enhancer_module, 'face_enhancer_model', expected_model):
		return model_dropdown_update(), gradio.Slider(visible = face_enhancer_module.has_weight_input()), True
	return gradio.skip(), gradio.skip(), False


def update_face_enhancer_blend(face_enhancer_blend : float) -> None:
	state_manager.set_item('face_enhancer_blend', int(face_enhancer_blend))


def update_face_enhancer_weight(face_enhancer_weight : FaceEnhancerWeight) -> None:
	state_manager.set_item('face_enhancer_weight', face_enhancer_weight)
