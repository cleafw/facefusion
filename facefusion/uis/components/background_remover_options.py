from typing import Any, List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_int_step
from facefusion.model_availability import register_model_dropdown, register_model_prepare_event
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.background_remover import choices as background_remover_choices
from facefusion.processors.modules.background_remover.types import BackgroundRemoverModel
from facefusion.sanitizer import sanitize_int_range
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import begin_model_switch, finish_model_prepare, fixed_dropdown, model_dropdown_choices

BACKGROUND_REMOVER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
BACKGROUND_REMOVER_FILL_COLOR_WRAPPER : Optional[gradio.Group] = None
BACKGROUND_REMOVER_FILL_COLOR_RED_NUMBER : Optional[gradio.Number] = None
BACKGROUND_REMOVER_FILL_COLOR_GREEN_NUMBER : Optional[gradio.Number] = None
BACKGROUND_REMOVER_FILL_COLOR_BLUE_NUMBER : Optional[gradio.Number] = None
BACKGROUND_REMOVER_FILL_COLOR_ALPHA_NUMBER : Optional[gradio.Number] = None
BACKGROUND_REMOVER_DESPILL_COLOR_WRAPPER : Optional[gradio.Group] = None
BACKGROUND_REMOVER_DESPILL_COLOR_RED_NUMBER : Optional[gradio.Number] = None
BACKGROUND_REMOVER_DESPILL_COLOR_GREEN_NUMBER : Optional[gradio.Number] = None
BACKGROUND_REMOVER_DESPILL_COLOR_BLUE_NUMBER : Optional[gradio.Number] = None
BACKGROUND_REMOVER_DESPILL_COLOR_ALPHA_NUMBER : Optional[gradio.Number] = None
BACKGROUND_REMOVER_MODULE = 'facefusion.processors.modules.background_remover'


def _choices() -> List[Tuple[str, str]]:
	return model_dropdown_choices(background_remover_choices.background_remover_models, load_processor_module('background_remover'), locale_module = BACKGROUND_REMOVER_MODULE)


def model_dropdown_update(visible : Optional[Any] = None) -> gradio.Dropdown:
	dropdown_options : dict =\
	{
		'choices': _choices(),
		'value': state_manager.get_item('background_remover_model')
	}
	if visible is not None:
		dropdown_options['visible'] = visible
	return fixed_dropdown(**dropdown_options)


