from typing import List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_int_step
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.deep_swapper import choices as deep_swapper_choices
from facefusion.processors.modules.deep_swapper.types import DeepSwapperModel
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import fixed_dropdown

DEEP_SWAPPER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
DEEP_SWAPPER_MORPH_SLIDER : Optional[gradio.Slider] = None


def render() -> None:
	global DEEP_SWAPPER_MODEL_DROPDOWN
	global DEEP_SWAPPER_MORPH_SLIDER

	has_deep_swapper = 'deep_swapper' in state_manager.get_item('processors')
	DEEP_SWAPPER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', 'facefusion.processors.modules.deep_swapper'),
		info = translator.get('uis.model_dropdown_info', 'facefusion.processors.modules.deep_swapper'),
		choices = deep_swapper_choices.deep_swapper_models,
		value = state_manager.get_item('deep_swapper_model'),
		visible = has_deep_swapper
	)
	DEEP_SWAPPER_MORPH_SLIDER = gradio.Slider(
		label = translator.get('uis.morph_slider', 'facefusion.processors.modules.deep_swapper'),
		info = translator.get('uis.morph_slider_info', 'facefusion.processors.modules.deep_swapper'),
		value = state_manager.get_item('deep_swapper_morph'),
		step = calculate_int_step(deep_swapper_choices.deep_swapper_morph_range),
		minimum = deep_swapper_choices.deep_swapper_morph_range[0],
		maximum = deep_swapper_choices.deep_swapper_morph_range[-1],
		visible = has_deep_swapper and load_processor_module('deep_swapper').get_inference_pool() and load_processor_module('deep_swapper').has_morph_input()
	)
	register_ui_component('deep_swapper_model_dropdown', DEEP_SWAPPER_MODEL_DROPDOWN)
	register_ui_component('deep_swapper_morph_slider', DEEP_SWAPPER_MORPH_SLIDER)


def listen() -> None:
	DEEP_SWAPPER_MODEL_DROPDOWN.change(update_deep_swapper_model, inputs = DEEP_SWAPPER_MODEL_DROPDOWN, outputs = [ DEEP_SWAPPER_MODEL_DROPDOWN, DEEP_SWAPPER_MORPH_SLIDER ], show_progress = 'hidden')
	DEEP_SWAPPER_MORPH_SLIDER.release(update_deep_swapper_morph, inputs = DEEP_SWAPPER_MORPH_SLIDER)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ DEEP_SWAPPER_MODEL_DROPDOWN, DEEP_SWAPPER_MORPH_SLIDER ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Tuple[dict, dict]:
	processors = coerce_ui_processors(processors)
	has_deep_swapper = 'deep_swapper' in processors
	morph_shown = False
	if has_deep_swapper:
		deep_swapper_module = load_processor_module('deep_swapper')
		morph_shown = bool(deep_swapper_module.get_inference_pool() and deep_swapper_module.has_morph_input())
	return gradio.update(visible = mount_visibility(has_deep_swapper)), gradio.update(visible = mount_visibility(morph_shown))


def update_deep_swapper_model(deep_swapper_model : DeepSwapperModel) -> Tuple[gradio.Dropdown, gradio.Slider]:
	deep_swapper_module = load_processor_module('deep_swapper')
	deep_swapper_module.clear_inference_pool()
	state_manager.set_item('deep_swapper_model', deep_swapper_model)

	if deep_swapper_module.pre_check():
		return fixed_dropdown(value = state_manager.get_item('deep_swapper_model')), gradio.Slider(visible = deep_swapper_module.has_morph_input())
	return fixed_dropdown(), gradio.Slider()


def update_deep_swapper_morph(deep_swapper_morph : int) -> None:
	state_manager.set_item('deep_swapper_morph', deep_swapper_morph)
