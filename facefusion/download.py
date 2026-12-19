from contextlib import contextmanager
from functools import lru_cache
import os
import subprocess
import threading
import time
from typing import Dict, Iterator, List, Optional, Set, Tuple
from urllib.parse import urlparse

from tqdm import tqdm

import facefusion.choices
from facefusion import curl_builder, logger, process_manager, state_manager, translator
from facefusion.download_status import bind_file_name, bump_models_revision, cancel as cancel_status, cancel_pending, clear_file_name, observe_tqdm, start_file
from facefusion.filesystem import get_file_name, get_file_size, is_file, remove_file
from facefusion.hash_helper import validate_hash
from facefusion.types import Command, DownloadProvider, DownloadSet

_download_size_cache : Dict[str, int] = {}
_DOWNLOAD_LOCK = threading.Lock()
_CANCEL_GENERATION = 0
_ACTIVE_CHECK_COUNT = 0
_ACTIVE_PROCESSES : Dict[int, Tuple[subprocess.Popen[bytes], Optional[str]]] = {}
_ACTIVE_PART_PATHS : Set[str] = set()
_SKIP_URL_RESOLUTION = threading.local()
_GENERATION_LOCAL = threading.local()


@contextmanager
def skip_url_resolution() -> Iterator[None]:
	previous = getattr(_SKIP_URL_RESOLUTION, 'active', False)
	_SKIP_URL_RESOLUTION.active = True
	try:
		yield
	finally:
		_SKIP_URL_RESOLUTION.active = previous


def _is_skipping_url_resolution() -> bool:
	return bool(getattr(_SKIP_URL_RESOLUTION, 'active', False))


@contextmanager
def download_generation_scope(generation : Optional[int] = None) -> Iterator[int]:
	previous = getattr(_GENERATION_LOCAL, 'generation', None)
	scoped = current_download_generation() if generation is None else generation
	_GENERATION_LOCAL.generation = scoped
	try:
		yield scoped
	finally:
		_GENERATION_LOCAL.generation = previous


def _resolve_generation(generation : Optional[int]) -> int:
	if generation is not None:
		return generation
	scoped = getattr(_GENERATION_LOCAL, 'generation', None)
	if scoped is not None:
		return scoped
	return current_download_generation()


def current_download_generation() -> int:
	with _DOWNLOAD_LOCK:
		return _CANCEL_GENERATION


def is_download_cancelled(generation : Optional[int]) -> bool:
	if generation is None:
		return False
	with _DOWNLOAD_LOCK:
		return generation != _CANCEL_GENERATION


def has_active_downloads() -> bool:
	with _DOWNLOAD_LOCK:
		return bool(_ACTIVE_PROCESSES or _ACTIVE_PART_PATHS or _ACTIVE_CHECK_COUNT > 0)


def _register_process(process : subprocess.Popen[bytes], part_path : Optional[str] = None) -> None:
	with _DOWNLOAD_LOCK:
		_ACTIVE_PROCESSES[id(process)] = (process, part_path)
		if part_path:
			_ACTIVE_PART_PATHS.add(part_path)


def _unregister_process(process : subprocess.Popen[bytes], part_path : Optional[str] = None) -> None:
	with _DOWNLOAD_LOCK:
		_ACTIVE_PROCESSES.pop(id(process), None)
		if part_path:
			_ACTIVE_PART_PATHS.discard(part_path)


def _terminate_process(process : subprocess.Popen[bytes]) -> None:
	try:
		if process.poll() is None:
			process.terminate()
			try:
				process.wait(timeout = 0.5)
			except subprocess.TimeoutExpired:
				process.kill()
				try:
					process.wait(timeout = 2.0)
				except subprocess.TimeoutExpired:
					pass
	except OSError:
		pass


def _safe_remove_file(file_path : Optional[str]) -> bool:
	if not file_path:
		return False
	for _attempt in range(8):
		if not os.path.exists(file_path):
			return True
		try:
			os.remove(file_path)
			return True
		except OSError:
			time.sleep(0.05)
	return not os.path.exists(file_path)


def cancel_active_downloads(reason : Optional[str] = None) -> bool:
	global _CANCEL_GENERATION

	try:
		from facefusion import processor_download
		processor_download.cancel_pending_downloads()
	except Exception:
		pass

	with _DOWNLOAD_LOCK:
		had_active = bool(_ACTIVE_PROCESSES or _ACTIVE_PART_PATHS or _ACTIVE_CHECK_COUNT > 0)
		_CANCEL_GENERATION += 1
		new_generation = _CANCEL_GENERATION
		processes = list(_ACTIVE_PROCESSES.values())
		part_paths = set(_ACTIVE_PART_PATHS)

	for process, part_path in processes:
		_terminate_process(process)
		if part_path:
			part_paths.add(part_path)

	for part_path in part_paths:
		_safe_remove_file(part_path)

	if had_active or reason:
		cancel_status(reason, min_generation = new_generation)
	else:
		cancel_status(None, min_generation = new_generation)

	with _DOWNLOAD_LOCK:
		if _ACTIVE_CHECK_COUNT == 0 and process_manager.is_checking():
			process_manager.end()

	return had_active


