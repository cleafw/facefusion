from typing import List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_float_step, get_first
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.face_swapper import choices as face_swapper_choices
from facefusion.processors.modules.face_swapper.types import FaceSwapperModel, FaceSwapperWeight
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import fixed_dropdown

FACE_SWAPPER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
FACE_SWAPPER_MODEL_MARKDOWN : Optional[gradio.Markdown] = None
FACE_SWAPPER_PIXEL_BOOST_DROPDOWN : Optional[gradio.Dropdown] = None
FACE_SWAPPER_WEIGHT_SLIDER : Optional[gradio.Slider] = None
FACE_SWAPPER_MODULE = 'facefusion.processors.modules.face_swapper'


def render() -> None:
	global FACE_SWAPPER_MODEL_DROPDOWN
	global FACE_SWAPPER_MODEL_MARKDOWN
	global FACE_SWAPPER_PIXEL_BOOST_DROPDOWN
	global FACE_SWAPPER_WEIGHT_SLIDER

	has_face_swapper = 'face_swapper' in state_manager.get_item('processors')
	face_swapper_model = state_manager.get_item('face_swapper_model')
	FACE_SWAPPER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', FACE_SWAPPER_MODULE),
		info = translator.get('uis.model_dropdown_info', FACE_SWAPPER_MODULE),
		choices = face_swapper_choices.face_swapper_models,
		value = face_swapper_model,
		visible = has_face_swapper
	)
	FACE_SWAPPER_MODEL_MARKDOWN = gradio.Markdown(
		value = resolve_model_help(face_swapper_model),
		visible = has_face_swapper,
		elem_classes = 'model-help'
	)
	FACE_SWAPPER_PIXEL_BOOST_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.pixel_boost_dropdown', FACE_SWAPPER_MODULE),
		info = translator.get('uis.pixel_boost_dropdown_info', FACE_SWAPPER_MODULE),
		choices = face_swapper_choices.face_swapper_set.get(face_swapper_model),
		value = state_manager.get_item('face_swapper_pixel_boost'),
		visible = has_face_swapper
	)
	FACE_SWAPPER_WEIGHT_SLIDER = gradio.Slider(
		label = translator.get('uis.weight_slider', FACE_SWAPPER_MODULE),
		info = translator.get('uis.weight_slider_info', FACE_SWAPPER_MODULE),
		value = state_manager.get_item('face_swapper_weight'),
		minimum = face_swapper_choices.face_swapper_weight_range[0],
		maximum = face_swapper_choices.face_swapper_weight_range[-1],
		step = calculate_float_step(face_swapper_choices.face_swapper_weight_range),
		visible = has_face_swapper and has_face_swapper_weight()
	)
	register_ui_component('face_swapper_model_dropdown', FACE_SWAPPER_MODEL_DROPDOWN)
	register_ui_component('face_swapper_pixel_boost_dropdown', FACE_SWAPPER_PIXEL_BOOST_DROPDOWN)
	register_ui_component('face_swapper_weight_slider', FACE_SWAPPER_WEIGHT_SLIDER)


def listen() -> None:
	FACE_SWAPPER_MODEL_DROPDOWN.change(update_face_swapper_model, inputs = FACE_SWAPPER_MODEL_DROPDOWN, outputs = [ FACE_SWAPPER_MODEL_DROPDOWN, FACE_SWAPPER_PIXEL_BOOST_DROPDOWN, FACE_SWAPPER_WEIGHT_SLIDER, FACE_SWAPPER_MODEL_MARKDOWN ], show_progress = 'hidden')
	FACE_SWAPPER_PIXEL_BOOST_DROPDOWN.change(update_face_swapper_pixel_boost, inputs = FACE_SWAPPER_PIXEL_BOOST_DROPDOWN)
	FACE_SWAPPER_WEIGHT_SLIDER.change(update_face_swapper_weight, inputs = FACE_SWAPPER_WEIGHT_SLIDER)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ FACE_SWAPPER_MODEL_DROPDOWN, FACE_SWAPPER_PIXEL_BOOST_DROPDOWN, FACE_SWAPPER_WEIGHT_SLIDER, FACE_SWAPPER_MODEL_MARKDOWN ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Tuple[dict, dict, dict, dict]:
	processors = coerce_ui_processors(processors)
	has_face_swapper = 'face_swapper' in processors
	visibility = mount_visibility(has_face_swapper)
	return gradio.update(visible = visibility), gradio.update(visible = visibility), gradio.update(visible = mount_visibility(has_face_swapper and has_face_swapper_weight())), gradio.update(value = resolve_model_help(state_manager.get_item('face_swapper_model')), visible = visibility)


def update_face_swapper_model(face_swapper_model : FaceSwapperModel) -> Tuple[gradio.Dropdown, gradio.Dropdown, gradio.Slider, gradio.Markdown]:
	face_swapper_module = load_processor_module('face_swapper')
	face_swapper_module.clear_inference_pool()
	state_manager.set_item('face_swapper_model', face_swapper_model)
	model_help = gradio.Markdown(value = resolve_model_help(face_swapper_model), visible = True)

	if face_swapper_module.pre_check():
		face_swapper_pixel_boost_dropdown_choices = face_swapper_choices.face_swapper_set.get(state_manager.get_item('face_swapper_model'))
		state_manager.set_item('face_swapper_pixel_boost', get_first(face_swapper_pixel_boost_dropdown_choices))
		return fixed_dropdown(value = state_manager.get_item('face_swapper_model')), fixed_dropdown(value = state_manager.get_item('face_swapper_pixel_boost'), choices = face_swapper_pixel_boost_dropdown_choices), gradio.Slider(visible = has_face_swapper_weight()), model_help
	return fixed_dropdown(), fixed_dropdown(), gradio.Slider(), model_help


def update_face_swapper_pixel_boost(face_swapper_pixel_boost : str) -> None:
	state_manager.set_item('face_swapper_pixel_boost', face_swapper_pixel_boost)


def update_face_swapper_weight(face_swapper_weight : FaceSwapperWeight) -> None:
	state_manager.set_item('face_swapper_weight', face_swapper_weight)


def resolve_model_help(face_swapper_model : Optional[str]) -> str:
	if face_swapper_model:
		model_help = translator.get('help.models.' + face_swapper_model, FACE_SWAPPER_MODULE)
		if model_help:
			return model_help
	return translator.get('help.model', FACE_SWAPPER_MODULE) or ''


def has_face_swapper_weight() -> bool:
	return state_manager.get_item('face_swapper_model') in [ 'alphaface_256', 'ghost_1_256', 'ghost_2_256', 'ghost_3_256', 'hififace_unofficial_256', 'hyperswap_1a_256', 'hyperswap_1b_256', 'hyperswap_1c_256', 'inswapper_128', 'inswapper_128_fp16', 'simswap_256', 'simswap_unofficial_512' ]
