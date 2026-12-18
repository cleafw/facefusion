import os
import signal
import sys
from time import monotonic, sleep
from types import FrameType

from facefusion import process_manager, state_manager
from facefusion.temp_helper import clear_temp_directory
from facefusion.types import ErrorCode


def fatal_exit(error_code : ErrorCode) -> None:
	os._exit(error_code)


def hard_exit(error_code : ErrorCode) -> None:
	sys.exit(error_code)


def signal_exit(signum : int, frame : FrameType) -> None:
	graceful_exit(0)


def graceful_exit(error_code : ErrorCode) -> None:
	signal.signal(signal.SIGINT, signal.SIG_IGN)
	process_manager.stop()

	while process_manager.is_processing():
		sleep(0.5)

	if state_manager.get_item('target_path'):
		clear_temp_directory(state_manager.get_item('target_path'))

	hard_exit(error_code)


def shutdown_process(error_code : ErrorCode = 0) -> None:
	process_manager.stop()
	deadline = monotonic() + 3

	while process_manager.is_processing() and monotonic() < deadline:
		sleep(0.2)

	target_path = state_manager.get_item('target_path')

	if target_path:
		try:
			clear_temp_directory(target_path)
		except OSError:
			pass

	# Gradio handles the quit click on a worker thread. sys.exit only ends that
	# thread, so the UI port stays taken. os._exit ends the process.
	fatal_exit(error_code)
