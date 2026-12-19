from facefusion import process_manager
from facefusion.ffmpeg import concat_video
from facefusion.filesystem import are_images, are_videos, is_file, move_file, remove_file
from facefusion.jobs import job_helper, job_manager
from facefusion.types import JobOutputSet, JobStep, ProcessStep


def run_job(job_id : str, process_step : ProcessStep, continue_on_error : bool = False) -> bool:
	queued_job_ids = job_manager.find_job_ids('queued')

	if job_id in queued_job_ids:
		if run_steps(job_id, process_step, continue_on_error = continue_on_error) and finalize_steps(job_id):
			clean_steps(job_id)
			return job_manager.move_job_file(job_id, 'completed')
		finalize_completed_steps(job_id)
		clean_steps(job_id)
		job_manager.move_job_file(job_id, 'failed')
	return False


def resume_job(job_id : str, process_step : ProcessStep, continue_on_error : bool = False) -> bool:
	resumable_job_ids = job_manager.find_job_ids('failed') + job_manager.find_job_ids('queued')

	if job_id not in resumable_job_ids:
		return False

	steps = job_manager.get_steps(job_id)
	if not steps:
		return False

	for index, step in enumerate(steps):
		if step.get('status') != 'completed':
			if not job_manager.set_step_status(job_id, index, 'queued'):
				return False

	if job_id in job_manager.find_job_ids('failed'):
		if not job_manager.move_job_file(job_id, 'queued'):
			return False

	return run_job(job_id, process_step, continue_on_error = continue_on_error)


def run_jobs(process_step : ProcessStep, halt_on_error : bool) -> bool:
	queued_job_ids = job_manager.find_job_ids('queued')
	has_error = False

	if queued_job_ids:
		for job_id in queued_job_ids:
			if not run_job(job_id, process_step):
				has_error = True
				if halt_on_error:
					return False
		return not has_error
	return False


def retry_job(job_id : str, process_step : ProcessStep) -> bool:
	failed_job_ids = job_manager.find_job_ids('failed')

	if job_id in failed_job_ids:
		return job_manager.set_steps_status(job_id, 'queued') and job_manager.move_job_file(job_id, 'queued') and run_job(job_id, process_step)
	return False


def retry_jobs(process_step : ProcessStep, halt_on_error : bool) -> bool:
	failed_job_ids = job_manager.find_job_ids('failed')
	has_error = False

	if failed_job_ids:
		for job_id in failed_job_ids:
			if not retry_job(job_id, process_step):
				has_error = True
				if halt_on_error:
					return False
		return not has_error
	return False


def _can_finalize_step_immediately(job_id : str, step_index : int, output_path : str) -> bool:
	if not output_path:
		return False

	steps = job_manager.get_steps(job_id)
	step_output_path = job_helper.get_step_output_path(job_id, step_index, output_path)
	same_output_count = sum(1 for item in steps if item.get('args', {}).get('output_path') == output_path)
	if same_output_count != 1:
		return False

	for later_index in range(step_index + 1, len(steps)):
		if steps[later_index].get('args', {}).get('target_path') == step_output_path:
			return False

	return True


def run_step(job_id : str, step_index : int, step : JobStep, process_step : ProcessStep) -> bool:
	step_args = step.get('args')

	if job_manager.set_step_status(job_id, step_index, 'started') and process_step(job_id, step_index, step_args):
		output_path = step_args.get('output_path')
		if _can_finalize_step_immediately(job_id, step_index, output_path):
			return is_file(output_path) and job_manager.set_step_status(job_id, step_index, 'completed')

		step_output_path = job_helper.get_step_output_path(job_id, step_index, output_path)
		return move_file(output_path, step_output_path) and job_manager.set_step_status(job_id, step_index, 'completed')
	job_manager.set_step_status(job_id, step_index, 'failed')
	return False


def run_steps(job_id : str, process_step : ProcessStep, continue_on_error : bool = False) -> bool:
	steps = job_manager.get_steps(job_id)
	has_failure = False

	if steps:
		for index, step in enumerate(steps):
			if step.get('status') == 'completed':
				continue
			if not run_step(job_id, index, step, process_step):
				has_failure = True
				if process_manager.is_stopping() or not continue_on_error:
					return False
		return not has_failure
	return False


def finalize_steps(job_id : str) -> bool:
	output_set = collect_output_set(job_id)

	for output_path, temp_output_paths in output_set.items():
		existing_temp_paths = [ path for path in temp_output_paths if is_file(path) ]
		if not existing_temp_paths and is_file(output_path):
			continue
		if are_videos(temp_output_paths):
			if not concat_video(output_path, temp_output_paths):
				return False
		if are_images(temp_output_paths):
			for temp_output_path in temp_output_paths:
				if not move_file(temp_output_path, output_path):
					return False
	return True


def finalize_completed_steps(job_id : str) -> bool:
	steps = job_manager.get_steps(job_id)
	grouped : dict = {}

	for index, step in enumerate(steps):
		output_path = step.get('args', {}).get('output_path')
		if not output_path:
			continue
		step_output_path = job_helper.get_step_output_path(job_id, index, output_path)
		grouped.setdefault(output_path, []).append((step.get('status') == 'completed', step_output_path))

	for output_path, entries in grouped.items():
		if not entries or not all(completed for completed, _ in entries):
			continue
		temp_output_paths = [ path for _, path in entries if path and is_file(path) ]
		if not temp_output_paths:
			continue
		if are_videos(temp_output_paths):
			if len(temp_output_paths) == 1:
				move_file(temp_output_paths[0], output_path)
			else:
				concat_video(output_path, temp_output_paths)
		elif are_images(temp_output_paths):
			for temp_output_path in temp_output_paths:
				move_file(temp_output_path, output_path)
	return True


def clean_steps(job_id: str) -> bool:
	output_set = collect_output_set(job_id)

	for temp_output_paths in output_set.values():
		for temp_output_path in temp_output_paths:
			if is_file(temp_output_path) and not remove_file(temp_output_path):
				return False
	return True


def collect_output_set(job_id : str) -> JobOutputSet:
	steps = job_manager.get_steps(job_id)
	job_output_set : JobOutputSet = {}

	for index, step in enumerate(steps):
		output_path = step.get('args').get('output_path')

		if output_path:
			step_output_path = job_manager.get_step_output_path(job_id, index, output_path)
			job_output_set.setdefault(output_path, []).append(step_output_path)
	return job_output_set
