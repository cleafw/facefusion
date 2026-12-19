from typing import Any, List, Optional, Tuple

import gradio

import facefusion.choices
from facefusion import face_landmarker, state_manager, translator
from facefusion.common_helper import calculate_float_step
from facefusion.model_availability import register_model_dropdown, register_model_prepare_event
from facefusion.types import FaceLandmarkerModel, Score
from facefusion.uis.core import register_ui_component
from facefusion.uis.ui_helper import begin_model_switch, finish_model_prepare, fixed_dropdown, model_dropdown_choices

FACE_LANDMARKER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
FACE_LANDMARKER_SCORE_SLIDER : Optional[gradio.Slider] = None


def _choices() -> List[Tuple[str, str]]:
	return model_dropdown_choices(facefusion.choices.face_landmarker_models, face_landmarker)


def model_dropdown_update() -> gradio.Dropdown:
	return fixed_dropdown(choices = _choices(), value = state_manager.get_item('face_landmarker_model'))


def render() -> None:
	global FACE_LANDMARKER_MODEL_DROPDOWN
	global FACE_LANDMARKER_SCORE_SLIDER

	FACE_LANDMARKER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.face_landmarker_model_dropdown'),
		info = translator.get('uis.face_landmarker_model_info'),
		choices = _choices(),
		value = state_manager.get_item('face_landmarker_model')
	)
	FACE_LANDMARKER_SCORE_SLIDER = gradio.Slider(
		label = translator.get('uis.face_landmarker_score_slider'),
		value = state_manager.get_item('face_landmarker_score'),
		step = calculate_float_step(facefusion.choices.face_landmarker_score_range),
		minimum = facefusion.choices.face_landmarker_score_range[0],
		maximum = facefusion.choices.face_landmarker_score_range[-1]
	)
	register_ui_component('face_landmarker_model_dropdown', FACE_LANDMARKER_MODEL_DROPDOWN)
	register_ui_component('face_landmarker_score_slider', FACE_LANDMARKER_SCORE_SLIDER)
	register_model_dropdown('face_landmarker_model_dropdown', FACE_LANDMARKER_MODEL_DROPDOWN, model_dropdown_update)


def listen() -> None:
	ready_state = gradio.State(False)
	change_event = FACE_LANDMARKER_MODEL_DROPDOWN.change(update_face_landmarker_model, inputs = FACE_LANDMARKER_MODEL_DROPDOWN, outputs = FACE_LANDMARKER_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')
	prepare_event = change_event.then(prepare_face_landmarker_model, outputs = [ FACE_LANDMARKER_MODEL_DROPDOWN, ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('face_landmarker_model_dropdown', prepare_event, ready_state)
	FACE_LANDMARKER_SCORE_SLIDER.release(update_face_landmarker_score, inputs = FACE_LANDMARKER_SCORE_SLIDER)


def update_face_landmarker_model(face_landmarker_model : FaceLandmarkerModel) -> gradio.Dropdown:
	begin_model_switch(face_landmarker, 'face_landmarker_model', face_landmarker_model, facefusion.choices.face_landmarker_models)
	return model_dropdown_update()


def prepare_face_landmarker_model() -> Tuple[Any, bool]:
	expected_model = state_manager.get_item('face_landmarker_model')

	if finish_model_prepare(face_landmarker, 'face_landmarker_model', expected_model):
		return model_dropdown_update(), True
	return gradio.skip(), False


def update_face_landmarker_score(face_landmarker_score : Score) -> None:
	state_manager.set_item('face_landmarker_score', face_landmarker_score)