def render() -> None:
	global BACKGROUND_REMOVER_MODEL_DROPDOWN
	global BACKGROUND_REMOVER_FILL_COLOR_WRAPPER
	global BACKGROUND_REMOVER_FILL_COLOR_RED_NUMBER
	global BACKGROUND_REMOVER_FILL_COLOR_GREEN_NUMBER
	global BACKGROUND_REMOVER_FILL_COLOR_BLUE_NUMBER
	global BACKGROUND_REMOVER_FILL_COLOR_ALPHA_NUMBER
	global BACKGROUND_REMOVER_DESPILL_COLOR_WRAPPER
	global BACKGROUND_REMOVER_DESPILL_COLOR_RED_NUMBER
	global BACKGROUND_REMOVER_DESPILL_COLOR_GREEN_NUMBER
	global BACKGROUND_REMOVER_DESPILL_COLOR_BLUE_NUMBER
	global BACKGROUND_REMOVER_DESPILL_COLOR_ALPHA_NUMBER

	has_background_remover = 'background_remover' in state_manager.get_item('processors')
	background_remover_fill_color = state_manager.get_item('background_remover_fill_color')
	background_remover_despill_color = state_manager.get_item('background_remover_despill_color')
	BACKGROUND_REMOVER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', BACKGROUND_REMOVER_MODULE),
		info = translator.get('uis.model_dropdown_info', BACKGROUND_REMOVER_MODULE),
		choices = _choices(),
		value = state_manager.get_item('background_remover_model'),
		visible = has_background_remover
	)
	with gradio.Group(visible = has_background_remover) as BACKGROUND_REMOVER_FILL_COLOR_WRAPPER:
		with gradio.Row():
			BACKGROUND_REMOVER_FILL_COLOR_RED_NUMBER = gradio.Number(
				label = translator.get('uis.fill_color_red_number', BACKGROUND_REMOVER_MODULE),
				value = background_remover_fill_color[0],
				minimum = background_remover_choices.background_remover_color_range[0],
				maximum = background_remover_choices.background_remover_color_range[-1],
				step = calculate_int_step(background_remover_choices.background_remover_color_range)
			)
			BACKGROUND_REMOVER_FILL_COLOR_GREEN_NUMBER = gradio.Number(
				label = translator.get('uis.fill_color_green_number', BACKGROUND_REMOVER_MODULE),
				value = background_remover_fill_color[1],
				minimum = background_remover_choices.background_remover_color_range[0],
				maximum = background_remover_choices.background_remover_color_range[-1],
				step = calculate_int_step(background_remover_choices.background_remover_color_range)
			)
		with gradio.Row():
			BACKGROUND_REMOVER_FILL_COLOR_BLUE_NUMBER = gradio.Number(
				label = translator.get('uis.fill_color_blue_number', BACKGROUND_REMOVER_MODULE),
				value = background_remover_fill_color[2],
				minimum = background_remover_choices.background_remover_color_range[0],
				maximum = background_remover_choices.background_remover_color_range[-1],
				step = calculate_int_step(background_remover_choices.background_remover_color_range)
			)
			BACKGROUND_REMOVER_FILL_COLOR_ALPHA_NUMBER = gradio.Number(
				label = translator.get('uis.fill_color_alpha_number', BACKGROUND_REMOVER_MODULE),
				value = background_remover_fill_color[3],
				minimum = background_remover_choices.background_remover_color_range[0],
				maximum = background_remover_choices.background_remover_color_range[-1],
				step = calculate_int_step(background_remover_choices.background_remover_color_range)
			)
	with gradio.Group(visible = has_background_remover) as BACKGROUND_REMOVER_DESPILL_COLOR_WRAPPER:
		with gradio.Row():
			BACKGROUND_REMOVER_DESPILL_COLOR_RED_NUMBER = gradio.Number(
				label = translator.get('uis.despill_color_red_number', BACKGROUND_REMOVER_MODULE),
				value = background_remover_despill_color[0],
				minimum = background_remover_choices.background_remover_color_range[0],
				maximum = background_remover_choices.background_remover_color_range[-1],
				step = calculate_int_step(background_remover_choices.background_remover_color_range)
			)
			BACKGROUND_REMOVER_DESPILL_COLOR_GREEN_NUMBER = gradio.Number(
				label = translator.get('uis.despill_color_green_number', BACKGROUND_REMOVER_MODULE),
				value = background_remover_despill_color[1],
				minimum = background_remover_choices.background_remover_color_range[0],
				maximum = background_remover_choices.background_remover_color_range[-1],
				step = calculate_int_step(background_remover_choices.background_remover_color_range)
			)
		with gradio.Row():
			BACKGROUND_REMOVER_DESPILL_COLOR_BLUE_NUMBER = gradio.Number(
				label = translator.get('uis.despill_color_blue_number', BACKGROUND_REMOVER_MODULE),
				value = background_remover_despill_color[2],
				minimum = background_remover_choices.background_remover_color_range[0],
				maximum = background_remover_choices.background_remover_color_range[-1],
				step = calculate_int_step(background_remover_choices.background_remover_color_range)
			)
			BACKGROUND_REMOVER_DESPILL_COLOR_ALPHA_NUMBER = gradio.Number(
				label = translator.get('uis.despill_color_alpha_number', BACKGROUND_REMOVER_MODULE),
				value = background_remover_despill_color[3],
				minimum = background_remover_choices.background_remover_color_range[0],
				maximum = background_remover_choices.background_remover_color_range[-1],
				step = calculate_int_step(background_remover_choices.background_remover_color_range)
			)
	register_ui_component('background_remover_model_dropdown', BACKGROUND_REMOVER_MODEL_DROPDOWN)
	register_ui_component('background_remover_fill_color_red_number', BACKGROUND_REMOVER_FILL_COLOR_RED_NUMBER)
	register_ui_component('background_remover_fill_color_green_number', BACKGROUND_REMOVER_FILL_COLOR_GREEN_NUMBER)
	register_ui_component('background_remover_fill_color_blue_number', BACKGROUND_REMOVER_FILL_COLOR_BLUE_NUMBER)
	register_ui_component('background_remover_fill_color_alpha_number', BACKGROUND_REMOVER_FILL_COLOR_ALPHA_NUMBER)
	register_ui_component('background_remover_despill_color_red_number', BACKGROUND_REMOVER_DESPILL_COLOR_RED_NUMBER)
	register_ui_component('background_remover_despill_color_green_number', BACKGROUND_REMOVER_DESPILL_COLOR_GREEN_NUMBER)
	register_ui_component('background_remover_despill_color_blue_number', BACKGROUND_REMOVER_DESPILL_COLOR_BLUE_NUMBER)
	register_ui_component('background_remover_despill_color_alpha_number', BACKGROUND_REMOVER_DESPILL_COLOR_ALPHA_NUMBER)
	register_model_dropdown('background_remover_model_dropdown', BACKGROUND_REMOVER_MODEL_DROPDOWN, model_dropdown_update)


