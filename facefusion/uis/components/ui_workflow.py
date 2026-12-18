from typing import List, Optional

import gradio

import facefusion
from facefusion import state_manager, translator
from facefusion.uis.core import register_ui_component
from facefusion.uis.ui_helper import labeled_choices

UI_WORKFLOW_DROPDOWN : Optional[gradio.Radio] = None


def render() -> None:
	global UI_WORKFLOW_DROPDOWN

	UI_WORKFLOW_DROPDOWN = gradio.Radio(
		label = translator.get('uis.ui_workflow'),
		info = translator.get('uis.ui_workflow_info'),
		choices = labeled_choices(facefusion.choices.ui_workflows, 'uis.ui_workflow_labels'),
		value = state_manager.get_item('ui_workflow'),
		elem_classes = [ 'shell-workflow-radio' ],
		min_width = 0
	)
	register_ui_component('ui_workflow_dropdown', UI_WORKFLOW_DROPDOWN)


def mode_classes(mode : str, active : bool) -> List[str]:
	classes = [ 'shell-job-mode', 'shell-job-mode-' + mode ]

	if not active:
		classes.append('is-inactive')

	return classes
