import os
import threading
from types import ModuleType
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from facefusion import face_detector, face_landmarker, face_masker, state_manager, translator, voice_extractor
from facefusion.download import skip_url_resolution
from facefusion.processors.core import load_processor_module

_CACHE_LOCK = threading.Lock()
_MODULE_FILE_CACHE : Dict[str, Dict[str, Tuple[List[str], List[str]]]] = {}

_REGISTRY_LOCK = threading.Lock()
_MODEL_DROPDOWNS : Dict[str, Tuple[Any, Callable[[], Any]]] = {}
_MODEL_PREPARE_EVENTS : Dict[str, Tuple[Any, Any]] = {}

PROCESSOR_MODEL_KEYS : Dict[str, str] =\
{
	'age_modifier': 'age_modifier_model',
	'background_remover': 'background_remover_model',
	'deep_swapper': 'deep_swapper_model',
	'expression_restorer': 'expression_restorer_model',
	'face_editor': 'face_editor_model',
	'face_enhancer': 'face_enhancer_model',
	'face_swapper': 'face_swapper_model',
	'frame_colorizer': 'frame_colorizer_model',
	'frame_enhancer': 'frame_enhancer_model',
	'lip_syncer': 'lip_syncer_model'
}


def clear_model_paths_cache() -> None:
	with _CACHE_LOCK:
		_MODULE_FILE_CACHE.clear()


def _extract_module_file_map(module : ModuleType) -> Dict[str, Tuple[List[str], List[str]]]:
	module_name = getattr(module, '__name__', str(module))
	is_deep_swapper = module_name.endswith('deep_swapper.core')

	if not is_deep_swapper:
		with _CACHE_LOCK:
			cached = _MODULE_FILE_CACHE.get(module_name)
		if cached is not None:
			return cached

	creator = getattr(module, 'create_static_model_set', None)
	if creator is None:
		return {}

	raw_creator = getattr(creator, '__wrapped__', creator)
	with skip_url_resolution():
		model_set = raw_creator('full') or {}

	file_map : Dict[str, Tuple[List[str], List[str]]] = {}
	for model_key, model_options in model_set.items():
		if not isinstance(model_options, dict):
			continue
		sources = model_options.get('sources') or {}
		hashes = model_options.get('hashes') or {}
		source_paths = [ entry.get('path') for entry in sources.values() if isinstance(entry, dict) and entry.get('path') ]
		hash_paths = [ entry.get('path') for entry in hashes.values() if isinstance(entry, dict) and entry.get('path') ]
		file_map[model_key] = (source_paths, hash_paths)

	if not is_deep_swapper:
		with _CACHE_LOCK:
			_MODULE_FILE_CACHE[module_name] = file_map

	return file_map


def _expand_model_keys(module : ModuleType, model_name : str, model_group : Optional[str] = None) -> List[str]:
	module_name = getattr(module, '__name__', '')

	if module_name == 'facefusion.face_detector':
		if model_name == 'many':
			return [ 'retinaface', 'scrfd', 'yolo_face', 'yunet' ]
		return [ model_name ]

	if module_name == 'facefusion.face_landmarker':
		if model_name == 'many':
			return [ '2dfan4', 'peppa_wutz', 'fan_68_5' ]
		return [ model_name, 'fan_68_5' ]

	if module_name == 'facefusion.face_masker':
		if model_name == 'many' or model_group == 'face_occluder' and model_name == 'many':
			return [ 'xseg_1', 'xseg_2', 'xseg_3' ]
		return [ model_name ]

	return [ model_name ]


def get_model_required_files(module : ModuleType, model_name : str, model_group : Optional[str] = None) -> Tuple[List[str], List[str]]:
	file_map = _extract_module_file_map(module)
	source_paths : List[str] = []
	hash_paths : List[str] = []

	for key in _expand_model_keys(module, model_name, model_group):
		entry = file_map.get(key)
		if not entry:
			continue
		for path in entry[0]:
			if path not in source_paths:
				source_paths.append(path)
		for path in entry[1]:
			if path not in hash_paths:
				hash_paths.append(path)

	return source_paths, hash_paths


def _file_is_ready(file_path : str) -> bool:
	try:
		return os.path.isfile(file_path) and os.path.getsize(file_path) > 0
	except OSError:
		return False


def is_model_available(module : ModuleType, model_name : Optional[str], model_group : Optional[str] = None) -> bool:
	if not model_name:
		return False

	source_paths, hash_paths = get_model_required_files(module, model_name, model_group)
	if not source_paths:
		return False

	return all(_file_is_ready(path) for path in source_paths) and all(_file_is_ready(path) for path in hash_paths)


