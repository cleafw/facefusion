from typing import Any, List, Optional, Tuple

import gradio

import facefusion.choices
from facefusion import face_masker, state_manager, translator
from facefusion.common_helper import calculate_float_step, calculate_int_step
from facefusion.model_availability import register_model_dropdown, register_model_prepare_event
from facefusion.sanitizer import sanitize_int_range
from facefusion.types import FaceMaskArea, FaceMaskRegion, FaceMaskType, FaceOccluderModel, FaceParserModel
from facefusion.uis.core import register_ui_component
from facefusion.uis.ui_helper import begin_model_switch, finish_model_prepare, fixed_dropdown, model_dropdown_choices

FACE_OCCLUDER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
FACE_PARSER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
FACE_MASK_TYPES_CHECKBOX_GROUP : Optional[gradio.CheckboxGroup] = None
FACE_MASK_AREAS_CHECKBOX_GROUP : Optional[gradio.CheckboxGroup] = None
FACE_MASK_REGIONS_CHECKBOX_GROUP : Optional[gradio.CheckboxGroup] = None
FACE_MASK_BOX_WRAPPER : Optional[gradio.Group] = None
FACE_MASK_BLUR_SLIDER : Optional[gradio.Slider] = None
FACE_MASK_PADDING_TOP_SLIDER : Optional[gradio.Slider] = None
FACE_MASK_PADDING_RIGHT_SLIDER : Optional[gradio.Slider] = None
FACE_MASK_PADDING_BOTTOM_SLIDER : Optional[gradio.Slider] = None
FACE_MASK_PADDING_LEFT_SLIDER : Optional[gradio.Slider] = None


def _occluder_choices() -> List[Tuple[str, str]]:
	return model_dropdown_choices(facefusion.choices.face_occluder_models, face_masker, model_group = 'face_occluder')


def _parser_choices() -> List[Tuple[str, str]]:
	return model_dropdown_choices(facefusion.choices.face_parser_models, face_masker, model_group = 'face_parser')


def occluder_dropdown_update() -> gradio.Dropdown:
	return fixed_dropdown(choices = _occluder_choices(), value = state_manager.get_item('face_occluder_model'))


def parser_dropdown_update() -> gradio.Dropdown:
	return fixed_dropdown(choices = _parser_choices(), value = state_manager.get_item('face_parser_model'))


