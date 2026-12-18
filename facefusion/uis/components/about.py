from typing import Optional

import gradio

from facefusion import metadata, translator
from facefusion.uis.components import language as language_component
from facefusion.uis.components import quit as quit_component
from facefusion.uis.components import theme as theme_component

CONTACT_BUTTON : Optional[gradio.Button] = None


def render() -> None:
	global CONTACT_BUTTON

	with gradio.Row(elem_classes = [ 'shell-chrome' ]):
		with gradio.Row(elem_classes = [ 'shell-brand-row' ]):
			gradio.Markdown(
				value = '**' + metadata.get('name') + '**',
				elem_classes = [ 'shell-brand' ]
			)
			gradio.Markdown(
				value = metadata.get('version'),
				elem_classes = [ 'shell-version' ]
			)
		with gradio.Row(elem_classes = [ 'shell-chrome-actions' ]):
			CONTACT_BUTTON = gradio.Button(
				value = translator.get('about.contact'),
				link = theme_component.BILIBILI_URL,
				size = 'sm',
				scale = 0,
				min_width = 96
			)
			language_component.render()
			theme_component.render()
			quit_component.render()


def render_page() -> None:
	gradio.Markdown(
		value = translator.get('uis.about_markdown').format(
			name = metadata.get('name'),
			version = metadata.get('version')
		),
		elem_classes = [ 'shell-about', 'tutorial-copy' ]
	)


def listen() -> None:
	language_component.listen()
	theme_component.listen()
	quit_component.listen()
