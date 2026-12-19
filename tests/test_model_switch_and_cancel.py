import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import gradio
import numpy

from facefusion import download, download_status, face_detector, face_landmarker, face_masker, model_availability, process_manager, state_manager, translator, voice_extractor
from facefusion.processors.core import load_processor_module
from facefusion.processors.modules.face_swapper import choices as face_swapper_choices
from facefusion.uis.components import face_swapper_options, preview
from facefusion.uis.core import get_css, model_badge_boot_script


def test_model_availability_badges_zh_and_en(tmp_path : Path) -> None:
	local_onnx = tmp_path / 'local_model.onnx'
	local_hash = tmp_path / 'local_model.hash'
	zero_onnx = tmp_path / 'zero_model.onnx'
	zero_hash = tmp_path / 'zero_model.hash'
	remote_onnx = tmp_path / 'remote_model.onnx'
	remote_hash = tmp_path / 'remote_model.hash'

	local_onnx.write_bytes(b'valid-onnx-bytes')
	local_hash.write_text('12345678', encoding = 'utf-8')
	zero_onnx.write_bytes(b'')
	zero_hash.write_text('12345678', encoding = 'utf-8')
	(tmp_path / 'remote_model.onnx.part').write_bytes(b'partial-bytes')

	class FakeModule:
		__name__ = 'tests.fake_model_module'

		@staticmethod
		def create_static_model_set(_scope : str) -> dict:
			return\
			{
				'remote_model':
				{
					'hashes': { 'm': { 'path': str(remote_hash) } },
					'sources': { 'm': { 'path': str(remote_onnx) } }
				},
				'zero_model':
				{
					'hashes': { 'm': { 'path': str(zero_hash) } },
					'sources': { 'm': { 'path': str(zero_onnx) } }
				},
				'local_model':
				{
					'hashes': { 'm': { 'path': str(local_hash) } },
					'sources': { 'm': { 'path': str(local_onnx) } }
				}
			}

	model_availability.clear_model_paths_cache()
	models = [ 'remote_model', 'zero_model', 'local_model' ]

	assert model_availability.is_model_available(FakeModule, 'local_model') is True
	assert model_availability.is_model_available(FakeModule, 'zero_model') is False
	assert model_availability.is_model_available(FakeModule, 'remote_model') is False

	translator.set_language('zh')
	zh_choices = model_availability.build_model_choices(models, FakeModule)
	assert [ value for _label, value in zh_choices ] == [ 'local_model', 'remote_model', 'zero_model' ]
	assert zh_choices[0][0] == '[已下载] local_model'
	assert zh_choices[1][0] == '[需下载] remote_model'
	assert zh_choices[2][0] == '[需下载] zero_model'

	translator.set_language('en')
	en_choices = model_availability.build_model_choices(models, FakeModule)
	assert [ value for _label, value in en_choices ] == [ 'local_model', 'remote_model', 'zero_model' ]
	assert en_choices[0][0] == '[Local] local_model'
	assert en_choices[1][0] == '[Download] remote_model'

	assert model_availability.resolve_model_value('[已下载] local_model（推荐）', models) == 'local_model'
	assert model_availability.resolve_model_value('[Download] remote_model (note)', models) == 'remote_model'

	# Simulate download finishing: remote_model becomes locally ready and moves to local-first
	remote_onnx.write_bytes(b'finished-onnx')
	remote_hash.write_text('abcdef01', encoding = 'utf-8')
	translator.set_language('zh')
	refreshed = model_availability.build_model_choices(models, FakeModule)
	assert [ value for _label, value in refreshed ] == [ 'remote_model', 'local_model', 'zero_model' ]
	assert refreshed[0][0] == '[已下载] remote_model'
	assert refreshed[1][0] == '[已下载] local_model'
	assert refreshed[2][0] == '[需下载] zero_model'
	model_availability.clear_model_paths_cache()


