import os
from pathlib import Path

import gradio
import pytest

from facefusion import state_manager, translator
from facefusion.download_status import reset, set_label, snapshot
from facefusion.jobs import job_manager, job_runner, job_store
from facefusion.uis.batch_targets import append_targets, build_batch_steps, gallery_items, neighbor_target, plan_batch_outputs, queue_batch_job, scan_directory


def _touch(path : Path) -> str:
	path.parent.mkdir(parents = True, exist_ok = True)
	path.write_bytes(b'x')
	return str(path)


def _choice_values(component : gradio.CheckboxGroup) -> list:
	values = []

	for choice in component.choices or []:
		if isinstance(choice, (tuple, list)):
			values.append(choice[-1])
		else:
			values.append(getattr(choice, 'value', choice))

	return values


@pytest.fixture(autouse = True)
def _reset_targets() -> None:
	state_manager.init_item('target_paths', None)
	state_manager.init_item('target_path', None)
	reset()
	yield
	state_manager.init_item('target_paths', None)
	state_manager.init_item('target_path', None)
	translator.set_language('en')
	reset()


def test_folder_scan_is_flat_until_recursive(tmp_path : Path) -> None:
	top = _touch(tmp_path / 'folder' / 'top.jpg')
	nested = _touch(tmp_path / 'folder' / 'nested' / 'inner.png')
	_touch(tmp_path / 'folder' / 'notes.txt')
	_touch(tmp_path / 'folder' / '.hidden.jpg')
	_touch(tmp_path / 'folder' / 'clip.mp4')

	flat, skipped = scan_directory(str(tmp_path / 'folder'), False)

	assert os.path.abspath(top) in flat
	assert os.path.abspath(nested) not in flat
	assert any(path.endswith('clip.mp4') for path in flat)
	assert skipped == 1

	deep, _deep_skipped = scan_directory(str(tmp_path / 'folder'), True)

	assert os.path.abspath(nested) in deep
	assert all(not os.path.basename(path).startswith('.') for path in deep)


def test_neighbor_target_wraps_and_gallery_keeps_order(tmp_path : Path) -> None:
	first = _touch(tmp_path / 'one.jpg')
	second = _touch(tmp_path / 'two.jpg')
	third = _touch(tmp_path / 'three.jpg')
	paths = [ os.path.abspath(first), os.path.abspath(second), os.path.abspath(third) ]

	assert neighbor_target(paths, paths[0], 1) == paths[1]
	assert neighbor_target(paths, paths[2], 1) == paths[0]
	assert neighbor_target(paths, paths[0], -1) == paths[2]
	assert [ item[1] for item in gallery_items(paths) ] == [ 'one.jpg', 'two.jpg', 'three.jpg' ]
	assert all(os.path.isfile(item[0]) for item in gallery_items(paths))


def test_thumbnail_gallery_uses_vertical_explorer_grid(tmp_path : Path) -> None:
	from facefusion.uis.components import target

	first = _touch(tmp_path / 'one.jpg')
	second = _touch(tmp_path / 'two.jpg')
	third = _touch(tmp_path / 'three.jpg')
	state_manager.init_item('target_paths', [ os.path.abspath(first), os.path.abspath(second), os.path.abspath(third) ])
	state_manager.init_item('target_path', os.path.abspath(first))

	with gradio.Blocks():
		target.render()

	assert target.GALLERY_COLUMNS == 2
	assert target.GALLERY_ROWS == 5
	assert target.TARGET_GALLERY.columns == 2
	assert target.TARGET_GALLERY.height == 'auto'
	assert target.TARGET_GALLERY.allow_preview is False
	updated = target.browse_view(state_manager.get_item('target_paths'), os.path.abspath(second))
	assert updated[1].columns == 2
	assert updated[1].height == 'auto'
	assert updated[1].allow_preview is False
	css = Path('facefusion/uis/assets/overrides.css').read_text(encoding = 'utf-8')
	assert 'repeat(2, minmax(0, 1fr))' in css
	assert '100cqw' in css
	assert '.ff-target-gallery .preview' in css
	assert '.ff-target-gallery .thumbnails' in css
	boot = target.browse_boot_script()
	assert "classList.contains('is-list')" in boot
	assert '#ff-target-preview' in boot
	assert '#ff-target-gallery' not in boot


