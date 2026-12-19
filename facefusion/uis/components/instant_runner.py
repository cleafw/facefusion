from time import sleep
from typing import List, Optional, Tuple

import gradio

from facefusion import logger, process_manager, state_manager, translator
from facefusion.args import collect_step_args
from facefusion.core import process_step
from facefusion.download_status import finish, set_label
from facefusion.ffmpeg import ensure_usable_video_encoder
from facefusion.filesystem import get_file_format, is_directory, is_image, is_video
from facefusion.jobs import job_helper, job_manager, job_runner, job_store
from facefusion.temp_helper import clear_temp_directory
from facefusion.types import Args, UiWorkflow
from facefusion.uis.batch_targets import DEFAULT_OUTPUT_TAG, active_targets, build_batch_steps, find_resumable_batch_job, preview_target, queue_batch_job, remember_targets, resolve_single_output_path
from facefusion.uis.components.ui_workflow import mode_classes
from facefusion.uis.core import get_ui_component

INSTANT_RUNNER_WRAPPER : Optional[gradio.Row] = None
INSTANT_RUNNER_START_BUTTON : Optional[gradio.Button] = None
INSTANT_RUNNER_STOP_BUTTON : Optional[gradio.Button] = None
INSTANT_RUNNER_CLEAR_BUTTON : Optional[gradio.Button] = None
INSTANT_RUNNER_NAMING_MODAL : Optional[gradio.Column] = None
INSTANT_RUNNER_RESUME_BOX : Optional[gradio.Column] = None
INSTANT_RUNNER_RESUME_INFO : Optional[gradio.Markdown] = None
INSTANT_RUNNER_RESUME_BUTTON : Optional[gradio.Button] = None
INSTANT_RUNNER_TAG_TEXTBOX : Optional[gradio.Textbox] = None
INSTANT_RUNNER_KEEP_NAME_BUTTON : Optional[gradio.Button] = None
INSTANT_RUNNER_TAG_NAME_BUTTON : Optional[gradio.Button] = None
INSTANT_RUNNER_CANCEL_NAME_BUTTON : Optional[gradio.Button] = None


def naming_modal_classes(opened : bool) -> List[str]:
	return [ 'ff-naming-modal', 'is-open' ] if opened else [ 'ff-naming-modal' ]


def resume_box_classes(has_resumable : bool) -> List[str]:
	return [ 'ff-resume-box', 'is-visible' ] if has_resumable else [ 'ff-resume-box' ]


