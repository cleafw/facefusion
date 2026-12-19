from typing import Optional, Tuple

import gradio

from facefusion import logger, state_manager, translator
from facefusion.args import collect_step_args
from facefusion.filesystem import is_directory
from facefusion.jobs import job_manager
from facefusion.types import Args, UiWorkflow
from facefusion.uis.components.ui_workflow import mode_classes
from facefusion.uis.core import get_ui_component
from facefusion.uis.job_board import MANAGER_STATUSES, build_job_choices, build_step_choices, coerce_step, collect_job_entries, inactive_classes
from facefusion.uis.ui_helper import convert_str_none, suggest_output_path

JOB_MANAGER_WRAPPER : Optional[gradio.Column] = None
JOB_MANAGER_JOB_ID_TEXTBOX : Optional[gradio.Textbox] = None
JOB_MANAGER_CREATE_BUTTON : Optional[gradio.Button] = None
JOB_MANAGER_EMPTY : Optional[gradio.Markdown] = None
JOB_MANAGER_JOB_LIST : Optional[gradio.Radio] = None
JOB_MANAGER_STEP_LIST : Optional[gradio.Radio] = None
JOB_MANAGER_SUBMIT_BUTTON : Optional[gradio.Button] = None
JOB_MANAGER_DELETE_BUTTON : Optional[gradio.Button] = None
JOB_MANAGER_ADD_STEP_BUTTON : Optional[gradio.Button] = None
JOB_MANAGER_INSERT_STEP_BUTTON : Optional[gradio.Button] = None
JOB_MANAGER_REMIX_STEP_BUTTON : Optional[gradio.Button] = None
JOB_MANAGER_REMOVE_STEP_BUTTON : Optional[gradio.Button] = None


def render() -> None:
	global JOB_MANAGER_WRAPPER
	global JOB_MANAGER_JOB_ID_TEXTBOX
	global JOB_MANAGER_CREATE_BUTTON
	global JOB_MANAGER_EMPTY
	global JOB_MANAGER_JOB_LIST
	global JOB_MANAGER_STEP_LIST
	global JOB_MANAGER_SUBMIT_BUTTON
	global JOB_MANAGER_DELETE_BUTTON
	global JOB_MANAGER_ADD_STEP_BUTTON
	global JOB_MANAGER_INSERT_STEP_BUTTON
	global JOB_MANAGER_REMIX_STEP_BUTTON
	global JOB_MANAGER_REMOVE_STEP_BUTTON

	if job_manager.init_jobs(state_manager.get_item('jobs_path')):
		is_job_manager = state_manager.get_item('ui_workflow') == 'job_manager'
		view = describe(None, None)

		with gradio.Column(elem_classes = mode_classes('job_manager', is_job_manager)) as JOB_MANAGER_WRAPPER:
			gradio.Markdown(
				value = translator.get('uis.job_manager_hint'),
				elem_classes = [ 'shell-job-hint' ]
			)
			with gradio.Row(elem_classes = [ 'shell-job-create-row' ]):
				JOB_MANAGER_JOB_ID_TEXTBOX = gradio.Textbox(
					label = translator.get('uis.job_create_id'),
					max_lines = 1,
					interactive = True,
					scale = 3
				)
				JOB_MANAGER_CREATE_BUTTON = gradio.Button(
					value = translator.get('uis.job_manager_action_labels.job-create'),
					variant = 'primary',
					size = 'sm',
					scale = 1,
					min_width = 100
				)
			JOB_MANAGER_EMPTY = gradio.Markdown(
				value = translator.get('uis.job_list_empty_manager'),
				elem_classes = [ 'shell-job-empty' ],
				visible = not view['has_jobs']
			)
			JOB_MANAGER_JOB_LIST = gradio.Radio(
				label = translator.get('uis.job_list_label'),
				choices = view['choices'],
				value = view['value'],
				interactive = view['has_jobs'],
				elem_classes = inactive_classes([ 'shell-job-list' ], view['has_jobs']),
				min_width = 0
			)
			with gradio.Row(elem_classes = [ 'shell-job-actions' ]):
				JOB_MANAGER_SUBMIT_BUTTON = gradio.Button(
					value = translator.get('uis.job_manager_action_labels.job-submit'),
					variant = 'primary',
					size = 'sm',
					interactive = view['can_submit']
				)
				JOB_MANAGER_ADD_STEP_BUTTON = gradio.Button(
					value = translator.get('uis.job_manager_action_labels.job-add-step'),
					size = 'sm',
					interactive = view['can_add']
				)
				JOB_MANAGER_DELETE_BUTTON = gradio.Button(
					value = translator.get('uis.job_manager_action_labels.job-delete'),
					size = 'sm',
					interactive = view['can_delete']
				)
			JOB_MANAGER_STEP_LIST = gradio.Radio(
				label = translator.get('uis.job_step_list_label'),
				choices = view['step_choices'],
				value = view['step_value'],
				interactive = view['has_steps'],
				elem_classes = inactive_classes([ 'shell-job-list', 'shell-step-list' ], view['has_steps']),
				min_width = 0
			)
			with gradio.Row(elem_classes = [ 'shell-job-actions' ]):
				JOB_MANAGER_INSERT_STEP_BUTTON = gradio.Button(
					value = translator.get('uis.job_manager_action_labels.job-insert-step'),
					size = 'sm',
					interactive = view['can_edit_step']
				)
				JOB_MANAGER_REMIX_STEP_BUTTON = gradio.Button(
					value = translator.get('uis.job_manager_action_labels.job-remix-step'),
					size = 'sm',
					interactive = view['can_edit_step']
				)
				JOB_MANAGER_REMOVE_STEP_BUTTON = gradio.Button(
					value = translator.get('uis.job_manager_action_labels.job-remove-step'),
					size = 'sm',
					interactive = view['can_edit_step']
				)


