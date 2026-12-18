from time import sleep
from typing import Optional, Tuple

import gradio

from facefusion import logger, process_manager, state_manager, translator
from facefusion.core import process_step
from facefusion.jobs import job_manager, job_runner, job_store
from facefusion.types import UiWorkflow
from facefusion.uis.components.ui_workflow import mode_classes
from facefusion.uis.core import get_ui_component
from facefusion.uis.job_board import RUNNER_STATUSES, build_job_choices, collect_job_entries, inactive_classes
from facefusion.uis.ui_helper import convert_str_none

JOB_RUNNER_WRAPPER : Optional[gradio.Column] = None
JOB_RUNNER_JOB_LIST : Optional[gradio.Radio] = None
JOB_RUNNER_EMPTY : Optional[gradio.Markdown] = None
JOB_RUNNER_RUN_BUTTON : Optional[gradio.Button] = None
JOB_RUNNER_RUN_ALL_BUTTON : Optional[gradio.Button] = None
JOB_RUNNER_RETRY_BUTTON : Optional[gradio.Button] = None
JOB_RUNNER_RETRY_ALL_BUTTON : Optional[gradio.Button] = None
JOB_RUNNER_STOP_BUTTON : Optional[gradio.Button] = None


def render() -> None:
	global JOB_RUNNER_WRAPPER
	global JOB_RUNNER_JOB_LIST
	global JOB_RUNNER_EMPTY
	global JOB_RUNNER_RUN_BUTTON
	global JOB_RUNNER_RUN_ALL_BUTTON
	global JOB_RUNNER_RETRY_BUTTON
	global JOB_RUNNER_RETRY_ALL_BUTTON
	global JOB_RUNNER_STOP_BUTTON

	if job_manager.init_jobs(state_manager.get_item('jobs_path')):
		is_job_runner = state_manager.get_item('ui_workflow') == 'job_runner'
		view = describe(None)

		with gradio.Column(elem_classes = mode_classes('job_runner', is_job_runner)) as JOB_RUNNER_WRAPPER:
			gradio.Markdown(
				value = translator.get('uis.job_runner_hint'),
				elem_classes = [ 'shell-job-hint' ]
			)
			JOB_RUNNER_EMPTY = gradio.Markdown(
				value = translator.get('uis.job_list_empty_runner'),
				elem_classes = [ 'shell-job-empty' ],
				visible = not view['has_jobs']
			)
			JOB_RUNNER_JOB_LIST = gradio.Radio(
				label = translator.get('uis.job_list_label'),
				choices = view['choices'],
				value = view['value'],
				interactive = view['has_jobs'],
				elem_classes = inactive_classes([ 'shell-job-list' ], view['has_jobs']),
				min_width = 0
			)
			with gradio.Row(elem_classes = [ 'shell-job-actions' ]):
				JOB_RUNNER_RUN_BUTTON = gradio.Button(
					value = translator.get('uis.job_runner_action_labels.job-run'),
					variant = 'primary',
					size = 'sm',
					interactive = view['can_run']
				)
				JOB_RUNNER_RETRY_BUTTON = gradio.Button(
					value = translator.get('uis.job_runner_action_labels.job-retry'),
					variant = 'primary',
					size = 'sm',
					interactive = view['can_retry']
				)
			with gradio.Row(elem_classes = [ 'shell-job-actions' ]):
				JOB_RUNNER_RUN_ALL_BUTTON = gradio.Button(
					value = translator.get('uis.job_runner_action_labels.job-run-all'),
					size = 'sm',
					interactive = view['can_run_all']
				)
				JOB_RUNNER_RETRY_ALL_BUTTON = gradio.Button(
					value = translator.get('uis.job_runner_action_labels.job-retry-all'),
					size = 'sm',
					interactive = view['can_retry_all']
				)
			JOB_RUNNER_STOP_BUTTON = gradio.Button(
				value = translator.get('uis.stop_button'),
				variant = 'stop',
				size = 'sm',
				visible = False
			)


def listen() -> None:
	if JOB_RUNNER_WRAPPER is None:
		return

	action_buttons = [ JOB_RUNNER_RUN_BUTTON, JOB_RUNNER_RUN_ALL_BUTTON, JOB_RUNNER_RETRY_BUTTON, JOB_RUNNER_RETRY_ALL_BUTTON, JOB_RUNNER_STOP_BUTTON ]
	view_outputs = action_buttons + [ JOB_RUNNER_JOB_LIST, JOB_RUNNER_EMPTY ]

	JOB_RUNNER_JOB_LIST.change(sync_selection, inputs = JOB_RUNNER_JOB_LIST, outputs = action_buttons, queue = False, show_progress = 'hidden')
	JOB_RUNNER_RUN_BUTTON.click(start, outputs = action_buttons)
	JOB_RUNNER_RUN_BUTTON.click(run_selected, inputs = JOB_RUNNER_JOB_LIST, outputs = view_outputs)
	JOB_RUNNER_RUN_ALL_BUTTON.click(start, outputs = action_buttons)
	JOB_RUNNER_RUN_ALL_BUTTON.click(run_all, outputs = view_outputs)
	JOB_RUNNER_RETRY_BUTTON.click(start, outputs = action_buttons)
	JOB_RUNNER_RETRY_BUTTON.click(retry_selected, inputs = JOB_RUNNER_JOB_LIST, outputs = view_outputs)
	JOB_RUNNER_RETRY_ALL_BUTTON.click(start, outputs = action_buttons)
	JOB_RUNNER_RETRY_ALL_BUTTON.click(retry_all, outputs = view_outputs)
	JOB_RUNNER_STOP_BUTTON.click(stop, inputs = JOB_RUNNER_JOB_LIST, outputs = view_outputs)

	ui_workflow_dropdown = get_ui_component('ui_workflow_dropdown')
	if ui_workflow_dropdown:
		# Keep the panel mounted. visible=False unmounts inputs and Gradio then fires change with an empty input list.
		ui_workflow_dropdown.change(remote_update, inputs = ui_workflow_dropdown, outputs = [ JOB_RUNNER_WRAPPER ] + action_buttons + [ JOB_RUNNER_JOB_LIST, JOB_RUNNER_EMPTY ], queue = False, show_progress = 'hidden')