def render() -> None:
	global INSTANT_RUNNER_WRAPPER
	global INSTANT_RUNNER_START_BUTTON
	global INSTANT_RUNNER_STOP_BUTTON
	global INSTANT_RUNNER_CLEAR_BUTTON
	global INSTANT_RUNNER_NAMING_MODAL
	global INSTANT_RUNNER_RESUME_BOX
	global INSTANT_RUNNER_RESUME_INFO
	global INSTANT_RUNNER_RESUME_BUTTON
	global INSTANT_RUNNER_TAG_TEXTBOX
	global INSTANT_RUNNER_KEEP_NAME_BUTTON
	global INSTANT_RUNNER_TAG_NAME_BUTTON
	global INSTANT_RUNNER_CANCEL_NAME_BUTTON

	if job_manager.init_jobs(state_manager.get_item('jobs_path')):
		is_instant_runner = state_manager.get_item('ui_workflow') == 'instant_runner'

		with gradio.Row(elem_classes = mode_classes('instant_runner', is_instant_runner) + [ 'ff-instant-actions' ]) as INSTANT_RUNNER_WRAPPER:
			INSTANT_RUNNER_START_BUTTON = gradio.Button(
				value = translator.get('uis.start_button'),
				variant = 'primary',
				size = 'sm',
				scale = 0,
				min_width = 96,
				elem_id = 'ff-instant-start',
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

		with gradio.Column(visible = True, elem_id = 'ff-start-naming-modal', elem_classes = naming_modal_classes(False)) as INSTANT_RUNNER_NAMING_MODAL:
			with gradio.Column(elem_classes = [ 'ff-naming-card' ]):
				gradio.Markdown(
					value = '### ' + (translator.get('uis.output_naming_title') or '选择输出文件名'),
					elem_classes = [ 'ff-naming-title' ]
				)
				with gradio.Column(visible = True, elem_id = 'ff-resume-box', elem_classes = resume_box_classes(False)) as INSTANT_RUNNER_RESUME_BOX:
					INSTANT_RUNNER_RESUME_INFO = gradio.Markdown(
						value = '',
						elem_classes = [ 'ff-resume-info' ]
					)
					INSTANT_RUNNER_RESUME_BUTTON = gradio.Button(
						value = translator.get('uis.output_resume_button') or '继续上次任务',
						variant = 'primary',
						size = 'sm',
						elem_id = 'ff-naming-resume'
					)
				gradio.Markdown(
					value = translator.get('uis.output_naming_hint') or '',
					elem_classes = [ 'ff-naming-hint' ]
				)
				INSTANT_RUNNER_TAG_TEXTBOX = gradio.Textbox(
					label = translator.get('uis.output_naming_tag_label') or '输出标识后缀',
					value = DEFAULT_OUTPUT_TAG,
					max_lines = 1,
					elem_id = 'ff-output-naming-tag',
					elem_classes = [ 'ff-naming-tag-input' ]
				)
				with gradio.Row(elem_classes = [ 'ff-naming-actions' ]):
					INSTANT_RUNNER_KEEP_NAME_BUTTON = gradio.Button(
						value = translator.get('uis.output_naming_keep') or '维持原文件名',
						variant = 'primary',
						size = 'sm',
						elem_id = 'ff-naming-keep'
					)
					INSTANT_RUNNER_TAG_NAME_BUTTON = gradio.Button(
						value = translator.get('uis.output_naming_tagged') or '加上输出标识',
						variant = 'secondary',
						size = 'sm',
						elem_id = 'ff-naming-tagged'
					)
					INSTANT_RUNNER_CANCEL_NAME_BUTTON = gradio.Button(
						value = translator.get('uis.output_naming_cancel') or '取消',
						size = 'sm',
						scale = 0,
						min_width = 72,
						elem_id = 'ff-naming-cancel'
					)


def listen() -> None:
	if INSTANT_RUNNER_START_BUTTON is None:
		return

	output_image = get_ui_component('output_image')
	output_video = get_ui_component('output_video')
	ui_workflow_dropdown = get_ui_component('ui_workflow_dropdown')

	if INSTANT_RUNNER_NAMING_MODAL is not None and INSTANT_RUNNER_RESUME_BOX is not None and INSTANT_RUNNER_RESUME_INFO is not None and INSTANT_RUNNER_RESUME_BUTTON is not None:
		INSTANT_RUNNER_START_BUTTON.click(open_naming_modal, outputs = [ INSTANT_RUNNER_NAMING_MODAL, INSTANT_RUNNER_RESUME_BOX, INSTANT_RUNNER_RESUME_INFO, INSTANT_RUNNER_RESUME_BUTTON ], queue = False, show_progress = 'hidden')
		if INSTANT_RUNNER_CANCEL_NAME_BUTTON is not None:
			INSTANT_RUNNER_CANCEL_NAME_BUTTON.click(close_naming_modal, outputs = INSTANT_RUNNER_NAMING_MODAL, queue = False, show_progress = 'hidden')

	if output_image and output_video:
		if INSTANT_RUNNER_RESUME_BUTTON is not None and INSTANT_RUNNER_NAMING_MODAL is not None:
			INSTANT_RUNNER_RESUME_BUTTON.click(close_naming_modal, outputs = INSTANT_RUNNER_NAMING_MODAL, queue = False, show_progress = 'hidden')
			INSTANT_RUNNER_RESUME_BUTTON.click(start, outputs = [ INSTANT_RUNNER_START_BUTTON, INSTANT_RUNNER_STOP_BUTTON ])
			INSTANT_RUNNER_RESUME_BUTTON.click(resume_last_batch, outputs = [ INSTANT_RUNNER_START_BUTTON, INSTANT_RUNNER_STOP_BUTTON, output_image, output_video ])
		if INSTANT_RUNNER_KEEP_NAME_BUTTON is not None and INSTANT_RUNNER_NAMING_MODAL is not None:
			INSTANT_RUNNER_KEEP_NAME_BUTTON.click(close_naming_modal, outputs = INSTANT_RUNNER_NAMING_MODAL, queue = False, show_progress = 'hidden')
			INSTANT_RUNNER_KEEP_NAME_BUTTON.click(start, outputs = [ INSTANT_RUNNER_START_BUTTON, INSTANT_RUNNER_STOP_BUTTON ])
			INSTANT_RUNNER_KEEP_NAME_BUTTON.click(run_keep_original, outputs = [ INSTANT_RUNNER_START_BUTTON, INSTANT_RUNNER_STOP_BUTTON, output_image, output_video ])
		if INSTANT_RUNNER_TAG_NAME_BUTTON is not None and INSTANT_RUNNER_TAG_TEXTBOX is not None and INSTANT_RUNNER_NAMING_MODAL is not None:
			INSTANT_RUNNER_TAG_NAME_BUTTON.click(close_naming_modal, outputs = INSTANT_RUNNER_NAMING_MODAL, queue = False, show_progress = 'hidden')
			INSTANT_RUNNER_TAG_NAME_BUTTON.click(start, outputs = [ INSTANT_RUNNER_START_BUTTON, INSTANT_RUNNER_STOP_BUTTON ])
			INSTANT_RUNNER_TAG_NAME_BUTTON.click(run_with_tag, inputs = INSTANT_RUNNER_TAG_TEXTBOX, outputs = [ INSTANT_RUNNER_START_BUTTON, INSTANT_RUNNER_STOP_BUTTON, output_image, output_video ])
		INSTANT_RUNNER_STOP_BUTTON.click(stop, outputs = [ INSTANT_RUNNER_START_BUTTON, INSTANT_RUNNER_STOP_BUTTON, output_image, output_video ])
		INSTANT_RUNNER_CLEAR_BUTTON.click(clear, outputs = [ output_image, output_video ])
	if ui_workflow_dropdown:
		ui_workflow_dropdown.change(remote_update, inputs = ui_workflow_dropdown, outputs = INSTANT_RUNNER_WRAPPER, queue = False, show_progress = 'hidden')


def open_naming_modal() -> Tuple[dict, dict, dict, dict]:
	resumable = find_resumable_batch_job()
	if resumable:
		banner = (translator.get('uis.output_resume_banner') or '').format(**resumable)
		button_label = (translator.get('uis.output_resume_button') or '继续上次任务').format(**resumable)
		return (
			gradio.update(elem_classes = naming_modal_classes(True)),
			gradio.update(elem_classes = resume_box_classes(True)),
			gradio.update(value = banner),
			gradio.update(value = button_label)
		)
	return (
		gradio.update(elem_classes = naming_modal_classes(True)),
		gradio.update(elem_classes = resume_box_classes(False)),
		gradio.update(value = ''),
		gradio.update()
	)


def close_naming_modal() -> dict:
	return gradio.update(elem_classes = naming_modal_classes(False))


def remote_update(ui_workflow : UiWorkflow) -> dict:
	return gradio.update(elem_classes = mode_classes('instant_runner', ui_workflow == 'instant_runner') + [ 'ff-instant-actions' ])


def start() -> Tuple[gradio.Button, gradio.Button]:
	while not process_manager.is_processing():
		sleep(0.5)
	return gradio.Button(visible = False), gradio.Button(visible = True)


def run_keep_original() -> Tuple[gradio.Button, gradio.Button, gradio.Image, gradio.Video]:
	return run(naming_mode = 'original')


def run_with_tag(output_tag : Optional[str] = None) -> Tuple[gradio.Button, gradio.Button, gradio.Image, gradio.Video]:
	return run(naming_mode = 'tagged', output_tag = output_tag)


def _ensure_video_encoder_for_targets(step_args : Args, targets : List[str]) -> None:
	video_targets = [ target for target in targets if is_video(target) ]
	if not video_targets:
		return

	requested = step_args.get('output_video_encoder') or state_manager.get_item('output_video_encoder')
	video_format = get_file_format(video_targets[0]) or 'mp4'
	usable, switched = ensure_usable_video_encoder(requested, video_format) #type:ignore[arg-type]
	step_args['output_video_encoder'] = usable
	if switched:
		message = (translator.get('uis.video_encoder_incompatible') or '').format(requested = requested, fallback = usable)
		if message:
			gradio.Warning(message)
			set_label(message)


def run(naming_mode : str = 'original', output_tag : Optional[str] = None) -> Tuple[gradio.Button, gradio.Button, gradio.Image, gradio.Video]:
	step_args = collect_step_args()
	remembered_output = step_args.get('output_path')
	targets = active_targets()
	_ensure_video_encoder_for_targets(step_args, targets)

	if len(targets) > 1:
		return run_batch(step_args, targets, remembered_output, naming_mode = naming_mode, output_tag = output_tag)

	if len(targets) == 1:
		state_manager.set_item('target_path', targets[0])
		step_args['target_path'] = targets[0]

	if is_directory(step_args.get('output_path')):
		step_args['output_path'] = resolve_single_output_path(step_args.get('output_path'), state_manager.get_item('target_path'), naming_mode = naming_mode, output_tag = output_tag)
	if job_manager.init_jobs(state_manager.get_item('jobs_path')):
		create_and_run_job(step_args)
		state_manager.set_item('output_path', remembered_output)
	return present_output(step_args.get('output_path'))


def _summarize_batch_outcome(job_id : str, succeeded : bool) -> Optional[str]:
	steps = job_manager.get_steps(job_id)
	total = len(steps)
	completed_outputs = [ step.get('args', {}).get('output_path') for step in steps if step.get('status') == 'completed' ]
	completed = len(completed_outputs)
	failed = sum(1 for step in steps if step.get('status') == 'failed')
	remaining = total - completed
	last_output = completed_outputs[-1] if completed_outputs else None

	if succeeded:
		logger.info(translator.get('processing_job_succeeded').format(job_id = job_id), __name__)
		finish(translator.get('uis.target_batch_finished').format(count = total))
	elif process_manager.is_stopping():
		message = (translator.get('uis.target_batch_stopped') or '').format(completed = completed, total = total, remaining = remaining)
		logger.info(message, __name__)
		set_label(message)
	elif completed > 0:
		message = (translator.get('uis.target_batch_partial') or '').format(completed = completed, total = total, failed = failed)
		logger.warn(message, __name__)
		set_label(message)
	else:
		logger.error(translator.get('processing_job_failed').format(job_id = job_id), __name__)
		set_label(translator.get('uis.target_batch_failed'))

	return last_output


def resume_last_batch() -> Tuple[gradio.Button, gradio.Button, gradio.Image, gradio.Video]:
	resumable = find_resumable_batch_job()
	remembered_output = state_manager.get_item('output_path')
	targets = active_targets()
	preview = preview_target(targets, state_manager.get_item('target_path'))
	last_output : Optional[str] = None

	if resumable and job_manager.init_jobs(state_manager.get_item('jobs_path')):
		job_id = resumable['job_id']
		for key in job_store.get_job_keys():
			state_manager.sync_item(key) #type:ignore[arg-type]

		logger.info(translator.get('running_job').format(job_id = job_id), __name__)
		set_label(translator.get('uis.target_batch_started').format(count = resumable['remaining']))
		succeeded = job_runner.resume_job(job_id, process_step, continue_on_error = True)
		last_output = _summarize_batch_outcome(job_id, succeeded)
	else:
		set_label(translator.get('uis.target_batch_failed'))

	if remembered_output:
		state_manager.set_item('output_path', remembered_output)
	if targets:
		remember_targets(targets, preview)
	return present_output(last_output)


def run_batch(step_args : Args, targets : List[str], remembered_output : Optional[str], naming_mode : str = 'original', output_tag : Optional[str] = None) -> Tuple[gradio.Button, gradio.Button, gradio.Image, gradio.Video]:
	steps = build_batch_steps(step_args, targets, remembered_output, naming_mode = naming_mode, output_tag = output_tag)
	last_output : Optional[str] = None
	preview = preview_target(targets, state_manager.get_item('target_path'))

	if steps and job_manager.init_jobs(state_manager.get_item('jobs_path')):
		job_id = queue_batch_job(steps)

		if job_id:
			for key in job_store.get_job_keys():
				state_manager.sync_item(key) #type:ignore[arg-type]

			logger.info(translator.get('running_job').format(job_id = job_id), __name__)
			set_label(translator.get('uis.target_batch_started').format(count = len(steps)))
			succeeded = job_runner.run_job(job_id, process_step, continue_on_error = True)
			last_output = _summarize_batch_outcome(job_id, succeeded)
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
