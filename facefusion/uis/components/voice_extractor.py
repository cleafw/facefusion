from typing import Any, List, Optional, Tuple

import gradio

import facefusion.choices
from facefusion import state_manager, translator, voice_extractor
from facefusion.filesystem import is_video
from facefusion.model_availability import register_model_dropdown, register_model_prepare_event
from facefusion.types import VoiceExtractorModel
from facefusion.uis.core import get_ui_component, get_ui_components, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import begin_model_switch, finish_model_prepare, fixed_dropdown, model_dropdown_choices

VOICE_EXTRACTOR_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None


def _choices() -> List[Tuple[str, str]]:
	return model_dropdown_choices(facefusion.choices.voice_extractor_models, voice_extractor)


def model_dropdown_update(visible : Optional[Any] = None) -> gradio.Dropdown:
	dropdown_options : dict =\
	{
		'choices': _choices(),
		'value': state_manager.get_item('voice_extractor_model')
	}
	if visible is not None:
		dropdown_options['visible'] = visible
	return fixed_dropdown(**dropdown_options)


def render() -> None:
	global VOICE_EXTRACTOR_MODEL_DROPDOWN

	has_lip_syncer = 'lip_syncer' in state_manager.get_item('processors')
	VOICE_EXTRACTOR_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.voice_extractor_model_dropdown'),
		info = translator.get('uis.voice_extractor_model_info'),
		choices = _choices(),
		value = state_manager.get_item('voice_extractor_model'),
		visible = is_video(state_manager.get_item('target_path')) and has_lip_syncer
	)
	register_ui_component('voice_extractor_model_dropdown', VOICE_EXTRACTOR_MODEL_DROPDOWN)
	register_model_dropdown('voice_extractor_model_dropdown', VOICE_EXTRACTOR_MODEL_DROPDOWN, model_dropdown_update)


def listen() -> None:
	ready_state = gradio.State(False)
	change_event = VOICE_EXTRACTOR_MODEL_DROPDOWN.change(update_voice_extractor_model, inputs = VOICE_EXTRACTOR_MODEL_DROPDOWN, outputs = VOICE_EXTRACTOR_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')
	prepare_event = change_event.then(prepare_voice_extractor_model, outputs = [ VOICE_EXTRACTOR_MODEL_DROPDOWN, ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('voice_extractor_model_dropdown', prepare_event, ready_state)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = VOICE_EXTRACTOR_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')

		for ui_component in get_ui_components(
		[
			'target_image',
			'target_video'
		]):
			for method in [ 'change', 'clear' ]:
				getattr(ui_component, method)(remote_update, inputs = processors_checkbox_group, outputs = VOICE_EXTRACTOR_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Any:
	processors = coerce_ui_processors(processors)
	has_lip_syncer = 'lip_syncer' in processors
	return model_dropdown_update(visible = mount_visibility(is_video(state_manager.get_item('target_path')) and has_lip_syncer))


def update_voice_extractor_model(voice_extractor_model : VoiceExtractorModel) -> gradio.Dropdown:
	begin_model_switch(voice_extractor, 'voice_extractor_model', voice_extractor_model, facefusion.choices.voice_extractor_models)
	return model_dropdown_update()


def prepare_voice_extractor_model() -> Tuple[Any, bool]:
	expected_model = state_manager.get_item('voice_extractor_model')

	if finish_model_prepare(voice_extractor, 'voice_extractor_model', expected_model):
		return model_dropdown_update(), True
	return gradio.skip(), False
