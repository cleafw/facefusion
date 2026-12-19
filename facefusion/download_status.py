import threading
import time
from html import escape
from typing import Any, Dict, Optional

from facefusion import translator

_REVISION_LOCK = threading.Lock()
_STATUS_LOCK = threading.RLock()
_MODELS_REVISION = 0
_MIN_DOWNLOAD_GENERATION = 0
_FILE_NAMES : Dict[int, str] = {}
_RATE : Dict[str, Any] =\
{
	'n': 0.0,
	't': 0.0,
	'rate': 0.0,
	'file_name': '',
	'unit': ''
}
_STATUS : Dict[str, Any] =\
{
	'active': False,
	'kind': 'idle',
	'label': '',
	'file_name': '',
	'current': 0,
	'total': 0,
	'unit': '',
	'rate': 0.0,
	'queue_index': 0,
	'queue_total': 0,
	'step_label': '',
	'updated_at': 0.0
}


def bind_file_name(progress : Any, file_name : str) -> None:
	_FILE_NAMES[id(progress)] = file_name


def clear_file_name(progress : Any) -> None:
	_FILE_NAMES.pop(id(progress), None)


def set_queue(index : int, total : int, step_label : str = '', generation : Optional[int] = None) -> None:
	with _STATUS_LOCK:
		if generation is not None and generation < _MIN_DOWNLOAD_GENERATION:
			return
		_STATUS['queue_index'] = int(index)
		_STATUS['queue_total'] = int(total)
		_STATUS['step_label'] = step_label or ''
		_STATUS['active'] = True
		_STATUS['kind'] = 'download'
		_STATUS['label'] = step_label or ''
		_STATUS['file_name'] = ''
		_STATUS['current'] = 0
		_STATUS['total'] = 0
		_STATUS['unit'] = ''
		_STATUS['rate'] = 0.0
		_STATUS['updated_at'] = time.time()


def start_file(file_name : str, generation : Optional[int] = None) -> None:
	with _STATUS_LOCK:
		if generation is not None and generation < _MIN_DOWNLOAD_GENERATION:
			return
		_reset_rate(file_name)
		_STATUS['active'] = True
		_STATUS['kind'] = 'download'
		_STATUS['label'] = ''
		_STATUS['file_name'] = file_name
		_STATUS['current'] = 0
		_STATUS['total'] = 0
		_STATUS['unit'] = 'B'
		_STATUS['rate'] = 0.0
		_STATUS['updated_at'] = time.time()


def cancel_pending(file_name : str) -> None:
	with _STATUS_LOCK:
		if _STATUS.get('file_name') == file_name and not int(_STATUS.get('total') or 0):
			kept_index = int(_STATUS.get('queue_index') or 0)
			kept_total = int(_STATUS.get('queue_total') or 0)
			kept_label = _STATUS.get('step_label') or ''
			reset()
			if kept_total:
				set_queue(kept_index, kept_total, kept_label)


def observe_tqdm(progress : Any, generation : Optional[int] = None) -> None:
	with _STATUS_LOCK:
		if generation is not None and generation < _MIN_DOWNLOAD_GENERATION:
			return
		total = getattr(progress, 'total', None)
		current = int(getattr(progress, 'n', 0) or 0)
		file_name = _FILE_NAMES.get(id(progress), '')
		desc = getattr(progress, 'desc', '') or ''
		if not file_name and not total and desc == translator.get('downloading'):
			return
		_STATUS['active'] = True
		_STATUS['kind'] = 'download' if file_name else 'task'
		_STATUS['label'] = desc
		_STATUS['file_name'] = file_name
		_STATUS['current'] = current
		_STATUS['total'] = int(total) if total else 0
		unit = getattr(progress, 'unit', '') or ''
		_STATUS['unit'] = unit
		_STATUS['rate'] = _update_rate(file_name, current, unit)
		_STATUS['updated_at'] = time.time()


