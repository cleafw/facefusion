from typing import Optional

import gradio

import facefusion.choices
from facefusion import state_manager, translator
from facefusion.types import WorkflowStrategy
from facefusion.uis.ui_helper import fixed_dropdown, labeled_choices

WORKFLOW_STRATEGY_DROPDOWN : Optional[gradio.Dropdown] = None


def render() -> None:
	global WORKFLOW_STRATEGY_DROPDOWN

	WORKFLOW_STRATEGY_DROPDOWN = fixed_dropdown(
		label = translator.get('uis.workflow_strategy_dropdown'),
		info = translator.get('uis.workflow_strategy_info'),
		choices = labeled_choices(facefusion.choices.workflow_strategies, 'uis.workflow_strategy_labels'),
		value = state_manager.get_item('workflow_strategy')
	)


def listen() -> None:
	WORKFLOW_STRATEGY_DROPDOWN.change(update_workflow_strategy, inputs = WORKFLOW_STRATEGY_DROPDOWN)


def update_workflow_strategy(workflow_strategy : WorkflowStrategy) -> None:
	state_manager.set_item('workflow_strategy', workflow_strategy)
