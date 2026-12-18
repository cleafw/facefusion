import tempfile
from pathlib import Path

import gradio

from facefusion import state_manager, translator
from facefusion.uis.components.ui_workflow import mode_classes
from facefusion.uis.job_board import build_job_choices, build_step_choices, coerce_step


def test_job_choices_are_numbered_and_never_use_none() -> None:
	translator.set_language('zh')
	choices, value = build_job_choices([ ('alpha', 'queued', 2), ('beta', 'failed', 1) ], None)

	assert value == 'alpha'
	assert choices[0][0].startswith('1.')
	assert '排队' in choices[0][0]
	assert '2 步' in choices[0][0]
	assert choices[1][0].startswith('2.')
	assert '失败' in choices[1][0]
	assert all(choice[1] != 'none' for choice in choices)

	kept, kept_value = build_job_choices([ ('alpha', 'queued', 2), ('beta', 'failed', 1) ], 'beta')
	assert kept_value == 'beta'
	assert len(kept) == 2

	empty, empty_value = build_job_choices([], 'alpha')
	assert empty == []
	assert empty_value is None


def test_step_choices_are_one_based_labels() -> None:
	translator.set_language('zh')
	choices, value = build_step_choices(2, None)

	assert choices == [ ('步骤 1', 0), ('步骤 2', 1) ]
	assert value == 0
	assert build_step_choices(0, 0) == ([], None)
	assert coerce_step('none') is None
	assert coerce_step(1) == 1
	assert coerce_step(None) is None


def test_inactive_mode_stays_mounted_class() -> None:
	assert 'is-inactive' in mode_classes('job_runner', False)
	assert 'is-inactive' not in mode_classes('job_runner', True)
	assert 'shell-job-mode-job_runner' in mode_classes('job_runner', True)


def test_job_panels_render_list_actions_without_none() -> None:
	translator.set_language('zh')
	state_manager.init_item('language', 'zh')
	state_manager.init_item('ui_workflow', 'job_runner')

	with tempfile.TemporaryDirectory() as temporary_directory:
		state_manager.init_item('jobs_path', str(Path(temporary_directory)))
		_render_and_assert_panels()


def _render_and_assert_panels() -> None:
	from facefusion.uis.components import instant_runner, job_manager, job_runner, ui_workflow

	with gradio.Blocks():
		ui_workflow.render()
		instant_runner.render()
		job_runner.render()
		job_manager.render()

	demo = ui_workflow.UI_WORKFLOW_DROPDOWN
	assert type(demo).__name__ == 'Radio'
	assert demo.label == '界面工作流'
	assert demo.value == 'job_runner'

	job_list = job_runner.JOB_RUNNER_JOB_LIST
	assert type(job_list).__name__ == 'Radio'
	assert job_list.label == '任务'
	assert job_list.choices == [] or all(choice[1] != 'none' for choice in job_list.choices)
	assert job_runner.JOB_RUNNER_RUN_BUTTON.value == '运行任务'
	assert job_runner.JOB_RUNNER_RUN_BUTTON.interactive is False
	assert job_manager.JOB_MANAGER_CREATE_BUTTON.value == '创建任务'
	assert job_manager.JOB_MANAGER_EMPTY.visible is True
	assert 'is-inactive' in job_manager.JOB_MANAGER_WRAPPER.elem_classes
	assert 'is-inactive' not in job_runner.JOB_RUNNER_WRAPPER.elem_classes
	assert all(choice[1] != 'none' for choice in job_list.choices)
	assert job_runner.JOB_RUNNER_RUN_BUTTON.value != '开始'


if __name__ == '__main__':
	test_job_choices_are_numbered_and_never_use_none()
	test_step_choices_are_one_based_labels()
	test_inactive_mode_stays_mounted_class()
	test_job_panels_render_list_actions_without_none()
	print('job-board ui checks passed')