def set_label(label : str) -> None:
	_STATUS['active'] = True
	_STATUS['kind'] = 'note'
	_STATUS['label'] = label
	_STATUS['file_name'] = ''
	_STATUS['current'] = 0
	_STATUS['total'] = 0
	_STATUS['unit'] = ''
	_STATUS['rate'] = 0.0
	_STATUS['queue_index'] = 0
	_STATUS['queue_total'] = 0
	_STATUS['step_label'] = ''
	_STATUS['updated_at'] = time.time()


def finish(label : str) -> None:
	_STATUS['active'] = False
	_STATUS['kind'] = 'done'
	_STATUS['label'] = label
	_STATUS['file_name'] = ''
	_STATUS['current'] = 1
	_STATUS['total'] = 1
	_STATUS['unit'] = ''
	_STATUS['rate'] = 0.0
	_STATUS['queue_index'] = 0
	_STATUS['queue_total'] = 0
	_STATUS['step_label'] = ''
	_STATUS['updated_at'] = time.time()


def bump_models_revision() -> int:
	global _MODELS_REVISION

	with _REVISION_LOCK:
		_MODELS_REVISION += 1
		return _MODELS_REVISION


def get_models_revision() -> int:
	with _REVISION_LOCK:
		return _MODELS_REVISION


def cancel(label : Optional[str] = None, min_generation : Optional[int] = None) -> None:
	global _MIN_DOWNLOAD_GENERATION

	with _STATUS_LOCK:
		if min_generation is not None and int(min_generation) > _MIN_DOWNLOAD_GENERATION:
			_MIN_DOWNLOAD_GENERATION = int(min_generation)
		reset()
		if label:
			set_label(label)


def reset() -> None:
	_FILE_NAMES.clear()
	_reset_rate()
	_STATUS.update(
	{
		'active': False,
		'kind': 'idle',
		'label': '',
		'file_name': '',
		'current': 0,
		'total': 0,
		'unit': '',
		'rate': 0.0,
		'queue_index': 0,
		'queue_total': 0,
		'step_label': '',
		'updated_at': 0.0
	})


def snapshot() -> Dict[str, Any]:
	data = dict(_STATUS)
	updated_at = float(data.get('updated_at') or 0)

	if not updated_at:
		return _idle_state()

	age = time.time() - updated_at
	total = int(data.get('total') or 0)
	current = int(data.get('current') or 0)
	finished = bool(total) and current >= total

	if data.get('kind') == 'done' or (data.get('active') and finished):
		if age > 6:
			return _idle_state()
		data['kind'] = 'done'
		data['active'] = False
		return data

	if data.get('kind') == 'note' and age > 8:
		return _idle_state()

	return data


def render_progress_markup() -> str:
	data = snapshot()
	kind = data.get('kind') or 'idle'

	if kind == 'idle':
		text = translator.get('uis.task_idle') or 'Idle'
		return '<div class="ff-task ff-task-idle"><div class="ff-task-label">' + escape(text) + '</div></div>'

	if kind == 'done':
		text = data.get('label') or translator.get('uis.download_finished') or ''
		return '<div class="ff-task ff-task-done"><div class="ff-task-label">' + escape(text) + '</div><div class="ff-task-track"><div class="ff-task-bar" style="width:100%"></div></div></div>'

	label = data.get('label') or ''
	file_name = data.get('file_name') or ''
	current = int(data.get('current') or 0)
	total = int(data.get('total') or 0)
	unit = data.get('unit') or ''
	queue_total = int(data.get('queue_total') or 0)
	queue_index = int(data.get('queue_index') or 0)
	step_name = data.get('step_label') or ''
	title_parts = []

	if queue_total:
		title_parts.append(str(queue_index) + '/' + str(queue_total))
	if step_name:
		title_parts.append(step_name)
	if file_name and file_name != step_name:
		title_parts.append(file_name)
	elif label and label != step_name:
		title_parts.append(label)

	title = ' · '.join(title_parts)

	if total > 0:
		percent = max(0, min(100, int(current * 100 / total)))
		parts = [ title, str(percent) + '%', format_amount(current, total, unit) ]
		updated_at = float(data.get('updated_at') or 0)
		stale_task = kind == 'task' and current < total and updated_at > 0 and (time.time() - updated_at) > 15
		too_few_frames = unit == 'frame' and current < 2
		effective_rate = 0.0 if (stale_task or too_few_frames) else float(data.get('rate') or 0)
		speed = format_speed(effective_rate, unit)
		eta = format_eta(current, total, effective_rate)
		if speed:
			parts.append(speed)
		if eta:
			parts.append(eta)
		text = ' · '.join(part for part in parts if part)
		bar = '<div class="ff-task-track"><div class="ff-task-bar" style="width:' + str(percent) + '%"></div></div>'
	else:
		text = title
		bar = '<div class="ff-task-track"><div class="ff-task-bar ff-task-bar-busy"></div></div>'

	live_classes = 'ff-task ff-task-live ff-task-download-live' if kind == 'download' else 'ff-task ff-task-live'
	return '<div class="' + live_classes + '"><div class="ff-task-label">' + escape(text) + '</div>' + bar + '</div>'


