from typing import Any, List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_float_step
from facefusion.model_availability import register_model_dropdown, register_model_prepare_event
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.face_editor import choices as face_editor_choices
from facefusion.processors.modules.face_editor.types import FaceEditorModel
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import begin_model_switch, finish_model_prepare, fixed_dropdown, model_dropdown_choices

FACE_EDITOR_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
FACE_EDITOR_EYEBROW_DIRECTION_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_EYE_GAZE_HORIZONTAL_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_EYE_GAZE_VERTICAL_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_EYE_OPEN_RATIO_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_LIP_OPEN_RATIO_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_MOUTH_GRIM_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_MOUTH_POUT_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_MOUTH_PURSE_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_MOUTH_SMILE_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_MOUTH_POSITION_HORIZONTAL_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_MOUTH_POSITION_VERTICAL_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_HEAD_PITCH_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_HEAD_YAW_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_HEAD_ROLL_SLIDER : Optional[gradio.Slider] = None
FACE_EDITOR_MODULE = 'facefusion.processors.modules.face_editor'


def _choices() -> List[Tuple[str, str]]:
	return model_dropdown_choices(face_editor_choices.face_editor_models, load_processor_module('face_editor'), locale_module = FACE_EDITOR_MODULE)


def model_dropdown_update(visible : Optional[Any] = None) -> gradio.Dropdown:
	dropdown_options : dict =\
	{
		'choices': _choices(),
		'value': state_manager.get_item('face_editor_model')
	}
	if visible is not None:
		dropdown_options['visible'] = visible
	return fixed_dropdown(**dropdown_options)


