from typing import Optional

import gradio

import facefusion
from facefusion import state_manager, translator
from facefusion.uis.core import register_ui_component
from facefusion.uis.ui_helper import labeled_choices

UI_WORKFLOW_DROPDOWN : Optional[gradio.Dropdown] = None


def render() -> None:
	global UI_WORKFLOW_DROPDOWN

	UI_WORKFLOW_DROPDOWN = gradio.Dropdown(
		label = translator.get('uis.ui_workflow'),
		info = translator.get('uis.ui_workflow_info'),
		choices = labeled_choices(facefusion.choices.ui_workflows, 'uis.ui_workflow_labels'),
		value = state_manager.get_item('ui_workflow'),
		interactive = True
	)
	register_ui_component('ui_workflow_dropdown', UI_WORKFLOW_DROPDOWN)
