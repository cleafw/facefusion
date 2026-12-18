import os
import sys
import threading
from configparser import ConfigParser
from typing import Any, Dict, List, Optional

import facefusion.choices
from facefusion import logger, state_manager, translator
from facefusion.ai_control import catalog
from facefusion.args import apply_args
from facefusion.download_status import snapshot
from facefusion.filesystem import get_file_extension, get_file_name, is_video, resolve_file_pattern
from facefusion.jobs import job_manager, job_store
from facefusion.metadata import get as get_metadata
from facefusion.process_manager import get_process_state, stop
from facefusion.sanitizer import sanitize_job_id


class ControlError(Exception):
	def __init__(self, message : str, code : str = 'invalid_argument') -> None:
		super().__init__(message)
		self.message = message
		self.code = code


_LOCK = threading.RLock()
_READY = False
_EMBEDDED = False
_TEMPLATE : Optional[Dict[str, Any]] = None
_TOKEN : Optional[str] = None
_SHUTDOWN = threading.Event()
_SESSION : Dict[str, Any] = {}
_SHUTDOWN_HOOK = None


def set_shutdown_hook(hook) -> None:
	global _SHUTDOWN_HOOK

	_SHUTDOWN_HOOK = hook


def set_token(token : Optional[str]) -> None:
	global _TOKEN

	_TOKEN = token or None


def get_token() -> Optional[str]:
	return _TOKEN


def shutdown_requested() -> bool:
	return _SHUTDOWN.is_set()


def wait_for_shutdown(seconds : float) -> None:
	_SHUTDOWN.wait(seconds)


def embedded() -> bool:
	return _EMBEDDED


def _write_state(key : str, value : Any) -> None:
	state_manager.STATE_SET['cli'][key] = value
	state_manager.STATE_SET['ui'][key] = value


def _read_state(key : str) -> Any:
	ui_state = state_manager.STATE_SET.get('ui') or {}
	cli_state = state_manager.STATE_SET.get('cli') or {}

	if _EMBEDDED and key in ui_state:
		return ui_state.get(key)

	if key in cli_state:
		return cli_state.get(key)

	return ui_state.get(key)


def read_value(key : str) -> Any:
	feature = catalog.get_feature(key)

	if feature and feature.get('storage') == 'session':
		if key in _SESSION:
			return _SESSION[key]

		if key == 'ui_theme':
			return _read_theme_file()

		if key == 'preview_frame':
			return _read_state('reference_frame_number')

		return None

	return _read_state(key)


def json_safe(value : Any) -> Any:
	if isinstance(value, tuple):
		return [ json_safe(item) for item in value ]

	if isinstance(value, list):
		return [ json_safe(item) for item in value ]

	if isinstance(value, dict):
		return { str(item_key) : json_safe(item_value) for item_key, item_value in value.items() }

	return value


def _read_theme_file() -> str:
	config_path = _read_state('config_path') or 'facefusion.ini'
	parser = ConfigParser()

	if os.path.exists(config_path):
		parser.read(config_path, encoding = 'utf-8')

	if parser.has_option('uis', 'ui_theme'):
		value = parser.get('uis', 'ui_theme').strip()

		if value in catalog.UI_THEMES:
			return value

	return 'dark'


def _write_ini(section : str, option : str, value : str) -> None:
	config_path = _read_state('config_path') or 'facefusion.ini'
	parser = ConfigParser()

	if os.path.exists(config_path):
		parser.read(config_path, encoding = 'utf-8')

	if not parser.has_section(section):
		parser.add_section(section)

	parser.set(section, option, value)

	with open(config_path, 'w', encoding = 'utf-8') as config_file:
		parser.write(config_file)

	from facefusion import config

	config.get_static_config_parser.cache_clear()


def _load_template(jobs_path : Optional[str]) -> Dict[str, Any]:
	global _TEMPLATE

	if _TEMPLATE is not None:
		args = dict(_TEMPLATE)

		if jobs_path:
			args['jobs_path'] = jobs_path

		return args

	saved_argv = sys.argv
	argv = [ 'facefusion.py', 'headless-run' ]

	if jobs_path:
		argv.extend([ '--jobs-path', jobs_path ])

	sys.argv = argv

	try:
		from facefusion.program import create_program

		program = create_program()
		_TEMPLATE = vars(program.parse_args(argv[1:]))
	finally:
		sys.argv = saved_argv

	return dict(_TEMPLATE)


