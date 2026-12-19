import os
import threading
import zlib
from typing import Dict, Optional, Tuple

from facefusion.filesystem import get_file_name, is_file

_HASH_CACHE_LOCK = threading.Lock()
_HASH_CACHE : Dict[Tuple[str, int, int, int, int], bool] = {}
_CACHE_MIN_BYTES = 1048576


def create_hash(content : bytes) -> str:
	return format(zlib.crc32(content), '08x')


def validate_hash(validate_path : str) -> bool:
	hash_path = get_hash_path(validate_path)

	if is_file(hash_path):
		cache_key = _build_cache_key(validate_path, hash_path)
		if cache_key is not None:
			with _HASH_CACHE_LOCK:
				cached = _HASH_CACHE.get(cache_key)
			if cached is True:
				return True

		with open(hash_path) as hash_file:
			hash_content = hash_file.read()

		with open(validate_path, 'rb') as validate_file:
			validate_content = validate_file.read()

		valid = create_hash(validate_content) == hash_content
		if valid and cache_key is not None:
			with _HASH_CACHE_LOCK:
				_HASH_CACHE[cache_key] = True
		return valid
	return False


def _build_cache_key(validate_path : str, hash_path : str) -> Optional[Tuple[str, int, int, int, int]]:
	try:
		validate_stat = os.stat(validate_path)
		if validate_stat.st_size < _CACHE_MIN_BYTES:
			return None
		hash_stat = os.stat(hash_path)
		return (os.path.abspath(validate_path), validate_stat.st_size, validate_stat.st_mtime_ns, hash_stat.st_size, hash_stat.st_mtime_ns)
	except OSError:
		return None


def get_hash_path(validate_path : str) -> Optional[str]:
	if is_file(validate_path):
		validate_directory_path, file_name_and_extension = os.path.split(validate_path)
		validate_file_name = get_file_name(file_name_and_extension)

		return os.path.join(validate_directory_path, validate_file_name + '.hash')
	return None