def render() -> None:
	global FACE_EDITOR_MODEL_DROPDOWN
	global FACE_EDITOR_EYEBROW_DIRECTION_SLIDER
	global FACE_EDITOR_EYE_GAZE_HORIZONTAL_SLIDER
	global FACE_EDITOR_EYE_GAZE_VERTICAL_SLIDER
	global FACE_EDITOR_EYE_OPEN_RATIO_SLIDER
	global FACE_EDITOR_LIP_OPEN_RATIO_SLIDER
	global FACE_EDITOR_MOUTH_GRIM_SLIDER
	global FACE_EDITOR_MOUTH_POUT_SLIDER
	global FACE_EDITOR_MOUTH_PURSE_SLIDER
	global FACE_EDITOR_MOUTH_SMILE_SLIDER
	global FACE_EDITOR_MOUTH_POSITION_HORIZONTAL_SLIDER
	global FACE_EDITOR_MOUTH_POSITION_VERTICAL_SLIDER
	global FACE_EDITOR_HEAD_PITCH_SLIDER
	global FACE_EDITOR_HEAD_YAW_SLIDER
	global FACE_EDITOR_HEAD_ROLL_SLIDER

	has_face_editor = 'face_editor' in state_manager.get_item('processors')
	FACE_EDITOR_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', FACE_EDITOR_MODULE),
		info = translator.get('uis.model_dropdown_info', FACE_EDITOR_MODULE),
		choices = _choices(),
		value = state_manager.get_item('face_editor_model'),
		visible = has_face_editor
	)
	FACE_EDITOR_EYEBROW_DIRECTION_SLIDER = gradio.Slider(
		label = translator.get('uis.eyebrow_direction_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_eyebrow_direction'),
		step = calculate_float_step(face_editor_choices.face_editor_eyebrow_direction_range),
		minimum = face_editor_choices.face_editor_eyebrow_direction_range[0],
		maximum = face_editor_choices.face_editor_eyebrow_direction_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_EYE_GAZE_HORIZONTAL_SLIDER = gradio.Slider(
		label = translator.get('uis.eye_gaze_horizontal_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_eye_gaze_horizontal'),
		step = calculate_float_step(face_editor_choices.face_editor_eye_gaze_horizontal_range),
		minimum = face_editor_choices.face_editor_eye_gaze_horizontal_range[0],
		maximum = face_editor_choices.face_editor_eye_gaze_horizontal_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_EYE_GAZE_VERTICAL_SLIDER = gradio.Slider(
		label = translator.get('uis.eye_gaze_vertical_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_eye_gaze_vertical'),
		step = calculate_float_step(face_editor_choices.face_editor_eye_gaze_vertical_range),
		minimum = face_editor_choices.face_editor_eye_gaze_vertical_range[0],
		maximum = face_editor_choices.face_editor_eye_gaze_vertical_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_EYE_OPEN_RATIO_SLIDER = gradio.Slider(
		label = translator.get('uis.eye_open_ratio_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_eye_open_ratio'),
		step = calculate_float_step(face_editor_choices.face_editor_eye_open_ratio_range),
		minimum = face_editor_choices.face_editor_eye_open_ratio_range[0],
		maximum = face_editor_choices.face_editor_eye_open_ratio_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_LIP_OPEN_RATIO_SLIDER = gradio.Slider(
		label = translator.get('uis.lip_open_ratio_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_lip_open_ratio'),
		step = calculate_float_step(face_editor_choices.face_editor_lip_open_ratio_range),
		minimum = face_editor_choices.face_editor_lip_open_ratio_range[0],
		maximum = face_editor_choices.face_editor_lip_open_ratio_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_MOUTH_GRIM_SLIDER = gradio.Slider(
		label = translator.get('uis.mouth_grim_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_mouth_grim'),
		step = calculate_float_step(face_editor_choices.face_editor_mouth_grim_range),
		minimum = face_editor_choices.face_editor_mouth_grim_range[0],
		maximum = face_editor_choices.face_editor_mouth_grim_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_MOUTH_POUT_SLIDER = gradio.Slider(
		label = translator.get('uis.mouth_pout_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_mouth_pout'),
		step = calculate_float_step(face_editor_choices.face_editor_mouth_pout_range),
		minimum = face_editor_choices.face_editor_mouth_pout_range[0],
		maximum = face_editor_choices.face_editor_mouth_pout_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_MOUTH_PURSE_SLIDER = gradio.Slider(
		label = translator.get('uis.mouth_purse_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_mouth_purse'),
		step = calculate_float_step(face_editor_choices.face_editor_mouth_purse_range),
		minimum = face_editor_choices.face_editor_mouth_purse_range[0],
		maximum = face_editor_choices.face_editor_mouth_purse_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_MOUTH_SMILE_SLIDER = gradio.Slider(
		label = translator.get('uis.mouth_smile_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_mouth_smile'),
		step = calculate_float_step(face_editor_choices.face_editor_mouth_smile_range),
		minimum = face_editor_choices.face_editor_mouth_smile_range[0],
		maximum = face_editor_choices.face_editor_mouth_smile_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_MOUTH_POSITION_HORIZONTAL_SLIDER = gradio.Slider(
		label = translator.get('uis.mouth_position_horizontal_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_mouth_position_horizontal'),
		step = calculate_float_step(face_editor_choices.face_editor_mouth_position_horizontal_range),
		minimum = face_editor_choices.face_editor_mouth_position_horizontal_range[0],
		maximum = face_editor_choices.face_editor_mouth_position_horizontal_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_MOUTH_POSITION_VERTICAL_SLIDER = gradio.Slider(
		label = translator.get('uis.mouth_position_vertical_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_mouth_position_vertical'),
		step = calculate_float_step(face_editor_choices.face_editor_mouth_position_vertical_range),
		minimum = face_editor_choices.face_editor_mouth_position_vertical_range[0],
		maximum = face_editor_choices.face_editor_mouth_position_vertical_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_HEAD_PITCH_SLIDER = gradio.Slider(
		label = translator.get('uis.head_pitch_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_head_pitch'),
		step = calculate_float_step(face_editor_choices.face_editor_head_pitch_range),
		minimum = face_editor_choices.face_editor_head_pitch_range[0],
		maximum = face_editor_choices.face_editor_head_pitch_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_HEAD_YAW_SLIDER = gradio.Slider(
		label = translator.get('uis.head_yaw_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_head_yaw'),
		step = calculate_float_step(face_editor_choices.face_editor_head_yaw_range),
		minimum = face_editor_choices.face_editor_head_yaw_range[0],
		maximum = face_editor_choices.face_editor_head_yaw_range[-1],
		visible = has_face_editor
	)
	FACE_EDITOR_HEAD_ROLL_SLIDER = gradio.Slider(
		label = translator.get('uis.head_roll_slider', FACE_EDITOR_MODULE),
		value = state_manager.get_item('face_editor_head_roll'),
		step = calculate_float_step(face_editor_choices.face_editor_head_roll_range),
		minimum = face_editor_choices.face_editor_head_roll_range[0],
		maximum = face_editor_choices.face_editor_head_roll_range[-1],
		visible = has_face_editor
	)
	register_ui_component('face_editor_model_dropdown', FACE_EDITOR_MODEL_DROPDOWN)
	register_ui_component('face_editor_eyebrow_direction_slider', FACE_EDITOR_EYEBROW_DIRECTION_SLIDER)
	register_ui_component('face_editor_eye_gaze_horizontal_slider', FACE_EDITOR_EYE_GAZE_HORIZONTAL_SLIDER)
	register_ui_component('face_editor_eye_gaze_vertical_slider', FACE_EDITOR_EYE_GAZE_VERTICAL_SLIDER)
	register_ui_component('face_editor_eye_open_ratio_slider', FACE_EDITOR_EYE_OPEN_RATIO_SLIDER)
	register_ui_component('face_editor_lip_open_ratio_slider', FACE_EDITOR_LIP_OPEN_RATIO_SLIDER)
	register_ui_component('face_editor_mouth_grim_slider', FACE_EDITOR_MOUTH_GRIM_SLIDER)
	register_ui_component('face_editor_mouth_pout_slider', FACE_EDITOR_MOUTH_POUT_SLIDER)
	register_ui_component('face_editor_mouth_purse_slider', FACE_EDITOR_MOUTH_PURSE_SLIDER)
	register_ui_component('face_editor_mouth_smile_slider', FACE_EDITOR_MOUTH_SMILE_SLIDER)
	register_ui_component('face_editor_mouth_position_horizontal_slider', FACE_EDITOR_MOUTH_POSITION_HORIZONTAL_SLIDER)
	register_ui_component('face_editor_mouth_position_vertical_slider', FACE_EDITOR_MOUTH_POSITION_VERTICAL_SLIDER)
	register_ui_component('face_editor_head_pitch_slider', FACE_EDITOR_HEAD_PITCH_SLIDER)
	register_ui_component('face_editor_head_yaw_slider', FACE_EDITOR_HEAD_YAW_SLIDER)
	register_ui_component('face_editor_head_roll_slider', FACE_EDITOR_HEAD_ROLL_SLIDER)
	register_model_dropdown('face_editor_model_dropdown', FACE_EDITOR_MODEL_DROPDOWN, model_dropdown_update)


def listen() -> None:
	ready_state = gradio.State(False)
	change_event = FACE_EDITOR_MODEL_DROPDOWN.change(update_face_editor_model, inputs = FACE_EDITOR_MODEL_DROPDOWN, outputs = FACE_EDITOR_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')
	prepare_event = change_event.then(prepare_face_editor_model, outputs = [ FACE_EDITOR_MODEL_DROPDOWN, ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('face_editor_model_dropdown', prepare_event, ready_state)
	FACE_EDITOR_EYEBROW_DIRECTION_SLIDER.release(update_face_editor_eyebrow_direction, inputs = FACE_EDITOR_EYEBROW_DIRECTION_SLIDER)
	FACE_EDITOR_EYE_GAZE_HORIZONTAL_SLIDER.release(update_face_editor_eye_gaze_horizontal, inputs = FACE_EDITOR_EYE_GAZE_HORIZONTAL_SLIDER)
	FACE_EDITOR_EYE_GAZE_VERTICAL_SLIDER.release(update_face_editor_eye_gaze_vertical, inputs = FACE_EDITOR_EYE_GAZE_VERTICAL_SLIDER)
	FACE_EDITOR_EYE_OPEN_RATIO_SLIDER.release(update_face_editor_eye_open_ratio, inputs = FACE_EDITOR_EYE_OPEN_RATIO_SLIDER)
	FACE_EDITOR_LIP_OPEN_RATIO_SLIDER.release(update_face_editor_lip_open_ratio, inputs = FACE_EDITOR_LIP_OPEN_RATIO_SLIDER)
	FACE_EDITOR_MOUTH_GRIM_SLIDER.release(update_face_editor_mouth_grim, inputs = FACE_EDITOR_MOUTH_GRIM_SLIDER)
	FACE_EDITOR_MOUTH_POUT_SLIDER.release(update_face_editor_mouth_pout, inputs = FACE_EDITOR_MOUTH_POUT_SLIDER)
	FACE_EDITOR_MOUTH_PURSE_SLIDER.release(update_face_editor_mouth_purse, inputs = FACE_EDITOR_MOUTH_PURSE_SLIDER)
	FACE_EDITOR_MOUTH_SMILE_SLIDER.release(update_face_editor_mouth_smile, inputs = FACE_EDITOR_MOUTH_SMILE_SLIDER)
	FACE_EDITOR_MOUTH_POSITION_HORIZONTAL_SLIDER.release(update_face_editor_mouth_position_horizontal, inputs = FACE_EDITOR_MOUTH_POSITION_HORIZONTAL_SLIDER)
	FACE_EDITOR_MOUTH_POSITION_VERTICAL_SLIDER.release(update_face_editor_mouth_position_vertical, inputs = FACE_EDITOR_MOUTH_POSITION_VERTICAL_SLIDER)
	FACE_EDITOR_HEAD_PITCH_SLIDER.release(update_face_editor_head_pitch, inputs = FACE_EDITOR_HEAD_PITCH_SLIDER)
	FACE_EDITOR_HEAD_YAW_SLIDER.release(update_face_editor_head_yaw, inputs = FACE_EDITOR_HEAD_YAW_SLIDER)
	FACE_EDITOR_HEAD_ROLL_SLIDER.release(update_face_editor_head_roll, inputs = FACE_EDITOR_HEAD_ROLL_SLIDER)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ FACE_EDITOR_MODEL_DROPDOWN, FACE_EDITOR_EYEBROW_DIRECTION_SLIDER, FACE_EDITOR_EYE_GAZE_HORIZONTAL_SLIDER, FACE_EDITOR_EYE_GAZE_VERTICAL_SLIDER, FACE_EDITOR_EYE_OPEN_RATIO_SLIDER, FACE_EDITOR_LIP_OPEN_RATIO_SLIDER, FACE_EDITOR_MOUTH_GRIM_SLIDER, FACE_EDITOR_MOUTH_POUT_SLIDER, FACE_EDITOR_MOUTH_PURSE_SLIDER, FACE_EDITOR_MOUTH_SMILE_SLIDER, FACE_EDITOR_MOUTH_POSITION_HORIZONTAL_SLIDER, FACE_EDITOR_MOUTH_POSITION_VERTICAL_SLIDER, FACE_EDITOR_HEAD_PITCH_SLIDER, FACE_EDITOR_HEAD_YAW_SLIDER, FACE_EDITOR_HEAD_ROLL_SLIDER ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> tuple:
	processors = coerce_ui_processors(processors)
	visibility = mount_visibility('face_editor' in processors)
	return (model_dropdown_update(visible = visibility),) + tuple(gradio.update(visible = visibility) for _index in range(14))


def update_face_editor_model(face_editor_model : FaceEditorModel) -> gradio.Dropdown:
	face_editor_module = load_processor_module('face_editor')
	begin_model_switch(face_editor_module, 'face_editor_model', face_editor_model, face_editor_choices.face_editor_models)
	return model_dropdown_update()


def prepare_face_editor_model() -> Tuple[Any, bool]:
	face_editor_module = load_processor_module('face_editor')
	expected_model = state_manager.get_item('face_editor_model')

	if finish_model_prepare(face_editor_module, 'face_editor_model', expected_model):
		return model_dropdown_update(), True
	return gradio.skip(), False


def update_face_editor_eyebrow_direction(face_editor_eyebrow_direction : float) -> None:
	state_manager.set_item('face_editor_eyebrow_direction', face_editor_eyebrow_direction)


def update_face_editor_eye_gaze_horizontal(face_editor_eye_gaze_horizontal : float) -> None:
	state_manager.set_item('face_editor_eye_gaze_horizontal', face_editor_eye_gaze_horizontal)


def update_face_editor_eye_gaze_vertical(face_editor_eye_gaze_vertical : float) -> None:
	state_manager.set_item('face_editor_eye_gaze_vertical', face_editor_eye_gaze_vertical)


def update_face_editor_eye_open_ratio(face_editor_eye_open_ratio : float) -> None:
	state_manager.set_item('face_editor_eye_open_ratio', face_editor_eye_open_ratio)


def update_face_editor_lip_open_ratio(face_editor_lip_open_ratio : float) -> None:
	state_manager.set_item('face_editor_lip_open_ratio', face_editor_lip_open_ratio)


def update_face_editor_mouth_grim(face_editor_mouth_grim : float) -> None:
	state_manager.set_item('face_editor_mouth_grim', face_editor_mouth_grim)


def update_face_editor_mouth_pout(face_editor_mouth_pout : float) -> None:
	state_manager.set_item('face_editor_mouth_pout', face_editor_mouth_pout)


def update_face_editor_mouth_purse(face_editor_mouth_purse : float) -> None:
	state_manager.set_item('face_editor_mouth_purse', face_editor_mouth_purse)


def update_face_editor_mouth_smile(face_editor_mouth_smile : float) -> None:
	state_manager.set_item('face_editor_mouth_smile', face_editor_mouth_smile)


def update_face_editor_mouth_position_horizontal(face_editor_mouth_position_horizontal : float) -> None:
	state_manager.set_item('face_editor_mouth_position_horizontal', face_editor_mouth_position_horizontal)


def update_face_editor_mouth_position_vertical(face_editor_mouth_position_vertical : float) -> None:
	state_manager.set_item('face_editor_mouth_position_vertical', face_editor_mouth_position_vertical)


def update_face_editor_head_pitch(face_editor_head_pitch : float) -> None:
	state_manager.set_item('face_editor_head_pitch', face_editor_head_pitch)


def update_face_editor_head_yaw(face_editor_head_yaw : float) -> None:
	state_manager.set_item('face_editor_head_yaw', face_editor_head_yaw)


def update_face_editor_head_roll(face_editor_head_roll : float) -> None:
	state_manager.set_item('face_editor_head_roll', face_editor_head_roll)
