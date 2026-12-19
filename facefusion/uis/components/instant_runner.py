from time import sleep
from typing import List, Optional, Tuple

import gradio

from facefusion import logger, process_manager, state_manager, translator
from facefusion.args import collect_step_args
from facefusion.core import process_step
from facefusion.download_status import finish, set_label
from facefusion.filesystem import is_directory, is_image, is_video
from facefusion.jobs import job_helper, job_manager, job_runner, job_store
from facefusion.temp_helper import clear_temp_directory
from facefusion.types import Args, UiWorkflow
from facefusion.uis.batch_targets import active_targets, build_batch_steps, preview_target, queue_batch_job, remember_targets
from facefusion.uis.components.ui_workflow import mode_classes
from facefusion.uis.core import get_ui_component
from facefusion.uis.ui_helper import suggest_output_path

INSTANT_RUNNER_WRAPPER : Optional[gradio.Row] = None
INSTANT_RUNNER_START_BUTTON : Optional[gradio.Button] = None
INSTANT_RUNNER_STOP_BUTTON : Optional[gradio.Button] = None
INSTANT_RUNNER_CLEAR_BUTTON : Optional[gradio.Button] = None


def render() -> None:
	global INSTANT_RUNNER_WRAPPER
	global INSTANT_RUNNER_START_BUTTON
	global INSTANT_RUNNER_STOP_BUTTON
	global INSTANT_RUNNER_CLEAR_BUTTON

	if job_manager.init_jobs(state_manager.get_item('jobs_path')):
		is_instant_runner = state_manager.get_item('ui_workflow') == 'instant_runner'

		with gradio.Row(elem_classes = mode_classes('instant_runner', is_instant_runner) + [ 'ff-instant-actions' ]) as INSTANT_RUNNER_WRAPPER:
			INSTANT_RUNNER_START_BUTTON = gradio.Button(
				value = translator.get('uis.start_button'),
				variant = 'primary',
				size = 'sm',
				scale = 0,
				min_width = 96,
				elem_classes = [ 'ff-primary-cta' ]
			)
			INSTANT_RUNNER_STOP_BUTTON = gradio.Button(
				value = translator.get('uis.stop_button'),
				variant = 'stop',
				size = 'sm',
				scale = 0,
				min_width = 96,
				visible = False,
				elem_classes = [ 'ff-primary-cta' ]
			)
			INSTANT_RUNNER_CLEAR_BUTTON = gradio.Button(
				value = translator.get('uis.clear_button'),
				size = 'sm',
				scale = 0,
				min_width = 72
			)


def listen() -> None:
	if INSTANT_RUNNER_START_BUTTON is None:
		return

	output_image = get_ui_component('output_image')
	output_video = get_ui_component('output_video')
	ui_workflow_dropdown = get_ui_component('ui_workflow_dropdown')

	if output_image and output_video:
		INSTANT_RUNNER_START_BUTTON.click(start, outputs = [ INSTANT_RUNNER_START_BUTTON, INSTANT_RUNNER_STOP_BUTTON ])
		INSTANT_RUNNER_START_BUTTON.click(run, outputs = [ INSTANT_RUNNER_START_BUTTON, INSTANT_RUNNER_STOP_BUTTON, output_image, output_video ])
		INSTANT_RUNNER_STOP_BUTTON.click(stop, outputs = [ INSTANT_RUNNER_START_BUTTON, INSTANT_RUNNER_STOP_BUTTON, output_image, output_video ])
		INSTANT_RUNNER_CLEAR_BUTTON.click(clear, outputs = [ output_image, output_video ])
	if ui_workflow_dropdown:
		ui_workflow_dropdown.change(remote_update, inputs = ui_workflow_dropdown, outputs = INSTANT_RUNNER_WRAPPER, queue = False, show_progress = 'hidden')


def remote_update(ui_workflow : UiWorkflow) -> dict:
	return gradio.update(elem_classes = mode_classes('instant_runner', ui_workflow == 'instant_runner') + [ 'ff-instant-actions' ])


def start() -> Tuple[gradio.Button, gradio.Button]:
	while not process_manager.is_processing():
		sleep(0.5)
	return gradio.Button(visible = False), gradio.Button(visible = True)


