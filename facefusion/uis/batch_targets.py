import hashlib
import os
from copy import deepcopy
from typing import List, Optional, Sequence, Tuple

import cv2

from facefusion import state_manager
from facefusion.filesystem import get_file_extension, get_file_name, is_directory, is_file, is_image, is_video
from facefusion.jobs import job_helper, job_manager
from facefusion.types import Args
from facefusion.vision import read_video_frame, restrict_frame


TARGET_LIST_LIMIT : int = 5000
DEFAULT_OUTPUT_TAG : str = '_facefusion'


def sanitize_output_tag(tag : Optional[str]) -> str:
	cleaned = (tag or '').strip()

	for forbidden in '<>:"/\\|?*':
		cleaned = cleaned.replace(forbidden, '')

	return cleaned or DEFAULT_OUTPUT_TAG


def resolve_single_output_path(output_path : Optional[str], target_path : Optional[str], naming_mode : str = 'original', output_tag : Optional[str] = None) -> Optional[str]:
	if not output_path or not is_directory(output_path) or not is_media(target_path):
		return output_path

	name = get_file_name(target_path)
	extension = get_file_extension(target_path)

	if not name or not extension:
		return output_path

	suffix = sanitize_output_tag(output_tag) if naming_mode == 'tagged' else ''
	return os.path.join(output_path, name + suffix + extension)


def is_media(path : Optional[str]) -> bool:
	return bool(path) and (is_image(path) or is_video(path))


def normalize_path(path : Optional[str]) -> Optional[str]:
	if not path:
		return None

	cleaned = path.strip().strip('"').strip("'")

	if not cleaned:
		return None

	return os.path.abspath(cleaned)


def path_key(path : str) -> str:
	return os.path.normcase(os.path.abspath(path))


def scan_directory(directory_path : str, recursive : bool = False) -> Tuple[List[str], int]:
	root = normalize_path(directory_path)
	media : List[str] = []
	skipped = 0

	if not root or not is_directory(root):
		return media, skipped

	def consider(file_path : str) -> None:
		nonlocal skipped

		if len(media) >= TARGET_LIST_LIMIT:
			return

		if is_media(file_path):
			media.append(os.path.abspath(file_path))
			return

		if is_file(file_path):
			skipped += 1

	if recursive:
		for current_root, directory_names, file_names in os.walk(root):
			directory_names[:] = sorted(name for name in directory_names if not name.startswith(('.', '__')))

			for file_name in sorted(file_names):
				if file_name.startswith(('.', '__')):
					continue

				consider(os.path.join(current_root, file_name))

				if len(media) >= TARGET_LIST_LIMIT:
					return media, skipped
	else:
		for file_name in sorted(os.listdir(root)):
			if file_name.startswith(('.', '__')):
				continue

			file_path = os.path.join(root, file_name)

			if is_directory(file_path):
				continue

			consider(file_path)

	return media, skipped


def append_targets(current : Optional[Sequence[str]], incoming : Optional[Sequence[str]]) -> List[str]:
	merged : List[str] = []
	seen = set()

	for path in list(current or []) + list(incoming or []):
		if not is_media(path):
			continue

		absolute = os.path.abspath(path)
		key = path_key(absolute)

		if key in seen:
			continue

		seen.add(key)
		merged.append(absolute)

		if len(merged) >= TARGET_LIST_LIMIT:
			break

	return merged


def remove_targets(current : Optional[Sequence[str]], selected : Optional[Sequence[str]]) -> List[str]:
	selected_keys = { path_key(path) for path in (selected or []) if path }

	return [ path for path in (current or []) if path and path_key(path) not in selected_keys ]


def session_targets() -> List[str]:
	stored = state_manager.get_item('target_paths')

	if isinstance(stored, list):
		return [ path for path in stored if is_media(path) ]

	return []


def active_targets() -> List[str]:
	stored = session_targets()

	if stored:
		return stored

	target_path = state_manager.get_item('target_path')

	if is_media(target_path):
		return [ target_path ]

	return []


def ensure_session_targets() -> List[str]:
	stored = state_manager.get_item('target_paths')

	if isinstance(stored, list):
		return session_targets()

	target_path = state_manager.get_item('target_path')

	if is_media(target_path):
		paths = [ target_path ]
	else:
		paths = []

	state_manager.set_item('target_paths', paths)
	return paths


def preview_target(paths : Sequence[str], preferred : Optional[str]) -> Optional[str]:
	if not paths:
		return None

	if preferred:
		preferred_key = path_key(preferred)

		for path in paths:
			if path_key(path) == preferred_key:
				return path

	return paths[0]


def neighbor_target(paths : Sequence[str], current : Optional[str], delta : int) -> Optional[str]:
	if not paths:
		return None

	chosen = preview_target(paths, current)
	index = 0

	if chosen:
		chosen_key = path_key(chosen)

		for path_index, path in enumerate(paths):
			if path_key(path) == chosen_key:
				index = path_index
				break

	return paths[(index + delta) % len(paths)]


def thumbnail_cache_dir() -> str:
	temp_path = state_manager.get_item('temp_path') or '.temp'
	cache_dir = os.path.join(temp_path, 'target-thumbs')
	os.makedirs(cache_dir, exist_ok = True)
	return cache_dir