@contextmanager
def _download_check_scope() -> Iterator[None]:
	global _ACTIVE_CHECK_COUNT

	with _DOWNLOAD_LOCK:
		_ACTIVE_CHECK_COUNT += 1
		process_manager.check()
	try:
		yield
	finally:
		with _DOWNLOAD_LOCK:
			_ACTIVE_CHECK_COUNT = max(0, _ACTIVE_CHECK_COUNT - 1)
			if _ACTIVE_CHECK_COUNT == 0 and process_manager.is_checking():
				process_manager.end()


def open_curl(commands : List[Command]) -> subprocess.Popen[bytes]:
	commands = curl_builder.run(commands)
	creationflags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
	return subprocess.Popen(commands, stdin = subprocess.PIPE, stdout = subprocess.PIPE, creationflags = creationflags)


def conditional_download(download_directory_path : str, urls : List[str], generation : Optional[int] = None) -> None:
	generation = _resolve_generation(generation)

	for url in urls:
		if is_download_cancelled(generation):
			return

		download_file_name = os.path.basename(urlparse(url).path)
		download_file_path = os.path.join(download_directory_path, download_file_name)
		part_file_path = download_file_path + '.part'
		initial_size = get_file_size(download_file_path)

		if initial_size == 0 and is_file(download_file_path):
			_safe_remove_file(download_file_path)

		if initial_size == 0:
			start_file(download_file_name, generation = generation)

		download_size = get_static_download_size(url, generation = generation)
		if is_download_cancelled(generation):
			cancel_pending(download_file_name)
			return

		if initial_size < download_size:
			_download_file(url, download_file_path, part_file_path, download_file_name, download_size, generation)
		elif not is_file(download_file_path):
			_download_file(url, download_file_path, part_file_path, download_file_name, 0, generation)
		else:
			cancel_pending(download_file_name)


def _download_file(url : str, download_file_path : str, part_file_path : str, download_file_name : str, download_size : int, generation : int) -> bool:
	if is_download_cancelled(generation):
		return False

	_safe_remove_file(part_file_path)
	start_file(download_file_name, generation = generation)
	progress_total = download_size if download_size > 0 else None

	with tqdm(total = progress_total, initial = 0, desc = translator.get('downloading'), unit = 'B', unit_scale = True, unit_divisor = 1024, ascii = ' =', disable = state_manager.get_item('log_level') in [ 'warn', 'error' ]) as progress:
		bind_file_name(progress, download_file_name)
		commands = curl_builder.chain(
			curl_builder.download(url, part_file_path),
			curl_builder.set_timeout(5),
			curl_builder.set_retry(5)
		)

		if is_download_cancelled(generation):
			clear_file_name(progress)
			return False

		process = open_curl(commands)
		_register_process(process, part_file_path)
		current_size = 0
		progress.set_postfix(download_providers = state_manager.get_item('download_providers'), file_name = download_file_name)
		observe_tqdm(progress, generation = generation)

		try:
			while process.poll() is None:
				if is_download_cancelled(generation):
					_terminate_process(process)
					_safe_remove_file(part_file_path)
					return False

				if is_file(part_file_path):
					current_size = get_file_size(part_file_path)
					if current_size > progress.n:
						progress.update(current_size - progress.n)
				observe_tqdm(progress, generation = generation)

				if download_size > 0 and current_size >= download_size:
					break
				time.sleep(0.1)

			if is_download_cancelled(generation):
				_terminate_process(process)
				_safe_remove_file(part_file_path)
				return False

			if process.poll() is None:
				try:
					process.wait(timeout = 5.0)
				except subprocess.TimeoutExpired:
					_terminate_process(process)

			if is_file(part_file_path):
				current_size = get_file_size(part_file_path)
				if current_size > progress.n:
					progress.update(current_size - progress.n)

			succeeded = process.returncode == 0 and is_file(part_file_path) and current_size > 0 and (download_size <= 0 or current_size >= download_size)
			if succeeded and not is_download_cancelled(generation):
				os.replace(part_file_path, download_file_path)
				bump_models_revision()
				observe_tqdm(progress, generation = generation)
				return True

			_safe_remove_file(part_file_path)
			return False
		finally:
			_unregister_process(process, part_file_path)
			if not is_download_cancelled(generation):
				observe_tqdm(progress, generation = generation)
			clear_file_name(progress)


def get_static_download_size(url : str, generation : Optional[int] = None) -> int:
	cached_size = _download_size_cache.get(url)

	if cached_size:
		return cached_size

	if is_download_cancelled(generation):
		return 0

	commands = curl_builder.chain(
		curl_builder.ping(url),
		curl_builder.set_timeout(5)
	)

	process = open_curl(commands)
	_register_process(process)
	try:
		lines = reversed(process.stdout.readlines())
		download_size = 0

		if process.wait() == 0 and not is_download_cancelled(generation):
			for line in lines:
				__line__ = line.decode(errors = 'ignore').lower()
				if 'content-length:' in __line__:
					_, content_length = __line__.split('content-length:')
					download_size = int(content_length.strip())
					break
	finally:
		_unregister_process(process)

	if download_size > 0:
		_download_size_cache[url] = download_size

	return download_size


