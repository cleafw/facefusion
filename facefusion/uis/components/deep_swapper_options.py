from typing import Any, List, Optional, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.common_helper import calculate_int_step
from facefusion.model_availability import register_model_dropdown, register_model_prepare_event, resolve_model_value
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.deep_swapper import choices as deep_swapper_choices
from facefusion.processors.modules.deep_swapper.model_help import install_locale_entries, markdown_help
from facefusion.processors.modules.deep_swapper.types import DeepSwapperModel
from facefusion.uis.core import get_ui_component, register_ui_component
from facefusion.uis.processor_selection import coerce_ui_processors, mount_visibility
from facefusion.uis.ui_helper import begin_model_switch, finish_model_prepare, fixed_dropdown, model_dropdown_choices

DEEP_SWAPPER_MODEL_DROPDOWN : Optional[gradio.Dropdown] = None
DEEP_SWAPPER_MODEL_MARKDOWN : Optional[gradio.Markdown] = None
DEEP_SWAPPER_MORPH_SLIDER : Optional[gradio.Slider] = None
DEEP_SWAPPER_MODULE = 'facefusion.processors.modules.deep_swapper'


def _choices() -> List[Tuple[str, str]]:
	install_locale_entries()
	return model_dropdown_choices(deep_swapper_choices.deep_swapper_models, load_processor_module('deep_swapper'), locale_module = DEEP_SWAPPER_MODULE)


def model_dropdown_update(visible : Optional[Any] = None) -> gradio.Dropdown:
	dropdown_options : dict =\
	{
		'label': translator.get('uis.model_dropdown', DEEP_SWAPPER_MODULE),
		'info': translator.get('uis.model_dropdown_info', DEEP_SWAPPER_MODULE),
		'choices': _choices(),
		'value': state_manager.get_item('deep_swapper_model')
	}
	if visible is not None:
		dropdown_options['visible'] = visible
	return fixed_dropdown(**dropdown_options)


def render() -> None:
	global DEEP_SWAPPER_MODEL_DROPDOWN
	global DEEP_SWAPPER_MODEL_MARKDOWN
	global DEEP_SWAPPER_MORPH_SLIDER

	has_deep_swapper = 'deep_swapper' in state_manager.get_item('processors')
	deep_swapper_model = state_manager.get_item('deep_swapper_model')
	DEEP_SWAPPER_MODEL_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.model_dropdown', DEEP_SWAPPER_MODULE),
		info = translator.get('uis.model_dropdown_info', DEEP_SWAPPER_MODULE),
		choices = _choices(),
		value = deep_swapper_model,
		visible = mount_visibility(has_deep_swapper)
	)
	DEEP_SWAPPER_MODEL_MARKDOWN = gradio.Markdown(
		value = resolve_model_help(deep_swapper_model),
		visible = mount_visibility(has_deep_swapper),
		elem_classes = 'model-help'
	)
	DEEP_SWAPPER_MORPH_SLIDER = gradio.Slider(
		label = translator.get('uis.morph_slider', DEEP_SWAPPER_MODULE),
		info = translator.get('uis.morph_slider_info', DEEP_SWAPPER_MODULE),
		value = state_manager.get_item('deep_swapper_morph'),
		step = calculate_int_step(deep_swapper_choices.deep_swapper_morph_range),
		minimum = deep_swapper_choices.deep_swapper_morph_range[0],
		maximum = deep_swapper_choices.deep_swapper_morph_range[-1],
		visible = mount_visibility(has_deep_swapper and load_processor_module('deep_swapper').get_inference_pool() and load_processor_module('deep_swapper').has_morph_input())
	)
	register_ui_component('deep_swapper_model_dropdown', DEEP_SWAPPER_MODEL_DROPDOWN)
	register_ui_component('deep_swapper_morph_slider', DEEP_SWAPPER_MORPH_SLIDER)
	register_model_dropdown('deep_swapper_model_dropdown', DEEP_SWAPPER_MODEL_DROPDOWN, model_dropdown_update)