def bootstrap(jobs_path : Optional[str] = None, force : bool = False) -> None:
	global _READY, _EMBEDDED

	with _LOCK:
		if _READY and not force:
			return

		args = _load_template(jobs_path)
		apply_args(args, state_manager.init_item)
		_write_state('command', 'mcp')
		language = _read_state('language') or 'zh'

		if language not in facefusion.choices.languages:
			language = 'zh'

		_write_state('language', language)
		translator.set_language(language)
		logger.init(_read_state('log_level') or 'info')
		job_manager.init_jobs(_read_state('jobs_path') or jobs_path or '.jobs')
		_SESSION.clear()
		_SHUTDOWN.clear()
		_EMBEDDED = False
		_READY = True


def attach() -> None:
	global _READY, _EMBEDDED

	with _LOCK:
		jobs_path = state_manager.get_item('jobs_path') or '.jobs'
		job_manager.init_jobs(jobs_path)
		language = state_manager.get_item('language') or translator.get_language() or 'zh'

		if language in facefusion.choices.languages:
			translator.set_language(language)

		_SHUTDOWN.clear()
		_EMBEDDED = state_manager.get_item('command') == 'run'
		_READY = True


def ensure_started(jobs_path : Optional[str] = None) -> None:
	if not _READY:
		bootstrap(jobs_path = jobs_path)


def _ensure() -> None:
	if not _READY:
		raise ControlError('AI control session is not ready', 'not_ready')


def _match_choice(value : Any, choices : List[Any]) -> Any:
	if isinstance(value, bool):
		raise ControlError('boolean is not a valid choice for this option')

	for choice in choices:
		if value == choice:
			return choice

		if isinstance(choice, (int, float)) and not isinstance(choice, bool) and isinstance(value, (int, float)):
			if abs(float(value) - float(choice)) < 1e-6:
				return choice

	raise ControlError('value {value} is outside the allowed choices'.format(value = value))


def _coerce(feature : Dict[str, Any], value : Any) -> Any:
	kind = feature['kind']

	if value is None and feature.get('allow_none'):
		return None

	if kind == 'bool':
		if not isinstance(value, bool):
			raise ControlError('expected a boolean')

		return value

	if kind in [ 'text', 'path' ]:
		if not isinstance(value, str):
			raise ControlError('expected a string')

		if value == '' and not feature.get('allow_empty'):
			raise ControlError('empty string is not allowed')

		return value

	if kind == 'path_list':
		if isinstance(value, str):
			value = [ value ]

		if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
			raise ControlError('expected a list of paths')

		if not value and not feature.get('allow_empty'):
			raise ControlError('path list cannot be empty')

		return value

	if kind == 'int_open':
		if isinstance(value, bool) or not isinstance(value, int):
			raise ControlError('expected an integer')

		minimum = feature.get('min')
		maximum = feature.get('max')

		if minimum is not None and value < minimum:
			raise ControlError('value is below the minimum')

		if maximum is not None and value > maximum:
			raise ControlError('value is above the maximum')

		return value

	if kind == 'float_open':
		if isinstance(value, bool) or not isinstance(value, (int, float)):
			raise ControlError('expected a number')

		number = float(value)
		minimum = feature.get('min')
		maximum = feature.get('max')

		if minimum is not None and number < minimum:
			raise ControlError('value is below the minimum')

		if maximum is not None and number > maximum:
			raise ControlError('value is above the maximum')

		return number

	if kind == 'enum':
		return _match_choice(value, catalog.choice_values(feature, read_value))

	if kind in [ 'enum_list', 'int_list' ]:
		if isinstance(value, (str, int)) and not isinstance(value, bool):
			value = [ value ]

		if not isinstance(value, list) or not value:
			raise ControlError('expected a non-empty list')

		if kind == 'enum_list':
			coerced = [ _match_choice(item, catalog.choice_values(feature, read_value)) for item in value ]

			if feature['key'] == 'processors' and len(coerced) != len(set(coerced)):
				raise ControlError('processors cannot contain duplicates')

			return coerced

		coerced_numbers = []

		for item in value:
			if isinstance(item, bool) or not isinstance(item, int):
				raise ControlError('expected a list of integers')

			if feature.get('min') is not None and item < feature['min']:
				raise ControlError('value is below the minimum')

			coerced_numbers.append(item)

		return coerced_numbers

	if kind == 'number_enum':
		return _match_choice(value, catalog.choice_values(feature, read_value))

	if kind == 'int_vector':
		length = int(feature.get('length') or 4)

		if isinstance(value, int) and not isinstance(value, bool):
			value = [ value ] * length

		if not isinstance(value, list) or len(value) != length:
			raise ControlError('expected {length} integers'.format(length = length))

		coerced_vector = []

		for item in value:
			if isinstance(item, bool) or not isinstance(item, int):
				raise ControlError('expected integers')

			coerced_vector.append(_match_choice(item, list(feature.get('choices') or [])))

		return tuple(coerced_vector)

	raise ControlError('unsupported option kind {kind}'.format(kind = kind))