def first_missing_file_name(module : ModuleType, model_name : Optional[str], model_group : Optional[str] = None) -> Optional[str]:
	if not model_name:
		return None

	source_paths, hash_paths = get_model_required_files(module, model_name, model_group)
	for path in source_paths:
		if not _file_is_ready(path):
			return os.path.basename(path)
	for path in hash_paths:
		if not _file_is_ready(path):
			return os.path.basename(path)
	return None


def is_processor_ready(processor_id : str) -> bool:
	state_key = PROCESSOR_MODEL_KEYS.get(processor_id)
	if not state_key:
		return True

	model_name = state_manager.get_item(state_key)
	if not model_name:
		return True

	processor_module = load_processor_module(processor_id)
	if not processor_module:
		return False

	return is_model_available(processor_module, model_name)


def are_common_models_ready() -> bool:
	detector_model = state_manager.get_item('face_detector_model')
	if detector_model and not is_model_available(face_detector, detector_model):
		return False

	landmarker_model = state_manager.get_item('face_landmarker_model')
	if landmarker_model and not is_model_available(face_landmarker, landmarker_model):
		return False

	occluder_model = state_manager.get_item('face_occluder_model')
	if occluder_model and not is_model_available(face_masker, occluder_model, 'face_occluder'):
		return False

	parser_model = state_manager.get_item('face_parser_model')
	if parser_model and not is_model_available(face_masker, parser_model, 'face_parser'):
		return False

	return True


def status_badge(available : bool) -> str:
	key = 'uis.model_status_local' if available else 'uis.model_status_remote'
	fallback = ('已下载' if available else '需下载') if translator.get_language() == 'zh' else ('Local' if available else 'Download')
	text = translator.get(key) or fallback
	return '[' + text + ']'


def format_model_choice_label(model_name : str, available : bool, note : Optional[str] = None) -> str:
	badge = status_badge(available)

	if note and translator.get_language() == 'zh':
		return badge + ' ' + model_name + '（' + note + '）'
	if note:
		return badge + ' ' + model_name + ' (' + note + ')'
	return badge + ' ' + model_name


def build_model_choices(models : Sequence[str], module : ModuleType, locale_module : Optional[str] = None, model_group : Optional[str] = None, sort_local_first : bool = True) -> List[Tuple[str, str]]:
	local_choices : List[Tuple[str, str]] = []
	remote_choices : List[Tuple[str, str]] = []

	for model_name in models:
		available = is_model_available(module, model_name, model_group)
		note = translator.get('help.model_notes.' + model_name, locale_module) if locale_module else None
		item = (format_model_choice_label(model_name, available, note), model_name)
		if sort_local_first:
			if available:
				local_choices.append(item)
			else:
				remote_choices.append(item)
		else:
			local_choices.append(item)

	return local_choices + remote_choices


def resolve_model_value(raw_value : Optional[str], models : Sequence[str], state_key : Optional[str] = None) -> Optional[str]:
	model_list = list(models)
	if raw_value in model_list:
		return raw_value

	if isinstance(raw_value, str):
		cleaned = raw_value.strip()
		if cleaned.startswith('[') and ']' in cleaned:
			cleaned = cleaned.split(']', 1)[1].strip()
		if cleaned in model_list:
			return cleaned
		for model_name in sorted(model_list, key = len, reverse = True):
			if cleaned == model_name or cleaned.startswith(model_name + '（') or cleaned.startswith(model_name + ' ('):
				return model_name

	if state_key:
		current_model = state_manager.get_item(state_key)
		if current_model in model_list:
			return current_model

	return model_list[0] if model_list else raw_value


def register_model_dropdown(component_name : str, component : Any, refresher : Callable[[], Any]) -> None:
	with _REGISTRY_LOCK:
		_MODEL_DROPDOWNS[component_name] = (component, refresher)


def register_model_prepare_event(component_name : str, prepare_event : Any, ready_state : Any) -> None:
	with _REGISTRY_LOCK:
		_MODEL_PREPARE_EVENTS[component_name] = (prepare_event, ready_state)


def get_registered_model_dropdowns() -> List[Tuple[str, Any, Callable[[], Any]]]:
	with _REGISTRY_LOCK:
		return [ (name, entry[0], entry[1]) for name, entry in _MODEL_DROPDOWNS.items() ]


def get_registered_model_prepare_events() -> Dict[str, Tuple[Any, Any]]:
	with _REGISTRY_LOCK:
		return dict(_MODEL_PREPARE_EVENTS)


def clear_model_dropdown_registry() -> None:
	with _REGISTRY_LOCK:
		_MODEL_DROPDOWNS.clear()
		_MODEL_PREPARE_EVENTS.clear()