def listen() -> None:
	if JOB_MANAGER_WRAPPER is None:
		return

	step_buttons = [ JOB_MANAGER_INSERT_STEP_BUTTON, JOB_MANAGER_REMIX_STEP_BUTTON, JOB_MANAGER_REMOVE_STEP_BUTTON ]
	action_buttons = [ JOB_MANAGER_SUBMIT_BUTTON, JOB_MANAGER_DELETE_BUTTON, JOB_MANAGER_ADD_STEP_BUTTON ] + step_buttons
	view_outputs = [ JOB_MANAGER_EMPTY, JOB_MANAGER_JOB_LIST, JOB_MANAGER_STEP_LIST ] + action_buttons

	JOB_MANAGER_JOB_LIST.change(sync_job, inputs = JOB_MANAGER_JOB_LIST, outputs = [ JOB_MANAGER_STEP_LIST ] + action_buttons, queue = False, show_progress = 'hidden')
	JOB_MANAGER_STEP_LIST.change(sync_step, inputs = [ JOB_MANAGER_JOB_LIST, JOB_MANAGER_STEP_LIST ], outputs = step_buttons, queue = False, show_progress = 'hidden')
	JOB_MANAGER_CREATE_BUTTON.click(create, inputs = JOB_MANAGER_JOB_ID_TEXTBOX, outputs = [ JOB_MANAGER_JOB_ID_TEXTBOX ] + view_outputs, show_progress = 'hidden')
	JOB_MANAGER_SUBMIT_BUTTON.click(submit, inputs = JOB_MANAGER_JOB_LIST, outputs = view_outputs, show_progress = 'hidden')
	JOB_MANAGER_DELETE_BUTTON.click(delete, inputs = JOB_MANAGER_JOB_LIST, outputs = view_outputs, show_progress = 'hidden')
	JOB_MANAGER_ADD_STEP_BUTTON.click(add_step, inputs = JOB_MANAGER_JOB_LIST, outputs = view_outputs, show_progress = 'hidden')
	JOB_MANAGER_INSERT_STEP_BUTTON.click(insert_step, inputs = [ JOB_MANAGER_JOB_LIST, JOB_MANAGER_STEP_LIST ], outputs = view_outputs, show_progress = 'hidden')
	JOB_MANAGER_REMIX_STEP_BUTTON.click(remix_step, inputs = [ JOB_MANAGER_JOB_LIST, JOB_MANAGER_STEP_LIST ], outputs = view_outputs, show_progress = 'hidden')
	JOB_MANAGER_REMOVE_STEP_BUTTON.click(remove_step, inputs = [ JOB_MANAGER_JOB_LIST, JOB_MANAGER_STEP_LIST ], outputs = view_outputs, show_progress = 'hidden')

	ui_workflow_dropdown = get_ui_component('ui_workflow_dropdown')
	if ui_workflow_dropdown:
		# Keep the panel mounted. visible=False unmounts inputs and Gradio then fires change with an empty input list.
		ui_workflow_dropdown.change(remote_update, inputs = ui_workflow_dropdown, outputs = [ JOB_MANAGER_WRAPPER ] + view_outputs, queue = False, show_progress = 'hidden')