def _align_dependents(key : str) -> None:
	if key == 'face_detector_model':
		feature = catalog.get_feature('face_detector_size')
		choices = catalog.choice_values(feature, read_value)
		current = _read_state('face_detector_size')

		if choices and current not in choices:
			_write_state('face_detector_size', choices[-1])

	if key == 'face_swapper_model':
		feature = catalog.get_feature('face_swapper_pixel_boost')
		choices = catalog.choice_values(feature, read_value)
		current = _read_state('face_swapper_pixel_boost')

		if choices and current not in choices:
			_write_state('face_swapper_pixel_boost', choices[0])

	if key == 'reference_frame_number':
		_SESSION['preview_frame'] = _read_state('reference_frame_number')


def _store(feature : Dict[str, Any], value : Any) -> None:
	key = feature['key']

	if feature.get('storage') == 'session':
		_SESSION[key] = value

		if key == 'preview_frame':
			_write_state('reference_frame_number', value)

		return

	_write_state(key, value)

	if key == 'language' and value:
		translator.set_language(value)

	_align_dependents(key)


def set_option(key : str, value : Any) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		feature = catalog.get_feature(key)

		if feature is None:
			raise ControlError('unknown option {key}'.format(key = key), 'unknown_option')

		coerced = _coerce(feature, value)
		_store(feature, coerced)

		return\
		{
			'ok': True,
			'key': key,
			'value': json_safe(read_value(key))
		}


def set_options(values : Dict[str, Any]) -> Dict[str, Any]:
	if not isinstance(values, dict) or not values:
		raise ControlError('values must be an object')

	changed = []

	for key, value in values.items():
		changed.append(set_option(key, value))

	return\
	{
		'ok': True,
		'changed': changed
	}


def set_language(language : str, persist : bool = False) -> Dict[str, Any]:
	result = set_option('language', language)

	if persist:
		with _LOCK:
			_write_ini('misc', 'language', result['value'])

	result['persisted'] = bool(persist)
	return result


def set_theme(theme : str, persist : bool = False) -> Dict[str, Any]:
	result = set_option('ui_theme', theme)

	if persist:
		with _LOCK:
			_write_ini('uis', 'ui_theme', result['value'])

	result['persisted'] = bool(persist)
	return result


def set_processors(processors : List[str]) -> Dict[str, Any]:
	return set_option('processors', processors)


def set_source(paths : List[str]) -> Dict[str, Any]:
	return set_option('source_paths', paths)


def set_target(path : str) -> Dict[str, Any]:
	return set_option('target_path', path)


def set_output(path : str) -> Dict[str, Any]:
	return set_option('output_path', path)