def test_gallery_select_updates_preview_target(tmp_path : Path) -> None:
	from facefusion.uis.components import target

	first = _touch(tmp_path / 'alpha.jpg')
	second = _touch(tmp_path / 'beta.jpg')
	state_manager.init_item('target_paths', [ os.path.abspath(first), os.path.abspath(second) ])
	state_manager.init_item('target_path', os.path.abspath(first))

	class Select:
		index = 1

	target.select_gallery(Select())

	assert (state_manager.STATE_SET.get('ui') or {}).get('target_path') == os.path.abspath(second)
	target.step_preview(1)
	assert (state_manager.STATE_SET.get('ui') or {}).get('target_path') == os.path.abspath(first)


def test_paths_accumulate_without_duplicates(tmp_path : Path) -> None:
	first = _touch(tmp_path / 'a' / 'one.jpg')
	second = _touch(tmp_path / 'b' / 'two.mp4')

	once = append_targets([], [ first, first, str(tmp_path / 'a' / 'notes.txt') ])
	twice = append_targets(once, [ first, second ])

	assert once == [ os.path.abspath(first) ]
	assert twice == [ os.path.abspath(first), os.path.abspath(second) ]


def test_output_names_use_target_name_then_hash(tmp_path : Path) -> None:
	folder_a = _touch(tmp_path / 'a' / 'one.jpg')
	folder_b = _touch(tmp_path / 'b' / 'one.jpg')
	video = _touch(tmp_path / 'b' / 'clip.mp4')
	output = tmp_path / 'out'
	output.mkdir()
	(output / 'one.jpg').write_bytes(b'exists')

	pairs = plan_batch_outputs(str(output), [ folder_a, folder_b, video ])
	names = [ os.path.basename(planned) for _target, planned in pairs ]

	assert names[2] == 'clip.mp4'
	assert names[0] != 'one.jpg'
	assert names[1] != 'one.jpg'
	assert names[0] != names[1]
	assert all(name.startswith('one-') and name.endswith('.jpg') for name in names[:2])

	steps = build_batch_steps({ 'source_paths': [ 'face-a.jpg', 'face-b.jpg' ] }, [ folder_a, video ], str(output))

	assert len(steps) == 2
	assert steps[0]['source_paths'] == [ 'face-a.jpg', 'face-b.jpg' ]
	assert steps[1]['source_paths'] == [ 'face-a.jpg', 'face-b.jpg' ]
	assert steps[0]['target_path'] != steps[1]['target_path']
	assert steps[0]['output_path'] != steps[1]['output_path']


def test_ui_adds_two_folders_and_a_file(tmp_path : Path) -> None:
	from facefusion.uis.components import target

	translator.set_language('zh')
	state_manager.init_item('target_path', None)
	state_manager.init_item('target_paths', None)
	folder_a = tmp_path / 'a'
	folder_b = tmp_path / 'b'
	_touch(folder_a / 'alpha.jpg')
	_touch(folder_a / 'nested' / 'skip.jpg')
	_touch(folder_b / 'beta.mp4')
	extra = _touch(tmp_path / 'extra.png')

	with gradio.Blocks():
		target.render()

	assert target.TARGET_FOLDER_BUTTON.value == '添加文件夹'
	assert target.TARGET_REMOVE_BUTTON.value == '移除选中'
	assert target.TARGET_CLEAR_BUTTON.value == '清空全部'
	assert '添加文件夹' in target.TARGET_FILE.label or target.TARGET_FILE.label == '添加文件'

	first = target.add_folder(str(folder_a), False)
	second = target.add_folder(str(folder_b), False)

	class Upload:
		def __init__(self, name : str) -> None:
			self.name = name

	listed = target.add_files([ Upload(extra) ])
	values = _choice_values(listed[1])

	assert len(values) == 3
	assert any(path.endswith('alpha.jpg') for path in values)
	assert any(path.endswith('beta.mp4') for path in values)
	assert any(path.endswith('extra.png') for path in values)
	assert all('skip.jpg' not in path for path in values)
	assert '3 个目标' in listed[0].value
	assert '图片 2' in listed[0].value
	assert '视频 1' in listed[0].value
	assert listed[3].visible is True
	assert first[1].choices
	assert len(_choice_values(second[1])) == 2

	removed = target.remove_selected([ values[0] ])
	assert len(_choice_values(removed[1])) == 2
	assert removed[7].visible is True

	current = target.remove_current()
	assert len(_choice_values(current[1])) == 1
	assert current[7].visible is True

	cleared = target.clear_targets()
	assert _choice_values(cleared[1]) == []
	assert cleared[7].visible is False
	assert state_manager.get_item('target_path') is None