def run() -> Tuple[gradio.Button, gradio.Button, gradio.Image, gradio.Video]:
	step_args = collect_step_args()
	remembered_output = step_args.get('output_path')
	targets = active_targets()

	if len(targets) > 1:
		return run_batch(step_args, targets, remembered_output)

	if len(targets) == 1:
		state_manager.set_item('target_path', targets[0])
		step_args['target_path'] = targets[0]

	if is_directory(step_args.get('output_path')):
		step_args['output_path'] = suggest_output_path(step_args.get('output_path'), state_manager.get_item('target_path'))
	if job_manager.init_jobs(state_manager.get_item('jobs_path')):
		create_and_run_job(step_args)
		state_manager.set_item('output_path', remembered_output)
	return present_output(step_args.get('output_path'))


def run_batch(step_args : Args, targets : List[str], remembered_output : Optional[str]) -> Tuple[gradio.Button, gradio.Button, gradio.Image, gradio.Video]:
	steps = build_batch_steps(step_args, targets, remembered_output)
	last_output = steps[-1].get('output_path') if steps else None
	preview = preview_target(targets, state_manager.get_item('target_path'))

	if steps and job_manager.init_jobs(state_manager.get_item('jobs_path')):
		job_id = queue_batch_job(steps)

		if job_id:
			for key in job_store.get_job_keys():
				state_manager.sync_item(key) #type:ignore[arg-type]

			logger.info(translator.get('running_job').format(job_id = job_id), __name__)
			set_label(translator.get('uis.target_batch_started').format(count = len(steps)))

			if job_runner.run_job(job_id, process_step):
				logger.info(translator.get('processing_job_succeeded').format(job_id = job_id), __name__)
				finish(translator.get('uis.target_batch_finished').format(count = len(steps)))
			else:
				logger.error(translator.get('processing_job_failed').format(job_id = job_id), __name__)
				set_label(translator.get('uis.target_batch_failed'))
				last_output = None
		else:
			logger.error(translator.get('uis.target_batch_failed'), __name__)
			last_output = None
	else:
		logger.error(translator.get('uis.target_batch_failed'), __name__)
		last_output = None

	state_manager.set_item('output_path', remembered_output)
	remember_targets(targets, preview)
	return present_output(last_output)


def _empty_output_media() -> Tuple[gradio.Image, gradio.Video]:
	return gradio.Image(value = None, visible = False, height = 200, elem_classes = [ 'ff-media-thumb', 'ff-output-media' ]), gradio.Video(value = None, visible = False, height = 200, elem_classes = [ 'ff-media-thumb', 'ff-output-media' ])


def present_output(output_path : Optional[str]) -> Tuple[gradio.Button, gradio.Button, gradio.Image, gradio.Video]:
	if is_image(output_path):
		return gradio.Button(visible = True), gradio.Button(visible = False), gradio.Image(value = output_path, visible = True, height = 200, elem_classes = [ 'ff-media-thumb', 'ff-output-media' ]), gradio.Video(value = None, visible = False, height = 200, elem_classes = [ 'ff-media-thumb', 'ff-output-media' ])
	if is_video(output_path):
		return gradio.Button(visible = True), gradio.Button(visible = False), gradio.Image(value = None, visible = False, height = 200, elem_classes = [ 'ff-media-thumb', 'ff-output-media' ]), gradio.Video(value = output_path, visible = True, height = 200, elem_classes = [ 'ff-media-thumb', 'ff-output-media' ])
	empty_image, empty_video = _empty_output_media()
	return gradio.Button(visible = True), gradio.Button(visible = False), empty_image, empty_video


def create_and_run_job(step_args : Args) -> bool:
	job_id = job_helper.suggest_job_id('ui')

	for key in job_store.get_job_keys():
		state_manager.sync_item(key) #type:ignore[arg-type]

	return job_manager.create_job(job_id) and job_manager.add_step(job_id, step_args) and job_manager.submit_job(job_id) and job_runner.run_job(job_id, process_step)


def stop() -> Tuple[gradio.Button, gradio.Button, gradio.Image, gradio.Video]:
	process_manager.stop()
	empty_image, empty_video = _empty_output_media()
	return gradio.Button(visible = True), gradio.Button(visible = False), empty_image, empty_video


def clear() -> Tuple[gradio.Image, gradio.Video]:
	while process_manager.is_processing():
		sleep(0.5)
	cleared = set()

	for target_path in active_targets():
		if target_path and target_path not in cleared:
			clear_temp_directory(target_path)
			cleared.add(target_path)

	if state_manager.get_item('target_path') and state_manager.get_item('target_path') not in cleared:
		clear_temp_directory(state_manager.get_item('target_path'))
	return _empty_output_media()