@lru_cache(maxsize = 64)
def ping_static_url(url : str) -> bool:
	commands = curl_builder.chain(
		curl_builder.ping(url),
		curl_builder.set_timeout(5)
	)

	process = open_curl(commands)
	process.communicate()
	return process.returncode == 0


def conditional_download_hashes(hash_set : DownloadSet) -> bool:
	hash_paths = [ hash_set.get(hash_key).get('path') for hash_key in hash_set.keys() ]
	generation = _resolve_generation(None)

	with _download_check_scope():
		_, invalid_hash_paths = validate_hash_paths(hash_paths)
		if invalid_hash_paths:
			for index in hash_set:
				if is_download_cancelled(generation):
					return False
				if hash_set.get(index).get('path') in invalid_hash_paths:
					invalid_hash_url = hash_set.get(index).get('url')
					if invalid_hash_url:
						download_directory_path = os.path.dirname(hash_set.get(index).get('path'))
						conditional_download(download_directory_path, [ invalid_hash_url ], generation = generation)

		if is_download_cancelled(generation):
			return False

		valid_hash_paths, invalid_hash_paths = validate_hash_paths(hash_paths)

		for valid_hash_path in valid_hash_paths:
			valid_hash_file_name = get_file_name(valid_hash_path)
			logger.debug(translator.get('validating_hash_succeeded').format(hash_file_name = valid_hash_file_name), __name__)
		for invalid_hash_path in invalid_hash_paths:
			invalid_hash_file_name = get_file_name(invalid_hash_path)
			logger.error(translator.get('validating_hash_failed').format(hash_file_name = invalid_hash_file_name), __name__)

		return not invalid_hash_paths


def conditional_download_sources(source_set : DownloadSet) -> bool:
	source_paths = [ source_set.get(source_key).get('path') for source_key in source_set.keys() ]
	generation = _resolve_generation(None)

	with _download_check_scope():
		_, invalid_source_paths = validate_source_paths(source_paths)
		if invalid_source_paths:
			for index in source_set:
				if is_download_cancelled(generation):
					return False
				if source_set.get(index).get('path') in invalid_source_paths:
					invalid_source_url = source_set.get(index).get('url')
					if invalid_source_url:
						download_directory_path = os.path.dirname(source_set.get(index).get('path'))
						conditional_download(download_directory_path, [ invalid_source_url ], generation = generation)

		if is_download_cancelled(generation):
			return False

		valid_source_paths, invalid_source_paths = validate_source_paths(source_paths)

		for valid_source_path in valid_source_paths:
			valid_source_file_name = get_file_name(valid_source_path)
			logger.debug(translator.get('validating_source_succeeded').format(source_file_name = valid_source_file_name), __name__)
		for invalid_source_path in invalid_source_paths:
			invalid_source_file_name = get_file_name(invalid_source_path)
			logger.error(translator.get('validating_source_failed').format(source_file_name = invalid_source_file_name), __name__)

			if remove_file(invalid_source_path):
				logger.error(translator.get('deleting_corrupt_source').format(source_file_name = invalid_source_file_name), __name__)

		return not invalid_source_paths


def validate_hash_paths(hash_paths : List[str]) -> Tuple[List[str], List[str]]:
	valid_hash_paths = []
	invalid_hash_paths = []

	for hash_path in hash_paths:
		if is_file(hash_path):
			valid_hash_paths.append(hash_path)
		else:
			invalid_hash_paths.append(hash_path)

	return valid_hash_paths, invalid_hash_paths


def validate_source_paths(source_paths : List[str]) -> Tuple[List[str], List[str]]:
	valid_source_paths = []
	invalid_source_paths = []

	for source_path in source_paths:
		if validate_hash(source_path):
			valid_source_paths.append(source_path)
		else:
			invalid_source_paths.append(source_path)

	return valid_source_paths, invalid_source_paths


def resolve_download_url(base_name : str, file_name : str) -> Optional[str]:
	if _is_skipping_url_resolution():
		return None

	download_providers = state_manager.get_item('download_providers') or []

	for download_provider in download_providers:
		download_url = resolve_download_url_by_provider(download_provider, base_name, file_name)
		if download_url:
			return download_url

	return None


def resolve_download_url_by_provider(download_provider : DownloadProvider, base_name : str, file_name : str) -> Optional[str]:
	if _is_skipping_url_resolution():
		return None

	download_provider_value = facefusion.choices.download_provider_set.get(download_provider)
	if not download_provider_value:
		return None

	for download_provider_url in download_provider_value.get('urls'):
		if ping_static_url(download_provider_url):
			return download_provider_url + download_provider_value.get('path').format(base_name = base_name, file_name = file_name)

	return None