def _ensure_step_keys() -> None:
	needed = [ 'source_paths', 'target_path', 'output_path' ]
	missing = [ key for key in needed if key not in job_store.get_step_keys() ]

	if missing:
		job_store.register_step_keys(missing)


def test_one_target_stays_a_single_step(tmp_path : Path, monkeypatch : pytest.MonkeyPatch) -> None:
	from facefusion.uis.components import instant_runner

	_ensure_step_keys()
	portrait = _touch(tmp_path / 'portrait.jpg')
	output = tmp_path / 'out'
	output.mkdir()
	jobs = tmp_path / 'jobs'
	state_manager.init_item('jobs_path', str(jobs))
	state_manager.init_item('output_path', str(output))
	state_manager.init_item('source_paths', [ 'face.jpg' ])
	state_manager.init_item('target_path', portrait)
	state_manager.init_item('target_paths', None)
	captured = {}

	def fake_run(job_id : str, process_step : object, **_kwargs : object) -> bool:
		captured['steps'] = job_manager.get_steps(job_id)
		captured['process_step'] = process_step
		return True

	monkeypatch.setattr('facefusion.uis.components.instant_runner.job_runner.run_job', fake_run)
	instant_runner.run()

	assert len(captured['steps']) == 1
	assert captured['steps'][0]['args']['target_path'] == portrait
	assert captured['steps'][0]['args']['source_paths'] == [ 'face.jpg' ]
	output_name = os.path.basename(captured['steps'][0]['args']['output_path'])
	assert output_name == 'portrait.jpg'
	assert state_manager.get_item('output_path') == str(output)
	assert captured['process_step'].__name__ == 'process_step'


def test_start_with_two_targets_queues_batch(tmp_path : Path, monkeypatch : pytest.MonkeyPatch) -> None:
	from facefusion.uis.components import instant_runner

	_ensure_step_keys()
	translator.set_language('zh')
	first = _touch(tmp_path / 'a' / 'alpha.jpg')
	second = _touch(tmp_path / 'b' / 'beta.mp4')
	output = tmp_path / 'out'
	output.mkdir()
	jobs = tmp_path / 'jobs'
	sources = [ _touch(tmp_path / 'face-a.jpg'), _touch(tmp_path / 'face-b.jpg') ]
	state_manager.init_item('jobs_path', str(jobs))
	state_manager.init_item('output_path', str(output))
	state_manager.init_item('source_paths', sources)
	state_manager.init_item('target_paths', [ first, second ])
	state_manager.init_item('target_path', first)
	captured = {}

	def fake_run(job_id : str, process_step : object, **_kwargs : object) -> bool:
		captured['job_id'] = job_id
		captured['steps'] = job_manager.get_steps(job_id)
		captured['process_step'] = process_step
		return True

	monkeypatch.setattr('facefusion.uis.components.instant_runner.job_runner.run_job', fake_run)
	result = instant_runner.run()

	assert len(captured['steps']) == 2
	assert captured['steps'][0]['args']['source_paths'] == sources
	assert captured['steps'][1]['args']['source_paths'] == sources
	assert os.path.basename(captured['steps'][0]['args']['output_path']) == 'alpha.jpg'
	assert os.path.basename(captured['steps'][1]['args']['output_path']) == 'beta.mp4'
	assert captured['process_step'].__name__ == 'process_step'
	assert state_manager.get_item('output_path') == str(output)
	assert state_manager.get_item('target_paths') == [ os.path.abspath(first), os.path.abspath(second) ]
	assert '2' in snapshot()['label']
	assert result[2].value is None or result[3].value


