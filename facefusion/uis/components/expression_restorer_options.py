from typing import List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_float_step
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.expression_restorer import choices as expression_restorer_choices
from facefusion.processors.modules.expression_restorer.types import ExpressionRestorerArea, ExpressionRestorerModel
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import fixed_dropdown

EXPRESSION_RESTORER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
EXPRESSION_RESTORER_FACTOR_SLIDER : Optional[gradio.Slider] = None
EXPRESSION_RESTORER_AREAS_CHECKBOX_GROUP : Optional[gradio.CheckboxGroup] = None


def render() -> None:
	global EXPRESSION_RESTORER_MODEL_DROPDOWN
	global EXPRESSION_RESTORER_FACTOR_SLIDER
	global EXPRESSION_RESTORER_AREAS_CHECKBOX_GROUP

	has_expression_restorer = 'expression_restorer' in state_manager.get_item('processors')
	EXPRESSION_RESTORER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', 'facefusion.processors.modules.expression_restorer'),
		info = translator.get('uis.model_dropdown_info', 'facefusion.processors.modules.expression_restorer'),
		choices = expression_restorer_choices.expression_restorer_models,
		value = state_manager.get_item('expression_restorer_model'),
		visible = has_expression_restorer
	)
	EXPRESSION_RESTORER_FACTOR_SLIDER = gradio.Slider(
		label = translator.get('uis.factor_slider', 'facefusion.processors.modules.expression_restorer'),
		info = translator.get('uis.factor_slider_info', 'facefusion.processors.modules.expression_restorer'),
		value = state_manager.get_item('expression_restorer_factor'),
		step = calculate_float_step(expression_restorer_choices.expression_restorer_factor_range),
		minimum = expression_restorer_choices.expression_restorer_factor_range[0],
		maximum = expression_restorer_choices.expression_restorer_factor_range[-1],
		visible = has_expression_restorer
	)
	EXPRESSION_RESTORER_AREAS_CHECKBOX_GROUP = gradio.CheckboxGroup(
		label = translator.get('uis.areas_checkbox_group', 'facefusion.processors.modules.expression_restorer'),
		info = translator.get('uis.areas_checkbox_group_info', 'facefusion.processors.modules.expression_restorer'),
		choices = expression_restorer_choices.expression_restorer_areas,
		value = state_manager.get_item('expression_restorer_areas'),
		visible = has_expression_restorer
	)
	register_ui_component('expression_restorer_model_dropdown', EXPRESSION_RESTORER_MODEL_DROPDOWN)
	register_ui_component('expression_restorer_factor_slider', EXPRESSION_RESTORER_FACTOR_SLIDER)
	register_ui_component('expression_restorer_areas_checkbox_group', EXPRESSION_RESTORER_AREAS_CHECKBOX_GROUP)


def listen() -> None:
	EXPRESSION_RESTORER_MODEL_DROPDOWN.change(update_expression_restorer_model, inputs = EXPRESSION_RESTORER_MODEL_DROPDOWN, outputs = EXPRESSION_RESTORER_MODEL_DROPDOWN, show_progress = 'hidden')
	EXPRESSION_RESTORER_FACTOR_SLIDER.release(update_expression_restorer_factor, inputs = EXPRESSION_RESTORER_FACTOR_SLIDER)
	EXPRESSION_RESTORER_AREAS_CHECKBOX_GROUP.change(update_expression_restorer_areas, inputs = EXPRESSION_RESTORER_AREAS_CHECKBOX_GROUP, outputs = EXPRESSION_RESTORER_AREAS_CHECKBOX_GROUP)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ EXPRESSION_RESTORER_MODEL_DROPDOWN, EXPRESSION_RESTORER_FACTOR_SLIDER, EXPRESSION_RESTORER_AREAS_CHECKBOX_GROUP ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Tuple[dict, dict, dict]:
	processors = coerce_ui_processors(processors)
	visibility = mount_visibility('expression_restorer' in processors)
	return gradio.update(visible = visibility), gradio.update(visible = visibility), gradio.update(visible = visibility)


def update_expression_restorer_model(expression_restorer_model : ExpressionRestorerModel) -> gradio.Dropdown:
	expression_restorer_module = load_processor_module('expression_restorer')
	expression_restorer_module.clear_inference_pool()
	state_manager.set_item('expression_restorer_model', expression_restorer_model)

	if expression_restorer_module.pre_check():
		return fixed_dropdown(value = state_manager.get_item('expression_restorer_model'))
	return fixed_dropdown()


def update_expression_restorer_factor(expression_restorer_factor : float) -> None:
	state_manager.set_item('expression_restorer_factor', int(expression_restorer_factor))


def update_expression_restorer_areas(expression_restorer_areas : List[ExpressionRestorerArea]) -> gradio.CheckboxGroup:
	expression_restorer_areas = expression_restorer_areas or expression_restorer_choices.expression_restorer_areas
	state_manager.set_item('expression_restorer_areas', expression_restorer_areas)
	return gradio.CheckboxGroup(value = state_manager.get_item('expression_restorer_areas'))