def listen() -> None:
	ready_state = gradio.State(False)
	change_event = DEEP_SWAPPER_MODEL_DROPDOWN.change(update_deep_swapper_model, inputs = DEEP_SWAPPER_MODEL_DROPDOWN, outputs = [ DEEP_SWAPPER_MODEL_DROPDOWN, DEEP_SWAPPER_MODEL_MARKDOWN ], queue = False, show_progress = 'hidden')
	prepare_event = change_event.then(prepare_deep_swapper_model, outputs = [ DEEP_SWAPPER_MODEL_DROPDOWN, DEEP_SWAPPER_MORPH_SLIDER, ready_state ], concurrency_limit = None, show_progress = 'hidden')
	register_model_prepare_event('deep_swapper_model_dropdown', prepare_event, ready_state)
	DEEP_SWAPPER_MORPH_SLIDER.release(update_deep_swapper_morph, inputs = DEEP_SWAPPER_MORPH_SLIDER)

	processors_checkbox_group = get_ui_component('processors_checkbox_group')
	if processors_checkbox_group:
		processors_checkbox_group.change(remote_update, inputs = processors_checkbox_group, outputs = [ DEEP_SWAPPER_MODEL_DROPDOWN, DEEP_SWAPPER_MORPH_SLIDER, DEEP_SWAPPER_MODEL_MARKDOWN ], queue = False, show_progress = 'hidden')


def remote_update(processors : List[str]) -> Tuple[Any, Any, Any]:
	processors = coerce_ui_processors(processors)
	has_deep_swapper = 'deep_swapper' in processors
	morph_shown = False
	if has_deep_swapper:
		deep_swapper_module = load_processor_module('deep_swapper')
		morph_shown = bool(deep_swapper_module.get_inference_pool() and deep_swapper_module.has_morph_input())
	visibility = mount_visibility(has_deep_swapper)
	return model_dropdown_update(visible = visibility), gradio.update(visible = mount_visibility(morph_shown)), gradio.update(value = resolve_model_help(state_manager.get_item('deep_swapper_model')), visible = visibility)


def update_deep_swapper_model(deep_swapper_model : DeepSwapperModel) -> Tuple[gradio.Dropdown, gradio.Markdown]:
	deep_swapper_module = load_processor_module('deep_swapper')
	deep_swapper_model = begin_model_switch(deep_swapper_module, 'deep_swapper_model', deep_swapper_model, deep_swapper_choices.deep_swapper_models)
	return model_dropdown_update(), gradio.Markdown(value = resolve_model_help(deep_swapper_model), visible = True, elem_classes = 'model-help')


def prepare_deep_swapper_model() -> Tuple[Any, Any, bool]:
	deep_swapper_module = load_processor_module('deep_swapper')
	expected_model = state_manager.get_item('deep_swapper_model')

	if finish_model_prepare(deep_swapper_module, 'deep_swapper_model', expected_model):
		return model_dropdown_update(), gradio.Slider(visible = mount_visibility(deep_swapper_module.has_morph_input())), True
	return gradio.skip(), gradio.skip(), False


def update_deep_swapper_morph(deep_swapper_morph : int) -> None:
	state_manager.set_item('deep_swapper_morph', deep_swapper_morph)


def resolve_deep_swapper_model(deep_swapper_model : Optional[str]) -> DeepSwapperModel:
	return resolve_model_value(deep_swapper_model, deep_swapper_choices.deep_swapper_models, 'deep_swapper_model')


def resolve_model_help(deep_swapper_model : Optional[str]) -> str:
	install_locale_entries()
	deep_swapper_model = resolve_deep_swapper_model(deep_swapper_model)
	if deep_swapper_model:
		model_help = translator.get('help.models.' + deep_swapper_model, DEEP_SWAPPER_MODULE)
		if model_help:
			return model_help
		return markdown_help(deep_swapper_model)
	return translator.get('help.model', DEEP_SWAPPER_MODULE) or ''
