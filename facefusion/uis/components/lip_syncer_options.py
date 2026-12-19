from typing import Any, List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_float_step
from facefusion.model_availability import register_model_dropdown, register_model_prepare_event
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.lip_syncer import choices as lip_syncer_choices
from facefusion.processors.modules.lip_syncer.types import LipSyncerModel, LipSyncerWeight
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import begin_model_switch, finish_model_prepare, fixed_dropdown, model_dropdown_choices

LIP_SYNCER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
LIP_SYNCER_WEIGHT_SLIDER : Optional[gradio.Slider] = None
LIP_SYNCER_MODULE = 'facefusion.processors.modules.lip_syncer'


def _choices() -> List[Tuple[str, str]]:
	return model_dropdown_choices(lip_syncer_choices.lip_syncer_models, load_processor_module('lip_syncer'), locale_module = LIP_SYNCER_MODULE)


def model_dropdown_update(visible : Optional[Any] = None) -> gradio.Dropdown:
	dropdown_options : dict =\
	{
		'choices': _choices(),
		'value': state_manager.get_item('lip_syncer_model')
	}
	if visible is not None:
		dropdown_options['visible'] = visible
	return fixed_dropdown(**dropdown_options)


def render() -> None:
	global LIP_SYNCER_MODEL_DROPDOWN
	global LIP_SYNCER_WEIGHT_SLIDER

	has_lip_syncer = 'lip_syncer' in state_manager.get_item('processors')
	LIP_SYNCER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', LIP_SYNCER_MODULE),
		info = translator.get('uis.model_dropdown_info', LIP_SYNCER_MODULE),
		choices = _choices(),
		value = state_manager.get_item('lip_syncer_model'),
		visible = has_lip_syncer
	)
	LIP_SYNCER_WEIGHT_SLIDER = gradio.Slider(
		label = translator.get('uis.weight_slider', LIP_SYNCER_MODULE),
		info = translator.get('uis.weight_slider_info', LIP_SYNCER_MODULE),
		value = state_manager.get_item('lip_syncer_weight'),
		step = calculate_float_step(lip_syncer_choices.lip_syncer_weight_range),
		minimum = lip_syncer_choices.lip_syncer_weight_range[0],
		maximum = lip_syncer_choices.lip_syncer_weight_range[-1],
		visible = has_lip_syncer
	)
	register_ui_component('lip_syncer_model_dropdown', LIP_SYNCER_MODEL_DROPDOWN)
	register_ui_component('lip_syncer_weight_slider', LIP_SYNCER_WEIGHT_SLIDER)
	register_model_dropdown('lip_syncer_model_dropdown', LIP_SYNCER_MODEL_DROPDOWN, model_dropdown_update)


def listen() -> None:
	ready_state = gradio.State(False)
	change_event = LIP_SYNCER_MODEL_DROPDOWN.change(update_lip_syncer_model, inputs = LIP_SYNCER_MODEL_DROPDOWN, outputs = LIP_SYNCER_MODEL_DROPDOWN, queue = False, show_progress = 'hidden')
	prepare_event = change_event.then(prepare_lip_syncer_model, outputs = [ LIP_SYNCER_MODEL_DROPDOWN, ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('lip_syncer_model_dropdown', prepare_event, ready_state)
	LIP_SYNCER_WEIGHT_SLIDER.release(update_lip_syncer_weight, inputs = LIP_SYNCER_WEIGHT_SLIDER)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ LIP_SYNCER_MODEL_DROPDOWN, LIP_SYNCER_WEIGHT_SLIDER ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Tuple[Any, Any]:
	processors = coerce_ui_processors(processors)
	visibility = mount_visibility('lip_syncer' in processors)
	return model_dropdown_update(visible = visibility), gradio.update(visible = visibility)


def update_lip_syncer_model(lip_syncer_model : LipSyncerModel) -> gradio.Dropdown:
	lip_syncer_module = load_processor_module('lip_syncer')
	begin_model_switch(lip_syncer_module, 'lip_syncer_model', lip_syncer_model, lip_syncer_choices.lip_syncer_models)
	return model_dropdown_update()


def prepare_lip_syncer_model() -> Tuple[Any, bool]:
	lip_syncer_module = load_processor_module('lip_syncer')
	expected_model = state_manager.get_item('lip_syncer_model')

	if finish_model_prepare(lip_syncer_module, 'lip_syncer_model', expected_model):
		return model_dropdown_update(), True
	return gradio.skip(), False


def update_lip_syncer_weight(lip_syncer_weight : LipSyncerWeight) -> None:
	state_manager.set_item('lip_syncer_weight', lip_syncer_weight)