def remote_update(ui_workflow : UiWorkflow) -> Tuple[dict, dict, dict, dict, dict, dict, dict, dict]:
	return (gradio.update(elem_classes = mode_classes('job_runner', ui_workflow == 'job_runner')),) + view_updates(None)


def describe(selected_id : Optional[str]) -> dict:
	entries = collect_job_entries(RUNNER_STATUSES)
	choices, value = build_job_choices(entries, convert_str_none(selected_id))
	selected_status = None

	for job_id, status, _steps in entries:
		if job_id == value:
			selected_status = status
			break

	running = process_manager.is_processing()
	has_queued = any(status == 'queued' for _job_id, status, _steps in entries)
	has_failed = any(status == 'failed' for _job_id, status, _steps in entries)

	return\
	{
		'choices': choices,
		'value': value,
		'has_jobs': bool(choices),
		'can_run': (not running) and selected_status == 'queued',
		'can_retry': (not running) and selected_status == 'failed',
		'can_run_all': (not running) and has_queued,
		'can_retry_all': (not running) and has_failed,
		'running': running
	}


def action_updates(view : dict) -> Tuple[dict, dict, dict, dict, dict]:
	running = view['running']

	return (
		gradio.update(interactive = view['can_run']),
		gradio.update(interactive = view['can_run_all']),
		gradio.update(interactive = view['can_retry']),
		gradio.update(interactive = view['can_retry_all']),
		gradio.update(visible = running)
	)


def view_updates(selected_id : Optional[str]) -> Tuple[dict, dict, dict, dict, dict, dict, dict]:
	view = describe(selected_id)

	return action_updates(view) + (
		gradio.update(
			choices = view['choices'],
			value = view['value'],
			interactive = view['has_jobs'],
			elem_classes = inactive_classes([ 'shell-job-list' ], view['has_jobs'])
		),
		gradio.update(visible = not view['has_jobs'])
	)


def sync_selection(job_id : Optional[str]) -> Tuple[dict, dict, dict, dict, dict]:
	return action_updates(describe(job_id))


def start() -> Tuple[dict, dict, dict, dict, dict]:
	while not process_manager.is_processing():
		sleep(0.5)
	return action_updates(describe(None))


def run_selected(job_id : Optional[str]) -> Tuple[dict, dict, dict, dict, dict, dict, dict]:
	job_id = convert_str_none(job_id)
	sync_job_state()
	logger.info(translator.get('running_job').format(job_id = job_id), __name__)

	if job_id and job_runner.run_job(job_id, process_step):
		logger.info(translator.get('processing_job_succeeded').format(job_id = job_id), __name__)
	else:
		logger.info(translator.get('processing_job_failed').format(job_id = job_id), __name__)

	return view_updates(job_id)


def run_all() -> Tuple[dict, dict, dict, dict, dict, dict, dict]:
	sync_job_state()
	logger.info(translator.get('running_jobs'), __name__)

	if job_runner.run_jobs(process_step, False):
		logger.info(translator.get('processing_jobs_succeeded'), __name__)
	else:
		logger.info(translator.get('processing_jobs_failed'), __name__)

	return view_updates(None)


def retry_selected(job_id : Optional[str]) -> Tuple[dict, dict, dict, dict, dict, dict, dict]:
	job_id = convert_str_none(job_id)
	sync_job_state()
	logger.info(translator.get('retrying_job').format(job_id = job_id), __name__)

	if job_id and job_runner.retry_job(job_id, process_step):
		logger.info(translator.get('processing_job_succeeded').format(job_id = job_id), __name__)
	else:
		logger.info(translator.get('processing_job_failed').format(job_id = job_id), __name__)

	return view_updates(job_id)


def retry_all() -> Tuple[dict, dict, dict, dict, dict, dict, dict]:
	sync_job_state()
	logger.info(translator.get('retrying_jobs'), __name__)

	if job_runner.retry_jobs(process_step, False):
		logger.info(translator.get('processing_jobs_succeeded'), __name__)
	else:
		logger.info(translator.get('processing_jobs_failed'), __name__)

	return view_updates(None)


def stop(job_id : Optional[str]) -> Tuple[dict, dict, dict, dict, dict, dict, dict]:
	process_manager.stop()
	return view_updates(job_id)


def sync_job_state() -> None:
	for key in job_store.get_job_keys():
		state_manager.sync_item(key) #type:ignore[arg-type]
