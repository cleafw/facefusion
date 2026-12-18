import time
from html import escape
from typing import Any, Dict

from facefusion import translator

_FILE_NAMES : Dict[int, str] = {}
_STATUS : Dict[str, Any] =\
{
	'active': False,
	'kind': 'idle',
	'label': '',
	'file_name': '',
	'current': 0,
	'total': 0,
	'unit': '',
	'updated_at': 0.0
}


def bind_file_name(progress : Any, file_name : str) -> None:
	_FILE_NAMES[id(progress)] = file_name


def clear_file_name(progress : Any) -> None:
	_FILE_NAMES.pop(id(progress), None)


def observe_tqdm(progress : Any) -> None:
	total = getattr(progress, 'total', None)
	current = getattr(progress, 'n', 0) or 0
	_STATUS['active'] = True
	_STATUS['kind'] = 'download' if _FILE_NAMES.get(id(progress)) else 'task'
	_STATUS['label'] = getattr(progress, 'desc', '') or ''
	_STATUS['file_name'] = _FILE_NAMES.get(id(progress), '')
	_STATUS['current'] = int(current)
	_STATUS['total'] = int(total) if total else 0
	_STATUS['unit'] = getattr(progress, 'unit', '') or ''
	_STATUS['updated_at'] = time.time()


def set_label(label : str) -> None:
	_STATUS['active'] = True
	_STATUS['kind'] = 'note'
	_STATUS['label'] = label
	_STATUS['file_name'] = ''
	_STATUS['current'] = 0
	_STATUS['total'] = 0
	_STATUS['unit'] = ''
	_STATUS['updated_at'] = time.time()


def finish(label : str) -> None:
	_STATUS['active'] = False
	_STATUS['kind'] = 'done'
	_STATUS['label'] = label
	_STATUS['file_name'] = ''
	_STATUS['current'] = 1
	_STATUS['total'] = 1
	_STATUS['unit'] = ''
	_STATUS['updated_at'] = time.time()


def reset() -> None:
	_FILE_NAMES.clear()
	_STATUS.update(
	{
		'active': False,
		'kind': 'idle',
		'label': '',
		'file_name': '',
		'current': 0,
		'total': 0,
		'unit': '',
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
	title = file_name or label

	if total > 0:
		percent = max(0, min(100, int(current * 100 / total)))
		detail = format_amount(current, total, unit)
		text = title + ' · ' + str(percent) + '% · ' + detail
		bar = '<div class="ff-task-track"><div class="ff-task-bar" style="width:' + str(percent) + '%"></div></div>'
	else:
		text = title
		bar = '<div class="ff-task-track"><div class="ff-task-bar ff-task-bar-busy"></div></div>'

	return '<div class="ff-task"><div class="ff-task-label">' + escape(text) + '</div>' + bar + '</div>'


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
		'updated_at': 0.0
	}
