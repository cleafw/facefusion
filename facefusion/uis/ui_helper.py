import hashlib
import os
from typing import List, Optional, Sequence, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.filesystem import get_file_extension, is_image, is_video


def labeled_choices(values : Sequence[str], notation_prefix : str) -> List[Tuple[str, str]]:
	choices = []

	for value in values:
		label = translator.get(notation_prefix + '.' + value)
		choices.append((label or value, value))

	return choices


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