def set_face_swapper_model(model : str, pixel_boost : Optional[str] = None, weight : Optional[float] = None) -> Dict[str, Any]:
	set_option('face_swapper_model', model)

	if pixel_boost is not None:
		set_option('face_swapper_pixel_boost', pixel_boost)

	if weight is not None:
		set_option('face_swapper_weight', weight)

	return\
	{
		'ok': True,
		'face_swapper_model': read_value('face_swapper_model'),
		'face_swapper_pixel_boost': read_value('face_swapper_pixel_boost'),
		'face_swapper_weight': json_safe(read_value('face_swapper_weight'))
	}


def set_ui(**values : Any) -> Dict[str, Any]:
	provided = { key : value for key, value in values.items() if value is not None }

	if not provided:
		raise ControlError('set_ui needs at least one argument')

	return set_options(provided)


def set_execution(**values : Any) -> Dict[str, Any]:
	provided = { key : value for key, value in values.items() if value is not None }

	if not provided:
		raise ControlError('set_execution needs at least one argument')

	return set_options(provided)


def set_batch_patterns(source_pattern : Optional[str] = None, target_pattern : Optional[str] = None, output_pattern : Optional[str] = None) -> Dict[str, Any]:
	values = {}

	if source_pattern is not None:
		values['source_pattern'] = source_pattern

	if target_pattern is not None:
		values['target_pattern'] = target_pattern

	if output_pattern is not None:
		values['output_pattern'] = output_pattern

	if not values:
		raise ControlError('set_batch_patterns needs at least one pattern')

	return set_options(values)


def list_features(priority : Optional[str] = None) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		items = []

		for feature in catalog.FEATURES:
			if priority and feature['priority'] != priority:
				continue

			items.append(catalog.public_feature(feature, read_value, False))

		return\
		{
			'ok': True,
			'count': len(items),
			'features': items
		}


def list_choices(key : str) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		feature = catalog.get_feature(key)

		if feature is None:
			raise ControlError('unknown option {key}'.format(key = key), 'unknown_option')

		payload = catalog.public_feature(feature, read_value, True)
		payload['ok'] = True
		return payload


def get_state(keys : Optional[List[str]] = None) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		selected = keys or [ feature['key'] for feature in catalog.FEATURES ]

		if not isinstance(selected, list):
			raise ControlError('keys must be a list')

		values = {}

		for key in selected:
			if catalog.get_feature(key) is None:
				raise ControlError('unknown option {key}'.format(key = key), 'unknown_option')

			values[key] = json_safe(read_value(key))

		return\
		{
			'ok': True,
			'embedded': _EMBEDDED,
			'values': values
		}


def get_status() -> Dict[str, Any]:
	with _LOCK:
		_ensure()

		return\
		{
			'ok': True,
			'name': get_metadata('name'),
			'version': get_metadata('version'),
			'embedded': _EMBEDDED,
			'command': _read_state('command'),
			'language': read_value('language'),
			'ui_theme': read_value('ui_theme'),
			'ui_workflow': read_value('ui_workflow'),
			'processors': json_safe(read_value('processors')),
			'source_paths': json_safe(read_value('source_paths')),
			'target_path': read_value('target_path'),
			'output_path': read_value('output_path'),
			'jobs_path': _read_state('jobs_path'),
			'process_state': get_process_state(),
			'download': snapshot(),
			'shutdown': _SHUTDOWN.is_set()
		}


def get_download_status() -> Dict[str, Any]:
	with _LOCK:
		_ensure()

		return\
		{
			'ok': True,
			'download': snapshot(),
			'download_scope': read_value('download_scope'),
			'download_providers': json_safe(read_value('download_providers'))
		}