def remote_update(ui_workflow : UiWorkflow) -> tuple:
	return (gradio.update(elem_classes = mode_classes('job_manager', ui_workflow == 'job_manager')),) + view_updates(None, None)


def describe(selected_id : Optional[str], selected_step : object) -> dict:
	entries = collect_job_entries(MANAGER_STATUSES)
	choices, value = build_job_choices(entries, convert_str_none(selected_id))
	status = None
	steps = 0

	for job_id, job_status, step_total in entries:
		if job_id == value:
			status = job_status
			steps = step_total
			break

	step_total = steps if status == 'drafted' else 0
	step_choices, step_value = build_step_choices(step_total, coerce_step(selected_step))

	return\
	{
		'choices': choices,
		'value': value,
		'has_jobs': bool(choices),
		'step_choices': step_choices,
		'step_value': step_value,
		'has_steps': bool(step_choices),
		'can_submit': status == 'drafted' and steps > 0,
		'can_delete': value is not None,
		'can_add': status == 'drafted',
		'can_edit_step': status == 'drafted' and step_value is not None
	}


def view_updates(selected_id : Optional[str], selected_step : object) -> Tuple[dict, dict, dict, dict, dict, dict, dict, dict, dict]:
	view = describe(selected_id, selected_step)

	return (
		gradio.update(visible = not view['has_jobs']),
		gradio.update(
			choices = view['choices'],
			value = view['value'],
			interactive = view['has_jobs'],
			elem_classes = inactive_classes([ 'shell-job-list' ], view['has_jobs'])
		),
		gradio.update(
			choices = view['step_choices'],
			value = view['step_value'],
			interactive = view['has_steps'],
			elem_classes = inactive_classes([ 'shell-job-list', 'shell-step-list' ], view['has_steps'])
		),
		gradio.update(interactive = view['can_submit']),
		gradio.update(interactive = view['can_delete']),
		gradio.update(interactive = view['can_add']),
		gradio.update(interactive = view['can_edit_step']),
		gradio.update(interactive = view['can_edit_step']),
		gradio.update(interactive = view['can_edit_step'])
	)


def sync_job(job_id : Optional[str]) -> tuple:
	return view_updates(job_id, None)[2:]


def sync_step(job_id : Optional[str], step_index : object) -> Tuple[dict, dict, dict]:
	view = describe(job_id, step_index)

	return (
		gradio.update(interactive = view['can_edit_step']),
		gradio.update(interactive = view['can_edit_step']),
		gradio.update(interactive = view['can_edit_step'])
	)