def test_all_15_model_dropdowns_register_availability_choices() -> None:
	translator.set_language('zh')
	state_manager.init_item('processors', [ 'face_swapper' ])
	state_manager.init_item('target_path', None)
	state_manager.init_item('execution_device_ids', [ 0 ])
	state_manager.init_item('execution_providers', [ 'cpu' ])
	state_manager.init_item('face_swapper_model', 'hyperswap_1a_256')
	state_manager.init_item('face_swapper_pixel_boost', '256x256')
	state_manager.init_item('face_swapper_weight', 0.5)
	state_manager.init_item('face_detector_model', 'yolo_face')
	state_manager.init_item('face_detector_size', '640x640')
	state_manager.init_item('face_detector_margin', (0, 0, 0, 0))
	state_manager.init_item('face_detector_angles', [ 0 ])
	state_manager.init_item('face_detector_score', 0.5)
	state_manager.init_item('face_landmarker_model', '2dfan4')
	state_manager.init_item('face_landmarker_score', 0.5)
	state_manager.init_item('face_occluder_model', 'xseg_1')
	state_manager.init_item('face_parser_model', 'bisenet_resnet_34')
	state_manager.init_item('face_mask_types', [ 'box' ])
	state_manager.init_item('face_mask_areas', [ 'upper-face' ])
	state_manager.init_item('face_mask_regions', [ 'skin' ])
	state_manager.init_item('face_mask_blur', 0.3)
	state_manager.init_item('face_mask_padding', (0, 0, 0, 0))
	state_manager.init_item('voice_extractor_model', 'kim_vocal_2')

	# Check core modules and face_swapper without touching network
	swapper_choices = model_availability.build_model_choices(face_swapper_choices.face_swapper_models, load_processor_module('face_swapper'), locale_module = face_swapper_options.FACE_SWAPPER_MODULE)
	assert len(swapper_choices) == len(face_swapper_choices.face_swapper_models)
	assert all(label.startswith('[已下载] ') or label.startswith('[需下载] ') for label, _value in swapper_choices)
	assert set(value for _label, value in swapper_choices) == set(face_swapper_choices.face_swapper_models)

	detector_choices = model_availability.build_model_choices([ 'many', 'retinaface', 'scrfd', 'yolo_face', 'yunet' ], face_detector)
	assert all(label.startswith('[已下载] ') or label.startswith('[需下载] ') for label, _value in detector_choices)

	landmarker_choices = model_availability.build_model_choices([ 'many', '2dfan4', 'hrffa', 'peppa_wutz' ], face_landmarker)
	assert all(label.startswith('[已下载] ') or label.startswith('[需下载] ') for label, _value in landmarker_choices)

	occluder_choices = model_availability.build_model_choices([ 'many', 'xseg_1', 'xseg_2', 'xseg_3' ], face_masker, model_group = 'face_occluder')
	assert all(label.startswith('[已下载] ') or label.startswith('[需下载] ') for label, _value in occluder_choices)

	voice_choices = model_availability.build_model_choices([ 'kim_vocal_1', 'kim_vocal_2', 'uvr_mdxnet' ], voice_extractor)
	assert all(label.startswith('[已下载] ') or label.startswith('[需下载] ') for label, _value in voice_choices)


def test_switching_models_cancels_active_download_and_cleans_part_file(tmp_path : Path, monkeypatch) -> None:
	translator.set_language('zh')
	download_status.reset()
	process_manager.end()
	state_manager.init_item('log_level', 'error')
	state_manager.init_item('download_providers', [ 'huggingface' ])
	state_manager.init_item('processors', [ 'face_swapper' ])
	state_manager.init_item('execution_device_ids', [ 0 ])
	state_manager.init_item('execution_providers', [ 'cpu' ])
	state_manager.init_item('face_swapper_model', 'ghost_3_256')
	state_manager.init_item('face_swapper_pixel_boost', '256x256')

	target_file = tmp_path / 'ghost_3_256.onnx'
	part_file = tmp_path / 'ghost_3_256.onnx.part'
	started = threading.Event()
	spawned_procs = []

	def fake_open_curl(commands):
		# Spawn a real silent background python child that writes partial bytes then sleeps, simulating curl
		script = (
			"import pathlib, time; "
			f"p = pathlib.Path(r'{str(part_file)}'); "
			"p.write_bytes(b'x' * 4096); "
			"time.sleep(30)"
		)
		creationflags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
		proc = subprocess.Popen([ sys.executable, '-c', script ], stdin = subprocess.PIPE, stdout = subprocess.PIPE, creationflags = creationflags)
		spawned_procs.append(proc)
		started.set()
		return proc

	monkeypatch.setattr(download, 'open_curl', fake_open_curl)
	monkeypatch.setattr(download, 'get_static_download_size', lambda url, generation = None : 815_000_000)

	result_holder = {}

	def run_download() -> None:
		source_set = { 'face_swapper': { 'url': 'https://example.invalid/ghost_3_256.onnx', 'path': str(target_file) } }
		result_holder['ok'] = download.conditional_download_sources(source_set)

	worker = threading.Thread(target = run_download, daemon = True)
	worker.start()
	assert started.wait(timeout = 5), 'simulated curl download did not start'

	deadline = time.time() + 5
	while not part_file.exists() and time.time() < deadline:
		time.sleep(0.05)

	assert part_file.exists()
	assert download.has_active_downloads() is True
	assert 'ff-task-download-live' in download_status.render_progress_markup()

	# User switches face_swapper_model to local uniface_256 while ghost_3_256 is downloading!
	t0 = time.time()
	face_swapper_options.update_face_swapper_model('uniface_256')
	worker.join(timeout = 5)
	elapsed = time.time() - t0

	assert not worker.is_alive(), 'download thread did not exit promptly after model switch'
	assert elapsed < 3.0
	assert result_holder.get('ok') is False
	assert spawned_procs[0].poll() is not None, 'curl subprocess was not terminated'
	assert not part_file.exists(), 'partial .part file was not cleaned up'
	assert not target_file.exists(), 'incomplete target file should not exist'
	assert process_manager.is_pending() is True
	assert download.has_active_downloads() is False
	assert download_status.snapshot()['kind'] == 'idle'
	assert (state_manager.STATE_SET.get('ui') or {}).get('face_swapper_model') == 'uniface_256'


