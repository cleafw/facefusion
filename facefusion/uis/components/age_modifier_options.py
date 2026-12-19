from typing import List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_float_step
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.age_modifier import choices as age_modifier_choices
from facefusion.processors.modules.age_modifier.types import AgeModifierModel
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import fixed_dropdown

AGE_MODIFIER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
AGE_MODIFIER_DIRECTION_SLIDER : Optional[gradio.Slider] = None


def render() -> None:
	global AGE_MODIFIER_MODEL_DROPDOWN
	global AGE_MODIFIER_DIRECTION_SLIDER

	has_age_modifier = 'age_modifier' in state_manager.get_item('processors')
	AGE_MODIFIER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', 'facefusion.processors.modules.age_modifier'),
		info = translator.get('uis.model_dropdown_info', 'facefusion.processors.modules.age_modifier'),
		choices = age_modifier_choices.age_modifier_models,
		value = state_manager.get_item('age_modifier_model'),
		visible = has_age_modifier
	)
	AGE_MODIFIER_DIRECTION_SLIDER = gradio.Slider(
		label = translator.get('uis.direction_slider', 'facefusion.processors.modules.age_modifier'),
		info = translator.get('uis.direction_slider_info', 'facefusion.processors.modules.age_modifier'),
		value = state_manager.get_item('age_modifier_direction'),
		step = calculate_float_step(age_modifier_choices.age_modifier_direction_range),
		minimum = age_modifier_choices.age_modifier_direction_range[0],
		maximum = age_modifier_choices.age_modifier_direction_range[-1],
		visible = has_age_modifier
	)
	register_ui_component('age_modifier_model_dropdown', AGE_MODIFIER_MODEL_DROPDOWN)
	register_ui_component('age_modifier_direction_slider', AGE_MODIFIER_DIRECTION_SLIDER)


def listen() -> None:
	AGE_MODIFIER_MODEL_DROPDOWN.change(update_age_modifier_model, inputs = AGE_MODIFIER_MODEL_DROPDOWN, outputs = AGE_MODIFIER_MODEL_DROPDOWN, show_progress = 'hidden')
	AGE_MODIFIER_DIRECTION_SLIDER.release(update_age_modifier_direction, inputs = AGE_MODIFIER_DIRECTION_SLIDER)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ AGE_MODIFIER_MODEL_DROPDOWN, AGE_MODIFIER_DIRECTION_SLIDER ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Tuple[dict, dict]:
	processors = coerce_ui_processors(processors)
	visibility = mount_visibility('age_modifier' in processors)
	return gradio.update(visible = visibility), gradio.update(visible = visibility)


def update_age_modifier_model(age_modifier_model : AgeModifierModel) -> gradio.Dropdown:
	age_modifier_module = load_processor_module('age_modifier')
	age_modifier_module.clear_inference_pool()
	state_manager.set_item('age_modifier_model', age_modifier_model)

	if age_modifier_module.pre_check():
		return fixed_dropdown(value = state_manager.get_item('age_modifier_model'))
	return fixed_dropdown()


def update_age_modifier_direction(age_modifier_direction : float) -> None:
	state_manager.set_item('age_modifier_direction', int(age_modifier_direction))
