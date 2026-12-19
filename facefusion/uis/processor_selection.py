from typing import List, Optional

from facefusion import state_manager
from facefusion.filesystem import get_file_name, resolve_file_paths
from facefusion.uis.components.shell_nav import read_ui_view
from facefusion.uis.components.workspace_tabs import get_active_tab


def available_processor_ids() -> List[str]:
	return [ get_file_name(file_path) for file_path in resolve_file_paths('facefusion/processors/modules') ]


def mount_visibility(shown : bool):
	# visible=False unmounts the control and Gradio then emits an empty change.
	return True if shown else 'hidden'


def can_clear_processors() -> bool:
	return read_ui_view() == 'workspace' and get_active_tab() == 'process'


def coerce_ui_processors(processors : Optional[List[str]]) -> List[str]:
	available = set(available_processor_ids())
	selected = _clean(processors, available)

	# A hidden tab or view can submit an empty checkbox list when another
	# control reads the group. That is not the user clearing steps.
	if not selected and not can_clear_processors():
		stored = _clean(state_manager.get_item('processors') or [], available)
		if stored:
			return stored

	return selected


def _clean(processors : Optional[List[str]], available : set) -> List[str]:
	selected = []

	for processor in processors or []:
		if processor in available and processor not in selected:
			selected.append(processor)

	return selected
