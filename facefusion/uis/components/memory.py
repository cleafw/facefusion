from typing import Optional

import gradio

import facefusion.choices
from facefusion import state_manager, translator
from facefusion.types import VideoMemoryStrategy
from facefusion.uis.ui_helper import fixed_dropdown, labeled_choices

VIDEO_MEMORY_STRATEGY_DROPDOWN : Optional[gradio.Dropdown] = None


def render() -> None:
	global VIDEO_MEMORY_STRATEGY_DROPDOWN

	VIDEO_MEMORY_STRATEGY_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.video_memory_strategy_dropdown'),
		info = translator.get('uis.video_memory_strategy_info'),
		choices = labeled_choices(facefusion.choices.video_memory_strategies, 'uis.video_memory_strategy_labels'),
		value = state_manager.get_item('video_memory_strategy')
	)


def listen() -> None:
	VIDEO_MEMORY_STRATEGY_DROPDOWN.change(update_video_memory_strategy, inputs = VIDEO_MEMORY_STRATEGY_DROPDOWN)


def update_video_memory_strategy(video_memory_strategy : VideoMemoryStrategy) -> None:
	state_manager.set_item('video_memory_strategy', video_memory_strategy)