def render() -> None:
	global FACE_OCCLUDER_MODEL_DROPDOWN
	global FACE_PARSER_MODEL_DROPDOWN
	global FACE_MASK_TYPES_CHECKBOX_GROUP
	global FACE_MASK_AREAS_CHECKBOX_GROUP
	global FACE_MASK_REGIONS_CHECKBOX_GROUP
	global FACE_MASK_BOX_WRAPPER
	global FACE_MASK_BLUR_SLIDER
	global FACE_MASK_PADDING_TOP_SLIDER
	global FACE_MASK_PADDING_RIGHT_SLIDER
	global FACE_MASK_PADDING_BOTTOM_SLIDER
	global FACE_MASK_PADDING_LEFT_SLIDER

	has_box_mask = 'box' in state_manager.get_item('face_mask_types')
	has_region_mask = 'region' in state_manager.get_item('face_mask_types')
	has_area_mask = 'area' in state_manager.get_item('face_mask_types')
	with gradio.Row():
		FACE_OCCLUDER_MODEL_DROPDOWN = fixed_dropdown(
			label = translator.get('uis.face_occluder_model_dropdown'),
			choices = _occluder_choices(),
			value = state_manager.get_item('face_occluder_model')
		)
		FACE_PARSER_MODEL_DROPDOWN = fixed_dropdown(
			label = translator.get('uis.face_parser_model_dropdown'),
			choices = _parser_choices(),
			value = state_manager.get_item('face_parser_model')
		)
	FACE_MASK_TYPES_CHECKBOX_GROUP = gradio.CheckboxGroup(
		label = translator.get('uis.face_mask_types_checkbox_group'),
		info = translator.get('uis.face_mask_types_info'),
		choices = facefusion.choices.face_mask_types,
		value = state_manager.get_item('face_mask_types')
	)
	FACE_MASK_AREAS_CHECKBOX_GROUP = gradio.CheckboxGroup(
		label = translator.get('uis.face_mask_areas_checkbox_group'),
		choices = facefusion.choices.face_mask_areas,
		value = state_manager.get_item('face_mask_areas'),
		visible = has_area_mask
	)
	FACE_MASK_REGIONS_CHECKBOX_GROUP = gradio.CheckboxGroup(
		label = translator.get('uis.face_mask_regions_checkbox_group'),
		choices = facefusion.choices.face_mask_regions,
		value = state_manager.get_item('face_mask_regions'),
		visible = has_region_mask
	)
	FACE_MASK_BLUR_SLIDER = gradio.Slider(
		label = translator.get('uis.face_mask_blur_slider'),
		step = calculate_float_step(facefusion.choices.face_mask_blur_range),
		minimum = facefusion.choices.face_mask_blur_range[0],
		maximum = facefusion.choices.face_mask_blur_range[-1],
		value = state_manager.get_item('face_mask_blur'),
		visible = has_box_mask
	)
	with gradio.Group(visible = has_box_mask) as FACE_MASK_BOX_WRAPPER:
		with gradio.Row():
			FACE_MASK_PADDING_TOP_SLIDER = gradio.Slider(
				label = translator.get('uis.face_mask_padding_top_slider'),
				step = calculate_int_step(facefusion.choices.face_mask_padding_range),
				minimum = facefusion.choices.face_mask_padding_range[0],
				maximum = facefusion.choices.face_mask_padding_range[-1],
				value = state_manager.get_item('face_mask_padding')[0]
			)
			FACE_MASK_PADDING_RIGHT_SLIDER = gradio.Slider(
				label = translator.get('uis.face_mask_padding_right_slider'),
				step = calculate_int_step(facefusion.choices.face_mask_padding_range),
				minimum = facefusion.choices.face_mask_padding_range[0],
				maximum = facefusion.choices.face_mask_padding_range[-1],
				value = state_manager.get_item('face_mask_padding')[1]
			)
		with gradio.Row():
			FACE_MASK_PADDING_BOTTOM_SLIDER = gradio.Slider(
				label = translator.get('uis.face_mask_padding_bottom_slider'),
				step = calculate_int_step(facefusion.choices.face_mask_padding_range),
				minimum = facefusion.choices.face_mask_padding_range[0],
				maximum = facefusion.choices.face_mask_padding_range[-1],
				value = state_manager.get_item('face_mask_padding')[2]
			)
			FACE_MASK_PADDING_LEFT_SLIDER = gradio.Slider(
				label = translator.get('uis.face_mask_padding_left_slider'),
				step = calculate_int_step(facefusion.choices.face_mask_padding_range),
				minimum = facefusion.choices.face_mask_padding_range[0],
				maximum = facefusion.choices.face_mask_padding_range[-1],
				value = state_manager.get_item('face_mask_padding')[3]
			)
	register_ui_component('face_occluder_model_dropdown', FACE_OCCLUDER_MODEL_DROPDOWN)
	register_ui_component('face_parser_model_dropdown', FACE_PARSER_MODEL_DROPDOWN)
	register_ui_component('face_mask_types_checkbox_group', FACE_MASK_TYPES_CHECKBOX_GROUP)
	register_ui_component('face_mask_areas_checkbox_group', FACE_MASK_AREAS_CHECKBOX_GROUP)
	register_ui_component('face_mask_regions_checkbox_group', FACE_MASK_REGIONS_CHECKBOX_GROUP)
	register_ui_component('face_mask_blur_slider', FACE_MASK_BLUR_SLIDER)
	register_ui_component('face_mask_padding_top_slider', FACE_MASK_PADDING_TOP_SLIDER)
	register_ui_component('face_mask_padding_right_slider', FACE_MASK_PADDING_RIGHT_SLIDER)
	register_ui_component('face_mask_padding_bottom_slider', FACE_MASK_PADDING_BOTTOM_SLIDER)
	register_ui_component('face_mask_padding_left_slider', FACE_MASK_PADDING_LEFT_SLIDER)
	register_model_dropdown('face_occluder_model_dropdown', FACE_OCCLUDER_MODEL_DROPDOWN, occluder_dropdown_update)
	register_model_dropdown('face_parser_model_dropdown', FACE_PARSER_MODEL_DROPDOWN, parser_dropdown_update)