def format_speed(rate : float, unit : str) -> str:
	if rate <= 0:
		return ''

	if unit == 'B':
		if rate >= 1048576:
			return '{value:.1f} MB/s'.format(value = rate / 1048576)
		if rate >= 1024:
			return '{value:.0f} KB/s'.format(value = rate / 1024)
		return '{value:.0f} B/s'.format(value = rate)

	suffix = (' ' + unit) if unit else ''
	return '{value:.1f}{suffix}/s'.format(value = rate, suffix = suffix)


def format_eta(current : int, total : int, rate : float) -> str:
	if rate <= 0 or total <= current:
		return ''

	seconds = int((total - current) / rate)
	hours, remainder = divmod(seconds, 3600)
	minutes, secs = divmod(remainder, 60)
	prefix = translator.get('uis.download_eta') or 'ETA'

	if hours:
		clock = '{hours:d}:{minutes:02d}:{secs:02d}'.format(hours = hours, minutes = minutes, secs = secs)
	else:
		clock = '{minutes:02d}:{secs:02d}'.format(minutes = minutes, secs = secs)

	return prefix + ' ' + clock


def format_amount(current : int, total : int, unit : str) -> str:
	if unit == 'B':
		return '{current:.1f}/{total:.1f} MB'.format(current = current / 1048576, total = total / 1048576)
	if unit:
		return str(current) + '/' + str(total) + ' ' + unit
	return str(current) + '/' + str(total)


def _idle_state() -> Dict[str, Any]:
	return\
	{
		'active': False,
		'kind': 'idle',
		'label': '',
		'file_name': '',
		'current': 0,
		'total': 0,
		'unit': '',
		'rate': 0.0,
		'queue_index': 0,
		'queue_total': 0,
		'step_label': '',
		'updated_at': 0.0
	}


def _reset_rate(file_name : str = '', unit : str = '') -> None:
	_RATE['n'] = 0.0
	_RATE['t'] = 0.0
	_RATE['rate'] = 0.0
	_RATE['file_name'] = file_name
	_RATE['unit'] = unit


def _update_rate(file_name : str, current : int, unit : str = '') -> float:
	now = time.time()
	previous_n = float(_RATE.get('n') or 0)
	previous_t = float(_RATE.get('t') or 0)

	if _RATE.get('file_name') != file_name or (_RATE.get('unit') and _RATE.get('unit') != unit) or not previous_t or current < previous_n:
		_reset_rate(file_name, unit)
		_RATE['n'] = float(current)
		_RATE['t'] = now
		return 0.0

	if not _RATE.get('unit') and unit:
		_RATE['unit'] = unit

	if unit == 'frame' and current < 2:
		return 0.0

	rate = float(_RATE.get('rate') or 0)
	min_window = 0.5 if unit == 'frame' else 0.15

	if previous_t and now - previous_t >= min_window and current > previous_n:
		sample = (current - previous_n) / (now - previous_t)
		rate = sample if rate <= 0 else (rate * 0.65 + sample * 0.35)
		_RATE['rate'] = rate
		_RATE['n'] = float(current)
		_RATE['t'] = now

	return rate
