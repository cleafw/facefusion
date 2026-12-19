import os
import subprocess
import sys
from typing import List

from facefusion import state_manager, translator
from facefusion.download_status import finish, set_label
from facefusion.filesystem import resolve_relative_path
from facefusion.types import DownloadScope


def get_models_directory() -> str:
	return resolve_relative_path('../.assets/models')


def describe_local_models() -> str:
	directory_path = get_models_directory()
	lines = [ translator.get('uis.model_inventory_intro').format(directory = directory_path) ]

	if not os.path.isdir(directory_path):
		lines.append('')
		lines.append(translator.get('uis.model_inventory_empty'))
		return '\n'.join(lines)

	onnx_names = sorted([ file_name for file_name in os.listdir(directory_path) if file_name.endswith('.onnx') ])
	ready_count = 0
	shown : List[str] = []

	for file_name in onnx_names:
		hash_name = file_name[:-5] + '.hash'
		hash_ready = os.path.isfile(os.path.join(directory_path, hash_name))
		if hash_ready:
			ready_count += 1
			shown.append('- `' + file_name + '`')
		else:
			shown.append('- `' + file_name + '` — ' + translator.get('uis.model_missing_hash'))

	lines.append('')
	lines.append(translator.get('uis.model_inventory_summary').format(count = len(onnx_names), ready = ready_count))

	if not shown:
		lines.append('')
		lines.append(translator.get('uis.model_inventory_empty'))
		return '\n'.join(lines)

	lines.append('')
	lines.extend(shown[:40])
	if len(shown) > 40:
		lines.append(translator.get('uis.model_inventory_more').format(count = len(shown) - 40))
	return '\n'.join(lines)


def open_models_directory() -> str:
	directory_path = get_models_directory()
	os.makedirs(directory_path, exist_ok = True)

	if os.name == 'nt':
		os.startfile(directory_path) #type:ignore[attr-defined]
	elif sys.platform == 'darwin':
		subprocess.Popen([ 'open', directory_path ])
	else:
		subprocess.Popen([ 'xdg-open', directory_path ])

	return directory_path


def download_selected_models() -> str:
	from facefusion.processor_download import download_processor_batch

	processors = list(state_manager.get_item('processors') or [])
	if not processors:
		finish(translator.get('uis.download_no_processors'))
		return describe_local_models() + '\n\n' + translator.get('uis.download_no_processors')

	set_label(translator.get('uis.download_selected_started'))
	if not download_processor_batch(processors):
		return describe_local_models() + '\n\n' + (translator.get('uis.download_failed') or '')

	return describe_local_models()


def download_scope_models(download_scope : DownloadScope) -> str:
	from facefusion.core import download_models
	from facefusion.processor_download import download_run_lock

	download_scope = download_scope or 'lite'
	state_manager.set_item('download_scope', download_scope)
	set_label(translator.get('uis.download_scope_started').format(scope = translator.get('uis.download_scope_labels.' + download_scope) or download_scope))

	with download_run_lock():
		downloaded = download_models(download_scope)

	if downloaded:
		finish(translator.get('uis.download_finished'))
	else:
		finish(translator.get('uis.download_failed'))
		return describe_local_models() + '\n\n' + translator.get('uis.download_failed')

	return describe_local_models()