def _step_args(overrides : Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
	if overrides:
		set_options(overrides)

	keys = []

	for key in job_store.get_step_keys():
		if key not in keys:
			keys.append(key)

	return { key : json_safe(read_value(key)) for key in keys }


def _media_plan() -> Dict[str, Any]:
	processors = list(read_value('processors') or [])
	sources = list(read_value('source_paths') or [])
	target = read_value('target_path')
	output = read_value('output_path')
	problems = []

	if 'face_swapper' in processors or 'lip_syncer' in processors:
		if not sources:
			problems.append('source_paths')
		else:
			for source_path in sources:
				if not os.path.isfile(source_path):
					problems.append(source_path)

	if not target or not os.path.isfile(str(target)):
		problems.append(target or 'target_path')

	if not output:
		problems.append('output_path')

	detected = 'image-to-video' if target and is_video(str(target)) else 'image-to-image'
	selected = read_value('workflow_mode') or 'auto'

	return\
	{
		'processors': processors,
		'source_paths': sources,
		'target_path': target,
		'output_path': output,
		'workflow_mode': selected,
		'detected_workflow_mode': detected,
		'effective_workflow_mode': detected if selected == 'auto' else selected,
		'problems': problems,
		'ready': not problems
	}


def plan_preview() -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		plan = _media_plan()
		plan.update(
		{
			'ok': True,
			'executed': False,
			'preview_mode': read_value('preview_mode'),
			'preview_resolution': read_value('preview_resolution'),
			'preview_frame': read_value('preview_frame')
		})
		return plan


def plan_batch() -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		source_pattern = read_value('source_pattern') or ''
		target_pattern = read_value('target_pattern') or ''
		output_pattern = read_value('output_pattern') or ''
		source_paths = resolve_file_pattern(source_pattern) if source_pattern else []
		target_paths = resolve_file_pattern(target_pattern) if target_pattern else []
		steps = []
		error = None

		pairs = []

		if source_paths and target_paths:
			for source_path in source_paths:
				for target_path in target_paths:
					pairs.append((source_path, target_path))
		elif target_paths:
			for target_path in target_paths:
				pairs.append((None, target_path))

		for index, (source_path, target_path) in enumerate(pairs):
			try:
				output_path = output_pattern.format(
					index = index,
					source_name = get_file_name(source_path) if source_path else '',
					target_name = get_file_name(target_path),
					target_extension = get_file_extension(target_path)
				)
			except (AttributeError, KeyError, ValueError):
				error = 'output_pattern cannot be formatted'
				break

			step =\
			{
				'index': index,
				'target_path': target_path,
				'output_path': output_path
			}

			if source_path:
				step['source_paths'] = [ source_path ]

			steps.append(step)

		return\
		{
			'ok': error is None,
			'executed': False,
			'source_pattern': source_pattern,
			'target_pattern': target_pattern,
			'output_pattern': output_pattern,
			'source_paths': source_paths,
			'target_paths': target_paths,
			'steps': steps,
			'error': error
		}


def run_instant(dry_run : bool = False) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		plan = _media_plan()
		step_args = _step_args()
		plan['step_args'] = step_args
		plan['dry_run'] = bool(dry_run)

		if dry_run:
			plan['ok'] = True
			plan['executed'] = False
			return plan

		if not plan['ready']:
			raise ControlError('instant run is missing inputs: {problems}'.format(problems = ', '.join(plan['problems'])), 'not_ready')

		from facefusion.core import process_step
		from facefusion.jobs import job_helper, job_runner

		job_manager.init_jobs(_read_state('jobs_path') or '.jobs')
		job_id = job_helper.suggest_job_id('ai')
		ran = job_manager.create_job(job_id) and job_manager.add_step(job_id, step_args) and job_manager.submit_job(job_id) and job_runner.run_job(job_id, process_step)
		plan['ok'] = bool(ran)
		plan['executed'] = True
		plan['job_id'] = job_id
		return plan


def run_batch(dry_run : bool = False) -> Dict[str, Any]:
	plan = plan_batch()
	plan['dry_run'] = bool(dry_run)

	if dry_run:
		plan['executed'] = False
		return plan

	if not plan.get('ok') or not plan.get('steps'):
		raise ControlError(plan.get('error') or 'batch plan is empty', 'not_ready')

	from facefusion.core import process_batch

	with _LOCK:
		args = _step_args()
		args.update(
		{
			'source_pattern': read_value('source_pattern'),
			'target_pattern': read_value('target_pattern'),
			'output_pattern': read_value('output_pattern')
		})
		for key in job_store.get_job_keys():
			if key not in args:
				args[key] = json_safe(read_value(key))

		job_manager.init_jobs(_read_state('jobs_path') or '.jobs')
		plan['executed'] = True
		plan['ok'] = process_batch(args) == 0
		return plan


def stop_processing() -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		stop()

		return\
		{
			'ok': True,
			'process_state': get_process_state()
		}


def clear_temp() -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		from facefusion.temp_helper import clear_temp_directory

		target = _read_state('target_path')
		cleared = bool(target) and clear_temp_directory(str(target))

		return\
		{
			'ok': True,
			'cleared': bool(cleared),
			'target_path': target
		}


def _require_job_id(job_id : str) -> str:
	if not isinstance(job_id, str) or not job_id:
		raise ControlError('job_id is required')

	return sanitize_job_id(job_id)


def list_jobs(status : Optional[str] = None) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		job_manager.init_jobs(_read_state('jobs_path') or '.jobs')
		statuses = [ status ] if status else list(facefusion.choices.job_statuses)

		if status and status not in facefusion.choices.job_statuses:
			raise ControlError('unknown job status')

		jobs = {}

		for job_status in statuses:
			jobs[job_status] = json_safe(job_manager.find_jobs(job_status))

		return\
		{
			'ok': True,
			'jobs': jobs
		}


def create_job(job_id : str) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		job_id = _require_job_id(job_id)
		job_manager.init_jobs(_read_state('jobs_path') or '.jobs')
		created = job_manager.create_job(job_id)

		if not created:
			raise ControlError('job was not created', 'job_error')

		_write_state('job_id', job_id)

		return\
		{
			'ok': True,
			'job_id': job_id,
			'status': 'drafted'
		}


def add_job_step(job_id : str, values : Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		job_id = _require_job_id(job_id)
		step_args = _step_args(values or {})
		added = job_manager.add_step(job_id, step_args)

		if not added:
			raise ControlError('step was not added', 'job_error')

		return\
		{
			'ok': True,
			'job_id': job_id,
			'step_total': job_manager.count_step_total(job_id)
		}


def remix_job_step(job_id : str, step_index : int, values : Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		job_id = _require_job_id(job_id)
		step_args = _step_args(values or {})
		remixed = job_manager.remix_step(job_id, int(step_index), step_args)

		if not remixed:
			raise ControlError('step was not remixed', 'job_error')

		return\
		{
			'ok': True,
			'job_id': job_id,
			'step_total': job_manager.count_step_total(job_id)
		}


def insert_job_step(job_id : str, step_index : int, values : Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		job_id = _require_job_id(job_id)
		step_args = _step_args(values or {})
		inserted = job_manager.insert_step(job_id, int(step_index), step_args)

		if not inserted:
			raise ControlError('step was not inserted', 'job_error')

		return\
		{
			'ok': True,
			'job_id': job_id,
			'step_total': job_manager.count_step_total(job_id)
		}


def remove_job_step(job_id : str, step_index : int) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		job_id = _require_job_id(job_id)
		removed = job_manager.remove_step(job_id, int(step_index))

		if not removed:
			raise ControlError('step was not removed', 'job_error')

		return\
		{
			'ok': True,
			'job_id': job_id,
			'step_total': job_manager.count_step_total(job_id)
		}


def submit_job(job_id : str) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		job_id = _require_job_id(job_id)
		submitted = job_manager.submit_job(job_id)

		if not submitted:
			raise ControlError('job was not submitted', 'job_error')

		return\
		{
			'ok': True,
			'job_id': job_id,
			'status': 'queued'
		}


def submit_jobs(halt_on_error : bool = False) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		submitted = job_manager.submit_jobs(bool(halt_on_error))

		return\
		{
			'ok': bool(submitted),
			'jobs': json_safe(job_manager.find_jobs('queued'))
		}


def delete_job(job_id : str) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		job_id = _require_job_id(job_id)
		deleted = job_manager.delete_job(job_id)

		if not deleted:
			raise ControlError('job was not deleted', 'job_error')

		return\
		{
			'ok': True,
			'job_id': job_id
		}


def delete_jobs(halt_on_error : bool = False, confirm : bool = False) -> Dict[str, Any]:
	if not confirm:
		raise ControlError('delete_jobs requires confirm=true', 'confirmation_required')

	with _LOCK:
		_ensure()
		deleted = job_manager.delete_jobs(bool(halt_on_error))

		return\
		{
			'ok': bool(deleted)
		}


def _job_dry_run(action : str, job_id : Optional[str], status : str) -> Dict[str, Any]:
	job_manager.init_jobs(_read_state('jobs_path') or '.jobs')
	identifiers = job_manager.find_job_ids(status)

	if job_id:
		job_id = _require_job_id(job_id)

	return\
	{
		'ok': True,
		'action': action,
		'dry_run': True,
		'executed': False,
		'job_id': job_id,
		'matches': job_id in identifiers if job_id else identifiers,
		'status': status
	}


def run_job(job_id : str, dry_run : bool = False) -> Dict[str, Any]:
	with _LOCK:
		_ensure()

		if dry_run:
			return _job_dry_run('run_job', job_id, 'queued')

		from facefusion.core import process_step
		from facefusion.jobs import job_runner

		job_id = _require_job_id(job_id)
		ran = job_runner.run_job(job_id, process_step)

		return\
		{
			'ok': bool(ran),
			'executed': True,
			'job_id': job_id
		}


def run_jobs(dry_run : bool = False, halt_on_error : bool = False) -> Dict[str, Any]:
	with _LOCK:
		_ensure()

		if dry_run:
			return _job_dry_run('run_jobs', None, 'queued')

		from facefusion.core import process_step
		from facefusion.jobs import job_runner

		ran = job_runner.run_jobs(process_step, bool(halt_on_error))

		return\
		{
			'ok': bool(ran),
			'executed': True
		}


def retry_job(job_id : str, dry_run : bool = False) -> Dict[str, Any]:
	with _LOCK:
		_ensure()

		if dry_run:
			return _job_dry_run('retry_job', job_id, 'failed')

		from facefusion.core import process_step
		from facefusion.jobs import job_runner

		job_id = _require_job_id(job_id)
		ran = job_runner.retry_job(job_id, process_step)

		return\
		{
			'ok': bool(ran),
			'executed': True,
			'job_id': job_id
		}


def retry_jobs(dry_run : bool = False, halt_on_error : bool = False) -> Dict[str, Any]:
	with _LOCK:
		_ensure()

		if dry_run:
			return _job_dry_run('retry_jobs', None, 'failed')

		from facefusion.core import process_step
		from facefusion.jobs import job_runner

		ran = job_runner.retry_jobs(process_step, bool(halt_on_error))

		return\
		{
			'ok': bool(ran),
			'executed': True
		}


def download_models(download_scope : Optional[str] = None, download_providers : Optional[List[str]] = None, execute : bool = False) -> Dict[str, Any]:
	if download_scope is not None:
		set_option('download_scope', download_scope)

	if download_providers is not None:
		set_option('download_providers', download_providers)

	payload =\
	{
		'ok': True,
		'executed': False,
		'download_scope': read_value('download_scope'),
		'download_providers': json_safe(read_value('download_providers'))
	}

	if not execute:
		return payload

	from facefusion.core import download_models as run_download

	payload['executed'] = True
	payload['ok'] = bool(run_download(read_value('download_scope')))
	payload['download'] = snapshot()
	return payload


def quit(terminate_app : bool = False) -> Dict[str, Any]:
	with _LOCK:
		_ensure()
		_SHUTDOWN.set()

		if terminate_app:
			from facefusion.uis.components.quit import request_shutdown

			request_shutdown()
		elif _SHUTDOWN_HOOK:
			_SHUTDOWN_HOOK()

		return\
		{
			'ok': True,
			'shutdown': True,
			'terminate_app': bool(terminate_app)
		}


def read_resource(uri : str) -> Dict[str, Any]:
	if uri == 'facefusion://status':
		return get_status()

	if uri == 'facefusion://state':
		return get_state()

	if uri == 'facefusion://features':
		return list_features()

	if uri == 'facefusion://jobs':
		return list_jobs()

	raise ControlError('unknown resource {uri}'.format(uri = uri), 'unknown_resource')
