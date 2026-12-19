from typing import Optional, Tuple

import gradio

import facefusion.choices
from facefusion import state_manager, translator
from facefusion.filesystem import is_video
from facefusion.types import TempFrameFormat
from facefusion.uis.core import get_ui_component
from facefusion.uis.ui_helper import fixed_dropdown

TEMP_FRAME_EMPTY_HINT : Optional[gradio.Markdown] = None
TEMP_FRAME_FORMAT_DROPDOWN : Optional[gradio.Dropdown] = None


def render() -> None:
	global TEMP_FRAME_EMPTY_HINT
	global TEMP_FRAME_FORMAT_DROPDOWN

	has_video = is_video(state_manager.get_item('target_path'))
	TEMP_FRAME_EMPTY_HINT = gradio.Markdown(
		value = translator.get('uis.temp_frame_empty_hint'),
		visible = not has_video,
		elem_classes = [ 'shell-hint' ]
	)
	TEMP_FRAME_FORMAT_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.temp_frame_format_dropdown'),
		info = translator.get('uis.temp_frame_format_info'),
		choices = facefusion.choices.temp_frame_formats,
		value = state_manager.get_item('temp_frame_format'),
		visible = has_video
	)


def listen() -> None:
	TEMP_FRAME_FORMAT_DROPDOWN.change(update_temp_frame_format, inputs = TEMP_FRAME_FORMAT_DROPDOWN)

	target_video = get_ui_component('target_video')
	if target_video:
		for method in [ 'change', 'clear' ]:
			getattr(target_video, method)(remote_update, outputs = [ TEMP_FRAME_EMPTY_HINT, TEMP_FRAME_FORMAT_DROPDOWN ])


def remote_update() -> Tuple[gradio.Markdown, gradio.Dropdown]:
	if is_video(state_manager.get_item('target_path')):
		return gradio.Markdown(visible = False), fixed_dropdown(visible = True)
	return gradio.Markdown(visible = True), fixed_dropdown(visible = False)


def update_temp_frame_format(temp_frame_format : TempFrameFormat) -> None:
	state_manager.set_item('temp_frame_format', temp_frame_format)