def listen() -> None:
	occluder_ready_state = gradio.State(False)
	occluder_change = FACE_OCCLUDER_MODEL_DROPDOWN.change(update_face_occluder_model, inputs = FACE_OCCLUDER_MODEL_DROPDOWN, outputs = FACE_OCCLUDER_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')
	occluder_prepare = occluder_change.then(prepare_face_occluder_model, outputs = [ FACE_OCCLUDER_MODEL_DROPDOWN, occluder_ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('face_occluder_model_dropdown', occluder_prepare, occluder_ready_state)

	parser_ready_state = gradio.State(False)
	parser_change = FACE_PARSER_MODEL_DROPDOWN.change(update_face_parser_model, inputs = FACE_PARSER_MODEL_DROPDOWN, outputs = FACE_PARSER_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')
	parser_prepare = parser_change.then(prepare_face_parser_model, outputs = [ FACE_PARSER_MODEL_DROPDOWN, parser_ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('face_parser_model_dropdown', parser_prepare, parser_ready_state)

	FACE_MASK_TYPES_CHECKBOX_GROUP.change(update_face_mask_types, inputs = FACE_MASK_TYPES_CHECKBOX_GROUP, outputs = [ FACE_MASK_TYPES_CHECKBOX_GROUP, FACE_MASK_AREAS_CHECKBOX_GROUP, FACE_MASK_REGIONS_CHECKBOX_GROUP, FACE_MASK_BLUR_SLIDER, FACE_MASK_BOX_WRAPPER ])
	FACE_MASK_AREAS_CHECKBOX_GROUP.change(update_face_mask_areas, inputs = FACE_MASK_AREAS_CHECKBOX_GROUP, outputs = FACE_MASK_AREAS_CHECKBOX_GROUP)
	FACE_MASK_REGIONS_CHECKBOX_GROUP.change(update_face_mask_regions, inputs = FACE_MASK_REGIONS_CHECKBOX_GROUP, outputs = FACE_MASK_REGIONS_CHECKBOX_GROUP)
	FACE_MASK_BLUR_SLIDER.release(update_face_mask_blur, inputs = FACE_MASK_BLUR_SLIDER)

	face_mask_padding_sliders = [ FACE_MASK_PADDING_TOP_SLIDER, FACE_MASK_PADDING_RIGHT_SLIDER, FACE_MASK_PADDING_BOTTOM_SLIDER, FACE_MASK_PADDING_LEFT_SLIDER ]
	for face_mask_padding_slider in face_mask_padding_sliders:
		face_mask_padding_slider.release(update_face_mask_padding, inputs = face_mask_padding_sliders)


def update_face_occluder_model(face_occluder_model : FaceOccluderModel) -> gradio.Dropdown:
	begin_model_switch(face_masker, 'face_occluder_model', face_occluder_model, facefusion.choices.face_occluder_models, model_group = 'face_occluder')
	return occluder_dropdown_update()


def prepare_face_occluder_model() -> Tuple[Any, bool]:
	expected_model = state_manager.get_item('face_occluder_model')

	if finish_model_prepare(face_masker, 'face_occluder_model', expected_model):
		return occluder_dropdown_update(), True
	return gradio.skip(), False


def update_face_parser_model(face_parser_model : FaceParserModel) -> gradio.Dropdown:
	begin_model_switch(face_masker, 'face_parser_model', face_parser_model, facefusion.choices.face_parser_models, model_group = 'face_parser')
	return parser_dropdown_update()


def prepare_face_parser_model() -> Tuple[Any, bool]:
	expected_model = state_manager.get_item('face_parser_model')

	if finish_model_prepare(face_masker, 'face_parser_model', expected_model):
		return parser_dropdown_update(), True
	return gradio.skip(), False


def update_face_mask_types(face_mask_types : List[FaceMaskType]) -> Tuple[gradio.CheckboxGroup, gradio.CheckboxGroup, gradio.CheckboxGroup, gradio.Slider, gradio.Group]:
	face_mask_types = face_mask_types or facefusion.choices.face_mask_types
	state_manager.set_item('face_mask_types', face_mask_types)
	has_box_mask = 'box' in face_mask_types
	has_area_mask = 'area' in face_mask_types
	has_region_mask = 'region' in face_mask_types
	return gradio.CheckboxGroup(value = state_manager.get_item('face_mask_types')), gradio.CheckboxGroup(visible = has_area_mask), gradio.CheckboxGroup(visible = has_region_mask), gradio.Slider(visible = has_box_mask), gradio.Group(visible = has_box_mask)


def update_face_mask_areas(face_mask_areas : List[FaceMaskArea]) -> gradio.CheckboxGroup:
	face_mask_areas = face_mask_areas or facefusion.choices.face_mask_areas
	state_manager.set_item('face_mask_areas', face_mask_areas)
	return gradio.CheckboxGroup(value = state_manager.get_item('face_mask_areas'))


def update_face_mask_regions(face_mask_regions : List[FaceMaskRegion]) -> gradio.CheckboxGroup:
	face_mask_regions = face_mask_regions or facefusion.choices.face_mask_regions
	state_manager.set_item('face_mask_regions', face_mask_regions)
	return gradio.CheckboxGroup(value = state_manager.get_item('face_mask_regions'))


def update_face_mask_blur(face_mask_blur : float) -> None:
	state_manager.set_item('face_mask_blur', face_mask_blur)


def update_face_mask_padding(face_mask_padding_top : float, face_mask_padding_right : float, face_mask_padding_bottom : float, face_mask_padding_left : float) -> None:
	face_mask_padding_top = sanitize_int_range(int(face_mask_padding_top), facefusion.choices.face_mask_padding_range)
	face_mask_padding_right = sanitize_int_range(int(face_mask_padding_right), facefusion.choices.face_mask_padding_range)
	face_mask_padding_bottom = sanitize_int_range(int(face_mask_padding_bottom), facefusion.choices.face_mask_padding_range)
	face_mask_padding_left = sanitize_int_range(int(face_mask_padding_left), facefusion.choices.face_mask_padding_range)
	state_manager.set_item('face_mask_padding', (face_mask_padding_top, face_mask_padding_right, face_mask_padding_bottom, face_mask_padding_left))
