import json
import threading
from time import sleep
from typing import Optional

import gradio

from facefusion import translator
from facefusion.exit_helper import shutdown_process

UI_BLOCKS : Optional[gradio.Blocks] = None
QUIT_BUTTON : Optional[gradio.Button] = None


def bind_blocks(blocks : Optional[gradio.Blocks]) -> None:
	global UI_BLOCKS

	UI_BLOCKS = blocks


def confirm_script() -> str:
	message = json.dumps(translator.get('uis.quit_confirm'), ensure_ascii = False)

	return '\n'.join(
	[
		'() => {',
		'\tif (!window.confirm(' + message + ')) {',
		"\t\tthrow new Error('quit-cancelled');",
		'\t}',
		'}'
	])


def render() -> None:
	global QUIT_BUTTON

	QUIT_BUTTON = gradio.Button(
		value = translator.get('uis.quit_button'),
		variant = 'stop',
		size = 'sm',
		scale = 0,
		min_width = 72,
		elem_id = 'shell-quit',
		elem_classes = [ 'shell-quit' ]
	)


def listen() -> None:
	QUIT_BUTTON.click(request_shutdown, js = confirm_script(), queue = False, show_progress = 'hidden')


def request_shutdown() -> None:
	threading.Thread(target = stop_interface, name = 'facefusion-quit', daemon = True).start()


def stop_interface() -> None:
	sleep(0.35)
	closer = threading.Thread(target = close_blocks, name = 'facefusion-quit-close', daemon = True)
	closer.start()
	closer.join(timeout = 2)
	shutdown_process(0)


def close_blocks() -> None:
	blocks = UI_BLOCKS

	if blocks is None:
		return

	blocks.close()
