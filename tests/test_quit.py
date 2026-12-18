from unittest.mock import patch

import gradio

from facefusion import state_manager, translator
from facefusion.uis.components import quit as quit_component


def test_quit_confirm_script_cancels_unless_accepted() -> None:
	translator.set_language('zh')
	script = quit_component.confirm_script()

	assert '确定退出 FaceFusion' in script
	assert "throw new Error('quit-cancelled')" in script
	assert 'Ctrl+C' in translator.get('uis.about_markdown')

	translator.set_language('en')

	assert translator.get('uis.quit_button') == 'Quit'
	assert 'Quit FaceFusion' in quit_component.confirm_script()
	assert 'Ctrl+C' in translator.get('uis.about_markdown')


def test_quit_button_asks_before_shutdown() -> None:
	translator.set_language('zh')
	state_manager.init_item('language', 'zh')
	state_manager.init_item('config_path', 'facefusion.ini')

	with gradio.Blocks() as demo:
		quit_component.render()
		quit_component.listen()

	scripts = [ dependency.js for dependency in demo.fns.values() if getattr(dependency, 'js', None) ]

	assert quit_component.QUIT_BUTTON.value == '退出'
	assert any(script and 'quit-cancelled' in script for script in scripts)


def test_stop_interface_closes_server_then_exits() -> None:
	closed = []
	exited = []

	class FakeBlocks:
		def close(self) -> None:
			closed.append(True)

	quit_component.bind_blocks(FakeBlocks())

	with patch('facefusion.uis.components.quit.sleep', lambda _seconds : None), \
		patch('facefusion.exit_helper.fatal_exit', lambda code : exited.append(code)), \
		patch('facefusion.exit_helper.process_manager.is_processing', lambda : False), \
		patch('facefusion.exit_helper.state_manager.get_item', lambda _key : None):
		quit_component.stop_interface()

	assert closed == [ True ]
	assert exited == [ 0 ]
	quit_component.bind_blocks(None)