def thumbnail_source(path : str) -> str:
	if is_image(path) or not is_video(path) or not os.path.isfile(path):
		return path

	try:
		stat = os.stat(path)
	except OSError:
		return path

	cache_name = hashlib.sha1((path_key(path) + ':' + str(stat.st_mtime_ns) + ':' + str(stat.st_size)).encode()).hexdigest()[:16] + '.jpg'
	cache_path = os.path.join(thumbnail_cache_dir(), cache_name)

	if os.path.isfile(cache_path) and os.path.getsize(cache_path) > 0:
		return cache_path

	try:
		frame = read_video_frame(path, 0)
	except Exception:
		return path

	if frame is None:
		return path

	thumb = restrict_frame(frame, (240, 240))

	try:
		written = cv2.imwrite(cache_path, thumb)
	except Exception:
		return path

	if written and os.path.isfile(cache_path):
		return cache_path

	return path


def gallery_items(paths : Sequence[str]) -> List[Tuple[str, str]]:
	return [ (thumbnail_source(path), choice_label(path, paths)) for path in paths ]


def choice_label(path : str, paths : Sequence[str]) -> str:
	name = os.path.basename(path)
	names = [ os.path.basename(item) for item in paths ]

	if names.count(name) > 1:
		parent = os.path.basename(os.path.dirname(path))

		if parent:
			return parent + '/' + name

	return name


def output_directory(output_path : Optional[str]) -> Optional[str]:
	if output_path and is_directory(output_path):
		return output_path

	if output_path:
		parent = os.path.dirname(os.path.abspath(output_path))

		if parent and is_directory(parent):
			return parent

	return None


def plan_batch_outputs(output_path : Optional[str], target_paths : Sequence[str], naming_mode : str = 'original', output_tag : Optional[str] = None) -> List[Tuple[str, str]]:
	directory = output_directory(output_path)
	reserved = set()
	pairs : List[Tuple[str, str]] = []

	if not directory:
		return pairs

	for target_path in target_paths:
		if not is_media(target_path):
			continue

		candidate = unique_output_path(directory, target_path, reserved, naming_mode = naming_mode, output_tag = output_tag)

		if not candidate:
			continue

		reserved.add(path_key(candidate))
		pairs.append((os.path.abspath(target_path), candidate))

	return pairs


def unique_output_path(directory : str, target_path : str, reserved : set, naming_mode : str = 'original', output_tag : Optional[str] = None) -> Optional[str]:
	name = get_file_name(target_path)
	extension = get_file_extension(target_path)

	if not name or not extension:
		return None

	suffix = sanitize_output_tag(output_tag) if naming_mode == 'tagged' else ''
	base_name = name + suffix
	candidate = os.path.join(directory, base_name + extension)

	if path_taken(candidate, reserved):
		digest = hashlib.sha1(path_key(target_path).encode('utf-8')).hexdigest()[:8]
		candidate = os.path.join(directory, base_name + '-' + digest + extension)
		index = 2

		while path_taken(candidate, reserved):
			candidate = os.path.join(directory, base_name + '-' + digest + '-' + str(index) + extension)
			index += 1

	return candidate


def path_taken(candidate : str, reserved : set) -> bool:
	return path_key(candidate) in reserved or is_file(candidate)


def build_batch_steps(step_args : Args, target_paths : Sequence[str], output_path : Optional[str], naming_mode : str = 'original', output_tag : Optional[str] = None) -> List[Args]:
	steps : List[Args] = []

	for target_path, planned_output in plan_batch_outputs(output_path, target_paths, naming_mode = naming_mode, output_tag = output_tag):
		step = deepcopy(step_args)
		step['target_path'] = target_path
		step['output_path'] = planned_output
		steps.append(step)

	return steps


def queue_batch_job(steps : Sequence[Args]) -> Optional[str]:
	if not steps:
		return None

	jobs_path = state_manager.get_item('jobs_path')

	if not jobs_path or not job_manager.init_jobs(jobs_path):
		return None

	job_id = job_helper.suggest_job_id('ui')

	if not job_manager.create_job(job_id):
		job_id = job_helper.suggest_job_id('ui-batch')

		if not job_manager.create_job(job_id):
			return None

	for step in steps:
		if not job_manager.add_step(job_id, deepcopy(step)):
			return None

	if not job_manager.submit_job(job_id):
		return None

	return job_id


def find_resumable_batch_job() -> Optional[dict]:
	jobs_path = state_manager.get_item('jobs_path')

	if not jobs_path or not job_manager.init_jobs(jobs_path):
		return None

	candidates = []
	for status in ('failed', 'queued'):
		for job_id in job_manager.find_job_ids(status):
			if not job_id.startswith('ui-'):
				continue
			job_path = job_manager.find_job_path(job_id)
			if not job_path or not os.path.isfile(job_path):
				continue
			steps = job_manager.get_steps(job_id)
			if len(steps) <= 1:
				continue
			completed = sum(1 for step in steps if step.get('status') == 'completed')
			failed = sum(1 for step in steps if step.get('status') == 'failed')
			remaining = len(steps) - completed
			if remaining <= 0:
				continue
			candidates.append((os.path.getmtime(job_path), {
				'job_id': job_id,
				'status': status,
				'completed': completed,
				'failed': failed,
				'remaining': remaining,
				'total': len(steps)
			}))

	if not candidates:
		return None

	candidates.sort(key = lambda item : item[0], reverse = True)
	return candidates[0][1]


def upload_paths(files : object) -> List[str]:
	if not files:
		return []

	items = files if isinstance(files, list) else [ files ]
	paths : List[str] = []

	for item in items:
		path = None

		if isinstance(item, str):
			path = item
		elif isinstance(item, dict):
			path = item.get('path') or item.get('name')
		else:
			path = getattr(item, 'name', None) or getattr(item, 'path', None)

		if path:
			paths.append(path)

	return paths


def remember_targets(paths : Sequence[str], preview : Optional[str]) -> None:
	state_manager.set_item('target_paths', list(paths))

	if preview:
		state_manager.set_item('target_path', preview)
	else:
		state_manager.clear_item('target_path')
