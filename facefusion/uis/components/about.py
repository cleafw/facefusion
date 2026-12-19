from typing import Any, Optional, Tuple

import gradio

from facefusion import metadata, translator
from facefusion.ai_control import docs as api_docs
from facefusion.uis.components import language as language_component
from facefusion.uis.components import quit as quit_component
from facefusion.uis.components import theme as theme_component

CONTACT_BUTTON : Optional[gradio.Button] = None
DOCS_VIEW : Optional[gradio.Button] = None
DOCS_COPY : Optional[gradio.Button] = None
DOCS_DOWNLOAD : Optional[gradio.DownloadButton] = None
DOCS_URL : Optional[gradio.Textbox] = None
DOCS_STATUS : Optional[gradio.Markdown] = None
DOCS_OPEN : Optional[gradio.State] = None
DOCS_PANEL : Optional[gradio.Column] = None
DOCS_BODY : Optional[gradio.Markdown] = None
_DOCS_LISTENING = False

COPY_DOCS_JS = """
(url) => {
	const text = url || '';
	const fallback = () => {
		const el = document.createElement('textarea');
		el.value = text;
		el.setAttribute('readonly', '');
		el.style.position = 'fixed';
		el.style.left = '-9999px';
		document.body.appendChild(el);
		el.select();
		try { document.execCommand('copy'); } catch (error) {}
		el.remove();
	};
	if (navigator.clipboard && window.isSecureContext) {
		navigator.clipboard.writeText(text).catch(fallback);
	} else {
		fallback();
	}
	return [text];
}
"""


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
	global DOCS_VIEW, DOCS_COPY, DOCS_DOWNLOAD, DOCS_URL, DOCS_STATUS, DOCS_OPEN, DOCS_PANEL, DOCS_BODY, _DOCS_LISTENING

	_DOCS_LISTENING = False

	gradio.Markdown(
		value = translator.get('uis.about_markdown').format(
			name = metadata.get('name'),
			version = metadata.get('version')
		),
		elem_classes = [ 'shell-about', 'tutorial-copy' ]
	)
	gradio.Markdown(
		value = '**' + translator.get('about.docs_title') + '**',
		elem_classes = [ 'shell-about' ]
	)
	gradio.Markdown(
		value = access_note(),
		elem_classes = [ 'shell-about', 'ai-docs-note' ]
	)
	with gradio.Row(elem_classes = [ 'ai-docs-actions' ]):
		DOCS_VIEW = gradio.Button(
			value = translator.get('about.docs_view'),
			size = 'sm',
			scale = 0,
			min_width = 132,
			elem_id = 'ai-docs-view'
		)
		DOCS_COPY = gradio.Button(
			value = translator.get('about.docs_copy'),
			size = 'sm',
			scale = 0,
			min_width = 132,
			elem_id = 'ai-docs-copy'
		)
		DOCS_DOWNLOAD = gradio.DownloadButton(
			label = translator.get('about.docs_download'),
			value = api_docs.export_api_markdown(),
			size = 'sm',
			scale = 0,
			min_width = 132,
			elem_id = 'ai-docs-download'
		)
	DOCS_URL = gradio.Textbox(
		label = translator.get('about.docs_url_label'),
		value = api_docs.public_docs_url(),
		interactive = False,
		elem_id = 'ai-docs-url',
		elem_classes = [ 'ai-docs-url' ]
	)
	DOCS_STATUS = gradio.Markdown(value = '', elem_classes = [ 'ai-docs-status' ])
	DOCS_OPEN = gradio.State(False)
	with gradio.Column(visible = False, elem_id = 'ai-docs-panel') as DOCS_PANEL:
		with gradio.Accordion(label = translator.get('about.docs_panel'), open = True):
			DOCS_BODY = gradio.Markdown(
				value = '',
				elem_classes = [ 'shell-about', 'tutorial-copy', 'ai-docs-body' ],
				elem_id = 'ai-docs-body'
			)


def access_note() -> str:
	url = api_docs.public_docs_url()

	if api_docs.http_is_running():
		return translator.get('about.docs_online_note').format(url = url)

	return translator.get('about.docs_offline_note').format(url = url)


def show_api_docs(opened : bool) -> Tuple[bool, Any, Any]:
	opened = not bool(opened)

	if not opened:
		return opened, gradio.update(visible = False), gradio.update()

	return opened, gradio.update(visible = True), gradio.update(value = api_docs.render_markdown())


def mark_docs_copied(_url : str) -> str:
	return translator.get('about.docs_copied')


def listen() -> None:
	global _DOCS_LISTENING

	language_component.listen()
	theme_component.listen()
	quit_component.listen()

	if DOCS_VIEW is None or DOCS_COPY is None or DOCS_OPEN is None or DOCS_PANEL is None or DOCS_BODY is None or DOCS_URL is None or DOCS_STATUS is None or _DOCS_LISTENING:
		return

	_DOCS_LISTENING = True
	DOCS_VIEW.click(show_api_docs, inputs = DOCS_OPEN, outputs = [ DOCS_OPEN, DOCS_PANEL, DOCS_BODY ])
	DOCS_COPY.click(mark_docs_copied, inputs = DOCS_URL, outputs = DOCS_STATUS, js = COPY_DOCS_JS, queue = False, show_progress = 'hidden')