def test_batch_job_runs_each_target_and_reports_progress(tmp_path : Path) -> None:
	translator.set_language('zh')
	first = _touch(tmp_path / 'a' / 'alpha.jpg')
	second = _touch(tmp_path / 'b' / 'beta.jpg')
	output = tmp_path / 'out'
	output.mkdir()
	state_manager.init_item('jobs_path', str(tmp_path / 'jobs'))
	steps = build_batch_steps({ 'source_paths': [ 'face.jpg' ] }, [ first, second ], str(output))
	job_id = queue_batch_job(steps)
	labels = []

	def fake_step(step_job_id : str, step_index : int, step_args : dict) -> bool:
		total = job_manager.count_step_total(step_job_id)
		label = translator.get('processing_step').format(step_current = step_index + 1, step_total = total)
		labels.append(label)
		set_label(label)
		Path(step_args['output_path']).write_bytes(b'ok')
		return True

	assert job_id
	assert job_runner.run_job(job_id, fake_step) is True
	assert labels == [ '正在处理第 1 / 2 步', '正在处理第 2 / 2 步' ]
	assert (output / 'alpha.jpg').read_bytes() == b'ok'
	assert (output / 'beta.jpg').read_bytes() == b'ok'
	assert snapshot()['label'] == labels[-1]


def test_multi_step_progress_uses_existing_status_bar(monkeypatch : pytest.MonkeyPatch) -> None:
	from facefusion import core

	translator.set_language('zh')
	monkeypatch.setattr(core, 'apply_args', lambda *args, **kwargs : None)
	monkeypatch.setattr(core, 'common_pre_check', lambda : False)
	monkeypatch.setattr(core.job_manager, 'count_step_total', lambda job_id : 1)
	reset()

	assert core.process_step('job', 0, {}) is False
	assert snapshot()['kind'] == 'idle'

	monkeypatch.setattr(core.job_manager, 'count_step_total', lambda job_id : 4)
	assert core.process_step('job', 0, {}) is False
	assert snapshot()['label'] == '正在处理第 1 / 4 步'


def test_output_naming_modes_for_single_and_batch(tmp_path : Path) -> None:
	from facefusion.uis.batch_targets import resolve_single_output_path, sanitize_output_tag

	first = _touch(tmp_path / 'in' / 'portrait.jpg')
	second = _touch(tmp_path / 'in' / 'clip.mp4')
	output = tmp_path / 'out'
	output.mkdir()

	assert sanitize_output_tag('  _out  ') == '_out'
	assert sanitize_output_tag('/\\:*?"<>|') == '_facefusion'
	assert os.path.basename(resolve_single_output_path(str(output), first, naming_mode = 'original')) == 'portrait.jpg'
	assert os.path.basename(resolve_single_output_path(str(output), first, naming_mode = 'tagged', output_tag = '_ff')) == 'portrait_ff.jpg'

	original_pairs = plan_batch_outputs(str(output), [ first, second ], naming_mode = 'original')
	tagged_pairs = plan_batch_outputs(str(output), [ first, second ], naming_mode = 'tagged', output_tag = '_facefusion')
	assert [ os.path.basename(item[1]) for item in original_pairs ] == [ 'portrait.jpg', 'clip.mp4' ]
	assert [ os.path.basename(item[1]) for item in tagged_pairs ] == [ 'portrait_facefusion.jpg', 'clip_facefusion.mp4' ]