def test_manual_cancel_download_and_safe_preview(tmp_path : Path, monkeypatch) -> None:
	translator.set_language('zh')
	download_status.reset()
	process_manager.end()
	state_manager.init_item('log_level', 'error')

	target_file = tmp_path / 'slow_model.onnx'
	part_file = tmp_path / 'slow_model.onnx.part'
	started = threading.Event()

	def fake_open_curl(commands):
		script = f"import pathlib, time; pathlib.Path(r'{str(part_file)}').write_bytes(b'abc'); time.sleep(30)"
		creationflags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
		proc = subprocess.Popen([ sys.executable, '-c', script ], stdin = subprocess.PIPE, stdout = subprocess.PIPE, creationflags = creationflags)
		started.set()
		return proc

	monkeypatch.setattr(download, 'open_curl', fake_open_curl)
	monkeypatch.setattr(download, 'get_static_download_size', lambda url, generation = None : 100_000_000)

	worker = threading.Thread(target = lambda : download.conditional_download(str(tmp_path), [ 'https://example.invalid/slow_model.onnx' ]), daemon = True)
	worker.start()
	assert started.wait(timeout = 5)
	time.sleep(0.25)

	had_active = download.cancel_active_downloads(reason = translator.get('uis.download_cancelled'))
	worker.join(timeout = 5)

	assert had_active is True
	assert not worker.is_alive()
	assert not part_file.exists()
	markup = download_status.render_progress_markup()
	assert '已取消下载' in markup
	assert 'ff-task-download-live' not in markup

	# Preview after cancelled model prepare returns gradio.skip() without hanging or crashing
	skipped = preview.update_preview_after_model(False, 'default', '512x512', 0)
	assert type(skipped) is type(gradio.skip())

	# Preview frame skips processor whose selected model is not local instead of crashing
	state_manager.init_item('processors', [ 'face_swapper' ])
	state_manager.init_item('face_swapper_model', 'ghost_3_256')
	state_manager.init_item('background_remover_fill_color', [ 0, 0, 0, 0 ])
	called = []

	def fake_pre_process(_mode : str) -> bool:
		called.append('pre_process')
		return True

	def fake_process_frame(_inputs : dict):
		called.append('process_frame')
		raise AssertionError('should not execute inference for undownloaded model')

	fake_swapper = SimpleNamespace(
		__name__ = 'facefusion.processors.modules.face_swapper.core',
		pre_process = fake_pre_process,
		process_frame = fake_process_frame
	)

	monkeypatch.setattr(preview, 'analyse_frame', lambda _frame : False)
	monkeypatch.setattr(preview, 'are_common_models_ready', lambda : True)
	monkeypatch.setattr(preview, 'is_processor_ready', lambda _pid : False)
	monkeypatch.setattr(preview, 'get_processors_modules', lambda _procs : [ fake_swapper ])

	frame = numpy.zeros((64, 64, 3), dtype = numpy.uint8)
	out = preview.process_preview_frame(frame, [], None, None, [ frame ], 'default', '512x512')
	assert out.shape[:2] == (64, 64)
	assert called == []
	download_status.reset()


def test_css_and_badge_boot_script_rules() -> None:
	css = get_css()
	assert 'overflow-x: hidden;' in css
	assert '.ff-model-local' in css
	assert '.ff-model-remote' in css
	assert '.ff-download-cancel' in css
	assert 'ff-task-download-live' in css

	js = model_badge_boot_script()
	assert 'ff-model-local' in js
	assert 'ff-model-remote' in js
	assert '已下载' in js
	assert '需下载' in js
