import tempfile
from pathlib import Path

import gradio
import pytest

from facefusion import config, state_manager
from facefusion.uis.components import output


@pytest.fixture(autouse = True)
def restore_path_state():
	previous_config_path = state_manager.get_item('config_path')
	previous_output_path = state_manager.get_item('output_path')

	yield

	state_manager.init_item('config_path', previous_config_path)
	state_manager.init_item('output_path', previous_output_path)
	config.get_static_config_parser.cache_clear()


def test_output_path_persists_across_restart() -> None:
	with tempfile.TemporaryDirectory() as temporary_directory:
		_test_output_path_persists_across_restart(Path(temporary_directory))


def _test_output_path_persists_across_restart(tmp_path : Path) -> None:
	config_path = tmp_path / 'facefusion.ini'
	config_path.write_text('[paths]\ntemp_path = \noutput_path = \n\n[misc]\nlanguage = zh\n', encoding = 'utf-8')
	custom_directory = tmp_path / 'custom-output'
	state_manager.init_item('config_path', str(config_path))
	state_manager.init_item('output_path', None)
	config.get_static_config_parser.cache_clear()

	assert output.resolve_startup_output_path() == output.default_output_directory()
	assert 'output_path = \n' in config_path.read_text(encoding = 'utf-8')

	output.update_output_path(str(custom_directory))

	assert custom_directory.is_dir()
	saved = config_path.read_text(encoding = 'utf-8')
	assert 'output_path = ' + str(custom_directory) in saved
	assert 'language = zh' in saved
	assert 'temp_path = ' in saved

	state_manager.init_item('output_path', None)
	config.get_static_config_parser.cache_clear()
	state_manager.init_item('output_path', config.get_str_value('paths', 'output_path'))

	assert output.resolve_startup_output_path() == str(custom_directory)
	with gradio.Blocks():
		output.render()
	assert output.OUTPUT_PATH_TEXTBOX.value == str(custom_directory)


def test_output_path_creates_missing_directory_and_keeps_other_settings() -> None:
	with tempfile.TemporaryDirectory() as temporary_directory:
		tmp_path = Path(temporary_directory)
		config_path = tmp_path / 'facefusion.ini'
		remembered = tmp_path / 'missing-folder'
		percent_folder = tmp_path / '100%_done'
		config_path.write_text('[paths]\noutput_path = ' + str(remembered) + '\n\n[uis]\nui_theme = dark\n', encoding = 'utf-8')
		state_manager.init_item('config_path', str(config_path))
		state_manager.init_item('output_path', None)
		config.get_static_config_parser.cache_clear()

		assert output.resolve_startup_output_path() == str(remembered)
		assert remembered.is_dir()

		file_path = tmp_path / 'clips' / 'result.mp4'
		output.update_output_path(str(file_path))
		assert file_path.parent.is_dir()
		assert not file_path.exists()
		assert config.get_str_value('paths', 'output_path') == str(file_path)

		output.update_output_path(str(percent_folder))
		assert percent_folder.is_dir()
		assert config.get_str_value('paths', 'output_path') == str(percent_folder)
		saved = config_path.read_text(encoding = 'utf-8')
		assert 'ui_theme = dark' in saved
		assert '100%%_done' in saved

		explicit = tmp_path / 'cli-output'
		explicit.mkdir()
		state_manager.init_item('output_path', str(explicit))
		assert output.resolve_startup_output_path() == str(explicit)
		assert '100%%_done' in config_path.read_text(encoding = 'utf-8')


def test_invalid_output_path_falls_back_without_replacing_saved_path() -> None:
	with tempfile.TemporaryDirectory() as temporary_directory:
		tmp_path = Path(temporary_directory)
		config_path = tmp_path / 'facefusion.ini'
		remembered = tmp_path / 'kept'
		remembered.mkdir()
		config_path.write_text('[paths]\noutput_path = ' + str(remembered) + '\n', encoding = 'utf-8')
		state_manager.init_item('config_path', str(config_path))
		state_manager.init_item('output_path', str(remembered))
		config.get_static_config_parser.cache_clear()

		output.update_output_path('C:\\invalid?name')

		assert output.resolve_startup_output_path() == str(remembered)
		assert config.get_str_value('paths', 'output_path') == str(remembered)