def test_instant_runner_start_opens_naming_modal(tmp_path : Path) -> None:
	from facefusion.uis.components import instant_runner

	translator.set_language('zh')
	state_manager.init_item('jobs_path', str(tmp_path / 'jobs'))
	state_manager.init_item('ui_workflow', 'instant_runner')

	with gradio.Blocks():
		instant_runner.render()

	assert instant_runner.INSTANT_RUNNER_NAMING_MODAL is not None
	assert 'is-open' not in instant_runner.INSTANT_RUNNER_NAMING_MODAL.elem_classes
	assert instant_runner.INSTANT_RUNNER_KEEP_NAME_BUTTON.value == '维持原文件名'
	assert instant_runner.INSTANT_RUNNER_TAG_NAME_BUTTON.value == '加上输出标识'
	modal_update, resume_box_update, _, _ = instant_runner.open_naming_modal()
	assert 'is-open' in modal_update['elem_classes']
	assert 'is-visible' not in resume_box_update['elem_classes']
	assert 'is-open' not in instant_runner.close_naming_modal()['elem_classes']


def test_stop_keeps_completed_outputs_and_allows_resume(tmp_path : Path) -> None:
	from facefusion import process_manager
	from facefusion.uis.batch_targets import find_resumable_batch_job

	translator.set_language('zh')
	first = _touch(tmp_path / 'in' / 'a.jpg')
	second = _touch(tmp_path / 'in' / 'b.jpg')
	third = _touch(tmp_path / 'in' / 'c.jpg')
	output = tmp_path / 'out'
	output.mkdir()
	state_manager.init_item('jobs_path', str(tmp_path / 'jobs'))
	steps = build_batch_steps({ 'source_paths': [ 'face.jpg' ] }, [ first, second, third ], str(output))
	job_id = queue_batch_job(steps)
	assert job_id

	executed = []

	def stop_on_second(step_job_id : str, step_index : int, step_args : dict) -> bool:
		executed.append(step_index)
		if step_index == 1:
			process_manager.stop()
			return False
		Path(step_args['output_path']).write_bytes(b'done-' + str(step_index).encode())
		return True

	process_manager.start()
	assert job_runner.run_job(job_id, stop_on_second, continue_on_error = True) is False
	# Step 0 output MUST still exist at its final filename!
	assert (output / 'a.jpg').read_bytes() == b'done-0'
	assert not (output / 'b.jpg').exists()

	resumable = find_resumable_batch_job()
	assert resumable is not None
	assert resumable['job_id'] == job_id
	assert resumable['completed'] == 1
	assert resumable['remaining'] == 2

	process_manager.start()
	resumed_executed = []

	def finish_rest(step_job_id : str, step_index : int, step_args : dict) -> bool:
		resumed_executed.append(step_index)
		Path(step_args['output_path']).write_bytes(b'done-' + str(step_index).encode())
		return True

	assert job_runner.resume_job(job_id, finish_rest, continue_on_error = True) is True
	assert resumed_executed == [ 1, 2 ]
	assert (output / 'a.jpg').read_bytes() == b'done-0'
	assert (output / 'b.jpg').read_bytes() == b'done-1'
	assert (output / 'c.jpg').read_bytes() == b'done-2'
	assert find_resumable_batch_job() is None


def test_target_bulk_delete_by_indices(tmp_path : Path) -> None:
	from facefusion.uis.components import target

	translator.set_language('zh')
	paths = [ _touch(tmp_path / f'img-{i}.jpg') for i in range(5) ]
	state_manager.init_item('target_paths', paths)
	state_manager.init_item('target_path', paths[0])

	removed = target.remove_by_selection('1,2,3', [])
	assert [ os.path.basename(p) for p in _choice_values(removed[1]) ] == [ 'img-0.jpg', 'img-4.jpg' ]
	assert removed[-1] == ''
