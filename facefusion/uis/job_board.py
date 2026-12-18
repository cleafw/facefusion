from typing import List, Optional, Sequence, Tuple

from facefusion import translator
from facefusion.jobs import job_manager

JobEntry = Tuple[str, str, int]
JobChoice = Tuple[str, str]
StepChoice = Tuple[str, int]

RUNNER_STATUSES : Sequence[str] = [ 'queued', 'failed' ]
MANAGER_STATUSES : Sequence[str] = [ 'drafted', 'queued', 'failed', 'completed' ]


def collect_job_entries(statuses : Sequence[str]) -> List[JobEntry]:
	entries : List[JobEntry] = []

	for status in statuses:
		for job_id in job_manager.find_job_ids(status): #type:ignore[arg-type]
			entries.append((job_id, status, job_manager.count_step_total(job_id)))

	return entries


def build_job_choices(entries : Sequence[JobEntry], selected_id : Optional[str]) -> Tuple[List[JobChoice], Optional[str]]:
	choices : List[JobChoice] = []
	job_ids : List[str] = []

	for index, (job_id, status, steps) in enumerate(entries, start = 1):
		status_label = translator.get('uis.job_status_labels.' + status) or status
		template = translator.get('uis.job_list_item') or '{index}. {job_id} · {status} · {steps}'
		label = template.format(index = index, job_id = job_id, status = status_label, steps = steps)
		choices.append((label, job_id))
		job_ids.append(job_id)

	if selected_id in job_ids:
		return choices, selected_id
	if job_ids:
		return choices, job_ids[0]
	return [], None


def build_step_choices(step_total : int, selected_step : Optional[int]) -> Tuple[List[StepChoice], Optional[int]]:
	choices : List[StepChoice] = []
	template = translator.get('uis.job_step_item') or 'Step {index}'

	for index in range(max(step_total, 0)):
		choices.append((template.format(index = index + 1), index))

	if selected_step in range(step_total):
		return choices, selected_step
	if choices:
		return choices, choices[0][1]
	return [], None


def coerce_step(value : object) -> Optional[int]:
	if value is None or value == '' or value == 'none':
		return None

	try:
		return int(value) #type:ignore[arg-type]
	except (TypeError, ValueError):
		return None


def inactive_classes(base_classes : Sequence[str], shown : bool) -> List[str]:
	classes = list(base_classes)

	if not shown:
		classes.append('is-inactive')

	return classes