def listen() -> None:
	ready_state = gradio.State(False)
	change_event = BACKGROUND_REMOVER_MODEL_DROPDOWN.change(update_background_remover_model, inputs = BACKGROUND_REMOVER_MODEL_DROPDOWN, outputs = BACKGROUND_REMOVER_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')
	prepare_event = change_event.then(prepare_background_remover_model, outputs = [ BACKGROUND_REMOVER_MODEL_DROPDOWN, ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('background_remover_model_dropdown', prepare_event, ready_state)
	background_remover_fill_color_inputs = [ BACKGROUND_REMOVER_FILL_COLOR_RED_NUMBER, BACKGROUND_REMOVER_FILL_COLOR_GREEN_NUMBER, BACKGROUND_REMOVER_FILL_COLOR_BLUE_NUMBER, BACKGROUND_REMOVER_FILL_COLOR_ALPHA_NUMBER ]
	background_remover_despill_color_inputs = [ BACKGROUND_REMOVER_DESPILL_COLOR_RED_NUMBER, BACKGROUND_REMOVER_DESPILL_COLOR_GREEN_NUMBER, BACKGROUND_REMOVER_DESPILL_COLOR_BLUE_NUMBER, BACKGROUND_REMOVER_DESPILL_COLOR_ALPHA_NUMBER ]

	for background_remover_fill_color_input in background_remover_fill_color_inputs:
		background_remover_fill_color_input.change(update_background_remover_fill_color, inputs = background_remover_fill_color_inputs)

	for background_remover_despill_color_input in background_remover_despill_color_inputs:
		background_remover_despill_color_input.change(update_background_remover_despill_color, inputs = background_remover_despill_color_inputs)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ BACKGROUND_REMOVER_MODEL_DROPDOWN, BACKGROUND_REMOVER_FILL_COLOR_WRAPPER, BACKGROUND_REMOVER_DESPILL_COLOR_WRAPPER ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Tuple[Any, Any, Any]:
	processors = coerce_ui_processors(processors)
	visibility = mount_visibility('background_remover' in processors)
	return model_dropdown_update(visible = visibility), gradio.update(visible = visibility), gradio.update(visible = visibility)


def update_background_remover_model(background_remover_model : BackgroundRemoverModel) -> gradio.Dropdown:
	background_remover_module = load_processor_module('background_remover')
	begin_model_switch(background_remover_module, 'background_remover_model', background_remover_model, background_remover_choices.background_remover_models)
	return model_dropdown_update()


def prepare_background_remover_model() -> Tuple[Any, bool]:
	background_remover_module = load_processor_module('background_remover')
	expected_model = state_manager.get_item('background_remover_model')

	if finish_model_prepare(background_remover_module, 'background_remover_model', expected_model):
		return model_dropdown_update(), True
	return gradio.skip(), False


def update_background_remover_fill_color(red : int, green : int, blue : int, alpha : int) -> None:
	red = sanitize_int_range(red, background_remover_choices.background_remover_color_range)
	green = sanitize_int_range(green, background_remover_choices.background_remover_color_range)
	blue = sanitize_int_range(blue, background_remover_choices.background_remover_color_range)
	alpha = sanitize_int_range(alpha, background_remover_choices.background_remover_color_range)
	state_manager.set_item('background_remover_fill_color', (red, green, blue, alpha))


def update_background_remover_despill_color(red : int, green : int, blue : int, alpha : int) -> None:
	red = sanitize_int_range(red, background_remover_choices.background_remover_color_range)
	green = sanitize_int_range(green, background_remover_choices.background_remover_color_range)
	blue = sanitize_int_range(blue, background_remover_choices.background_remover_color_range)
	alpha = sanitize_int_range(alpha, background_remover_choices.background_remover_color_range)
	state_manager.set_item('background_remover_despill_color', (red, green, blue, alpha))
