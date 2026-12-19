import hashlib
import os
from types import ModuleType
from typing import List, Optional, Sequence, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.download import cancel_active_downloads, current_download_generation, download_generation_scope, is_download_cancelled
from facefusion.download_status import start_file
from facefusion.filesystem import get_file_extension, is_image, is_video
from facefusion.model_availability import build_model_choices, first_missing_file_name, is_model_available, resolve_model_value


def labeled_choices(values : Sequence[str], notation_prefix : str) -> List[Tuple[str, str]]:
	choices = []

	for value in values:
		label = translator.get(notation_prefix + '.' + value)
		choices.append((label or value, value))

	return choices


def noted_model_choices(values : Sequence[str], module_name : str, model_module : Optional[ModuleType] = None) -> List[Tuple[str, str]]:
	if model_module is not None:
		return build_model_choices(values, model_module, locale_module = module_name)

	choices = []

	for value in values:
		note = translator.get('help.model_notes.' + value, module_name)
		if note and translator.get_language() == 'zh':
			label = value + '（' + note + '）'
		elif note:
			label = value + ' (' + note + ')'
		else:
			label = value
		choices.append((label, value))

	return choices


def model_dropdown_choices(values : Sequence[str], model_module : ModuleType, locale_module : Optional[str] = None, model_group : Optional[str] = None) -> List[Tuple[str, str]]:
	return build_model_choices(values, model_module, locale_module = locale_module, model_group = model_group)


def begin_model_switch(model_module : ModuleType, state_key : str, raw_value : Optional[str], valid_models : Sequence[str], model_group : Optional[str] = None) -> str:
	model_name = resolve_model_value(raw_value, valid_models, state_key)
	cancel_active_downloads()

	try:
		from facefusion.uis.components import preview
		preview.invalidate_preview()
	except Exception:
		pass

	if hasattr(model_module, 'clear_inference_pool'):
		model_module.clear_inference_pool()

	state_manager.set_item(state_key, model_name)

	if not is_model_available(model_module, model_name, model_group):
		missing_file_name = first_missing_file_name(model_module, model_name, model_group) or str(model_name)
		start_file(missing_file_name, generation = current_download_generation())

	return model_name


def finish_model_prepare(model_module : ModuleType, state_key : str, expected_model : Optional[str] = None) -> bool:
	target_model = expected_model if expected_model is not None else state_manager.get_item(state_key)
	generation = current_download_generation()

	if state_manager.get_item(state_key) != target_model:
		return False

	with download_generation_scope(generation):
		ready = bool(model_module.pre_check())

	if not ready or is_download_cancelled(generation) or state_manager.get_item(state_key) != target_model:
		return False

	return True


def fixed_dropdown(**kwargs) -> gradio.Dropdown:
	kwargs['allow_custom_value'] = False
	kwargs['filterable'] = False
	return gradio.Dropdown(**kwargs)


def convert_int_none(value : int) -> Optional[int]:
	if value == 'none':
		return None
	return value


def convert_str_none(value : str) -> Optional[str]:
	if value == 'none':
		return None
	return value


def suggest_output_path(output_directory_path : str, target_path : str) -> Optional[str]:
	if is_image(target_path) or is_video(target_path):
		output_file_name = hashlib.sha1(str(state_manager.get_state()).encode()).hexdigest()[:8]
		target_file_extension = get_file_extension(target_path)
		return os.path.join(output_directory_path, output_file_name + target_file_extension)
	return None