def create(created_job_id : Optional[str]) -> tuple:
	created_job_id = convert_str_none(created_job_id)
	if created_job_id:
		created_job_id = created_job_id.strip()

	if created_job_id and job_manager.create_job(created_job_id):
		logger.info(translator.get('job_created').format(job_id = created_job_id), __name__)
		return (gradio.update(value = ''),) + view_updates(created_job_id, None)

	logger.error(translator.get('job_not_created').format(job_id = created_job_id), __name__)
	return (gradio.update(),) + unchanged_view()


def submit(job_id : Optional[str]) -> tuple:
	job_id = convert_str_none(job_id)

	if job_id and job_manager.submit_job(job_id):
		logger.info(translator.get('job_submitted').format(job_id = job_id), __name__)
	else:
		logger.error(translator.get('job_not_submitted').format(job_id = job_id), __name__)

	return view_updates(job_id, None)


def delete(job_id : Optional[str]) -> tuple:
	job_id = convert_str_none(job_id)

	if job_id and job_manager.delete_job(job_id):
		logger.info(translator.get('job_deleted').format(job_id = job_id), __name__)
		return view_updates(None, None)

	logger.error(translator.get('job_not_deleted').format(job_id = job_id), __name__)
	return view_updates(job_id, None)


def add_step(job_id : Optional[str]) -> tuple:
	job_id = convert_str_none(job_id)
	step_args, output_path = capture_step_args()

	if job_id and job_manager.add_step(job_id, step_args):
		logger.info(translator.get('job_step_added').format(job_id = job_id), __name__)
	else:
		logger.error(translator.get('job_step_not_added').format(job_id = job_id), __name__)

	state_manager.set_item('output_path', output_path)
	return view_updates(job_id, None)


def insert_step(job_id : Optional[str], step_index : object) -> tuple:
	job_id = convert_str_none(job_id)
	step_index = coerce_step(step_index)
	step_args, output_path = capture_step_args()

	if job_id and step_index is not None and job_manager.has_step(job_id, step_index) and job_manager.insert_step(job_id, step_index, step_args):
		logger.info(translator.get('job_step_inserted').format(job_id = job_id, step_index = step_index), __name__)
	else:
		logger.error(translator.get('job_step_not_inserted').format(job_id = job_id, step_index = step_index), __name__)

	state_manager.set_item('output_path', output_path)
	return view_updates(job_id, step_index)


def remix_step(job_id : Optional[str], step_index : object) -> tuple:
	job_id = convert_str_none(job_id)
	step_index = coerce_step(step_index)
	step_args, output_path = capture_step_args()

	if job_id and step_index is not None and job_manager.has_step(job_id, step_index) and job_manager.remix_step(job_id, step_index, step_args):
		logger.info(translator.get('job_remix_step_added').format(job_id = job_id, step_index = step_index), __name__)
	else:
		logger.error(translator.get('job_remix_step_not_added').format(job_id = job_id, step_index = step_index), __name__)

	state_manager.set_item('output_path', output_path)
	return view_updates(job_id, step_index)


def remove_step(job_id : Optional[str], step_index : object) -> tuple:
	job_id = convert_str_none(job_id)
	step_index = coerce_step(step_index)

	if job_id and step_index is not None and job_manager.has_step(job_id, step_index) and job_manager.remove_step(job_id, step_index):
		logger.info(translator.get('job_step_removed').format(job_id = job_id, step_index = step_index), __name__)
	else:
		logger.error(translator.get('job_step_not_removed').format(job_id = job_id, step_index = step_index), __name__)

	return view_updates(job_id, step_index)


def unchanged_view() -> Tuple[dict, dict, dict, dict, dict, dict, dict, dict, dict]:
	return tuple(gradio.update() for _index in range(9)) #type:ignore[return-value]


def capture_step_args() -> Tuple[Args, Optional[str]]:
	step_args = collect_step_args()
	output_path = step_args.get('output_path')

	if is_directory(step_args.get('output_path')):
		step_args['output_path'] = suggest_output_path(step_args.get('output_path'), state_manager.get_item('target_path'))

	return step_args, output_path
