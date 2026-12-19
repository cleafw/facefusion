import threading
import time
from contextlib import contextmanager
from typing import Callable, Iterator, List, Optional

from facefusion import logger, translator
from facefusion.download import current_download_generation, download_generation_scope, is_download_cancelled
from facefusion.download_status import finish, set_queue
from facefusion.processors.core import get_processors_modules

DEBOUNCE_SECONDS = 0.4
_DEBOUNCE = threading.Lock()
_RUN_LOCK = threading.Lock()
_TOKEN = 0
_PENDING : Optional[List[str]] = None
_RUNNING = False


@contextmanager
def download_run_lock() -> Iterator[None]:
	with _RUN_LOCK:
		yield


def reset_download_queue() -> None:
	global _TOKEN
	global _PENDING
	global _RUNNING

	with _DEBOUNCE:
		_TOKEN += 1
		_PENDING = None
		_RUNNING = False


def cancel_pending_downloads() -> None:
	global _TOKEN
	global _PENDING

	with _DEBOUNCE:
		_TOKEN += 1
		_PENDING = None


def step_label(processor_id : str) -> str:
	label = translator.get('uis.processor_labels.' + processor_id) or processor_id
	short = label.split('—')[0].strip()
	return short or processor_id


def schedule_processor_downloads(processors : Optional[List[str]], delay : float = DEBOUNCE_SECONDS) -> threading.Thread:
	global _TOKEN

	snapshot = [ processor for processor in (processors or []) if processor ]

	with _DEBOUNCE:
		_TOKEN += 1
		token = _TOKEN

	thread = threading.Thread(target = _wait_and_enqueue, args = (token, snapshot, delay), daemon = True)
	thread.start()
	return thread


def download_processor_batch(processors : Optional[List[str]], checker : Optional[Callable[[str], bool]] = None) -> bool:
	with _RUN_LOCK:
		return _download_batch(list(processors or []), checker)


def _wait_and_enqueue(token : int, processors : List[str], delay : float) -> None:
	if delay > 0:
		time.sleep(delay)

	with _DEBOUNCE:
		if token != _TOKEN:
			return

	_enqueue(processors, token)


def _enqueue(processors : List[str], token : Optional[int]) -> None:
	global _PENDING
	global _RUNNING

	with _DEBOUNCE:
		if token is not None and token != _TOKEN:
			return

		_PENDING = list(processors)

		if _RUNNING or not processors:
			return

		_RUNNING = True

	_drain()


def _drain() -> None:
	global _PENDING
	global _RUNNING

	while True:
		with _DEBOUNCE:
			batch = _PENDING
			_PENDING = None

			if not batch:
				_RUNNING = False
				return

		download_processor_batch(batch)


def _download_batch(processors : List[str], checker : Optional[Callable[[str], bool]]) -> bool:
	cleaned = []

	for processor in processors:
		if processor and processor not in cleaned:
			cleaned.append(processor)

	if not cleaned:
		return True

	failed = []
	total = len(cleaned)
	generation = current_download_generation()

	with download_generation_scope(generation):
		for index, processor in enumerate(cleaned, start = 1):
			if is_download_cancelled(generation):
				return False

			label = step_label(processor)
			set_queue(index, total, label, generation = generation)

			try:
				ready = checker(processor) if checker else _default_checker(processor)
			except Exception as exception:
				logger.error(str(exception), __name__)
				ready = False

			if is_download_cancelled(generation):
				return False

			if not ready:
				failed.append(label)

	if is_download_cancelled(generation):
		return False

	if failed:
		message = translator.get('uis.download_processors_failed')
		finish(message.format(steps = ', '.join(failed)) if message else (translator.get('uis.download_failed') or 'download failed'))
		return False

	finish(translator.get('uis.download_finished') or 'download finished')
	return True


def _default_checker(processor_id : str) -> bool:
	modules = get_processors_modules([ processor_id ])

	if not modules:
		return False

	return bool(modules[0].pre_check())
