from typing import Any, List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_float_step
from facefusion.model_availability import register_model_dropdown, register_model_prepare_event
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.age_modifier import choices as age_modifier_choices
from facefusion.processors.modules.age_modifier.types import AgeModifierModel
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import begin_model_switch, finish_model_prepare, fixed_dropdown, model_dropdown_choices

AGE_MODIFIER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
AGE_MODIFIER_DIRECTION_SLIDER : Optional[gradio.Slider] = None
AGE_MODIFIER_MODULE = 'facefusion.processors.modules.age_modifier'


def _choices() -> List[Tuple[str, str]]:
	return model_dropdown_choices(age_modifier_choices.age_modifier_models, load_processor_module('age_modifier'), locale_module = AGE_MODIFIER_MODULE)


def model_dropdown_update(visible : Optional[Any] = None) -> gradio.Dropdown:
	dropdown_options : dict =\
	{
		'choices': _choices(),
		'value': state_manager.get_item('age_modifier_model')
	}
	if visible is not None:
		dropdown_options['visible'] = visible
	return fixed_dropdown(**dropdown_options)


def render() -> None:
	global AGE_MODIFIER_MODEL_DROPDOWN
	global AGE_MODIFIER_DIRECTION_SLIDER

	has_age_modifier = 'age_modifier' in state_manager.get_item('processors')
	AGE_MODIFIER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', AGE_MODIFIER_MODULE),
		info = translator.get('uis.model_dropdown_info', AGE_MODIFIER_MODULE),
		choices = _choices(),
		value = state_manager.get_item('age_modifier_model'),
		visible = has_age_modifier
	)
	AGE_MODIFIER_DIRECTION_SLIDER = gradio.Slider(
		label = translator.get('uis.direction_slider', AGE_MODIFIER_MODULE),
		info = translator.get('uis.direction_slider_info', AGE_MODIFIER_MODULE),
		value = state_manager.get_item('age_modifier_direction'),
		step = calculate_float_step(age_modifier_choices.age_modifier_direction_range),
		minimum = age_modifier_choices.age_modifier_direction_range[0],
		maximum = age_modifier_choices.age_modifier_direction_range[-1],
		visible = has_age_modifier
	)
	register_ui_component('age_modifier_model_dropdown', AGE_MODIFIER_MODEL_DROPDOWN)
	register_ui_component('age_modifier_direction_slider', AGE_MODIFIER_DIRECTION_SLIDER)
	register_model_dropdown('age_modifier_model_dropdown', AGE_MODIFIER_MODEL_DROPDOWN, model_dropdown_update)


def listen() -> None:
	ready_state = gradio.State(False)
	change_event = AGE_MODIFIER_MODEL_DROPDOWN.change(update_age_modifier_model, inputs = AGE_MODIFIER_MODEL_DROPDOWN, outputs = AGE_MODIFIER_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')
	prepare_event = change_event.then(prepare_age_modifier_model, outputs = [ AGE_MODIFIER_MODEL_DROPDOWN, ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('age_modifier_model_dropdown', prepare_event, ready_state)
	AGE_MODIFIER_DIRECTION_SLIDER.release(update_age_modifier_direction, inputs = AGE_MODIFIER_DIRECTION_SLIDER)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ AGE_MODIFIER_MODEL_DROPDOWN, AGE_MODIFIER_DIRECTION_SLIDER ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Tuple[Any, Any]:
	processors = coerce_ui_processors(processors)
	visibility = mount_visibility('age_modifier' in processors)
	return model_dropdown_update(visible = visibility), gradio.update(visible = visibility)


def update_age_modifier_model(age_modifier_model : AgeModifierModel) -> gradio.Dropdown:
	age_modifier_module = load_processor_module('age_modifier')
	begin_model_switch(age_modifier_module, 'age_modifier_model', age_modifier_model, age_modifier_choices.age_modifier_models)
	return model_dropdown_update()


def prepare_age_modifier_model() -> Tuple[Any, bool]:
	age_modifier_module = load_processor_module('age_modifier')
	expected_model = state_manager.get_item('age_modifier_model')

	if finish_model_prepare(age_modifier_module, 'age_modifier_model', expected_model):
		return model_dropdown_update(), True
	return gradio.skip(), False


def update_age_modifier_direction(age_modifier_direction : float) -> None:
	state_manager.set_item('age_modifier_direction', int(age_modifier_direction))
