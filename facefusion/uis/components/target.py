import os
from typing import List, Optional, Sequence, Tuple

import gradio

from facefusion import state_manager, translator
from facefusion.face_store import clear_faces
from facefusion.filesystem import is_directory, is_image, is_video
from facefusion.uis.batch_targets import TARGET_LIST_LIMIT, active_targets, append_targets, choice_label, ensure_session_targets, gallery_items, is_media, neighbor_target, normalize_path, preview_target, remember_targets, remove_targets, scan_directory, session_targets, upload_paths
from facefusion.uis.core import register_ui_component
from facefusion.uis.types import ComponentOptions


TARGET_FILE : Optional[gradio.File] = None
TARGET_FOLDER : Optional[gradio.Textbox] = None
TARGET_FOLDER_BUTTON : Optional[gradio.Button] = None
TARGET_RECURSIVE : Optional[gradio.Checkbox] = None
TARGET_COUNT : Optional[gradio.Markdown] = None
TARGET_LIST : Optional[gradio.CheckboxGroup] = None
TARGET_VIEW : Optional[gradio.Radio] = None
TARGET_BROWSER : Optional[gradio.Column] = None
TARGET_PREVIEW : Optional[gradio.Dropdown] = None
TARGET_GALLERY : Optional[gradio.Gallery] = None
TARGET_PREV_BUTTON : Optional[gradio.Button] = None
TARGET_NEXT_BUTTON : Optional[gradio.Button] = None
TARGET_REMOVE_BUTTON : Optional[gradio.Button] = None
TARGET_CLEAR_BUTTON : Optional[gradio.Button] = None
TARGET_IMAGE : Optional[gradio.Image] = None
TARGET_VIDEO : Optional[gradio.Video] = None
TARGET_REMOVE_CURRENT_BUTTON : Optional[gradio.Button] = None
TARGET_SELECT_ALL_BUTTON : Optional[gradio.Button] = None
TARGET_SELECT_CLEAR_BUTTON : Optional[gradio.Button] = None
TARGET_BULK_DELETE_BUTTON : Optional[gradio.Button] = None
TARGET_SELECTED_INDICES : Optional[gradio.Textbox] = None

TARGET_VIEWS = [ 'list', 'thumbs' ]
CURRENT_VIEW = 'list'
GALLERY_COLUMNS = 2
GALLERY_ROWS = 5
GALLERY_HEIGHT = 'auto'


def render() -> None:
	global TARGET_FILE
	global TARGET_FOLDER
	global TARGET_FOLDER_BUTTON
	global TARGET_RECURSIVE
	global TARGET_COUNT
	global TARGET_LIST
	global TARGET_VIEW
	global TARGET_BROWSER
	global TARGET_PREVIEW
	global TARGET_GALLERY
	global TARGET_PREV_BUTTON
	global TARGET_NEXT_BUTTON
	global TARGET_REMOVE_BUTTON
	global TARGET_CLEAR_BUTTON
	global TARGET_IMAGE
	global TARGET_VIDEO
	global TARGET_REMOVE_CURRENT_BUTTON
	global TARGET_SELECT_ALL_BUTTON
	global TARGET_SELECT_CLEAR_BUTTON
	global TARGET_BULK_DELETE_BUTTON
	global TARGET_SELECTED_INDICES

	paths = ensure_session_targets()
	preview = preview_target(paths, state_manager.get_item('target_path'))
	remember_targets(paths, preview)
	choices = target_choices(paths)
	view = current_view()

	TARGET_FILE = gradio.File(
		label = translator.get('uis.target_add_files'),
		file_count = 'multiple',
		height = 76,
		elem_classes = [ 'ff-compact-file' ]
	)
	TARGET_COUNT = gradio.Markdown(
		value = describe_targets(paths),
		elem_classes = 'upload-help'
	)
	TARGET_VIEW = gradio.Radio(
		label = translator.get('uis.target_view'),
		choices = view_choices(),
		value = view,
		visible = len(paths) > 0,
		elem_id = 'ff-target-view',
		elem_classes = [ 'ff-target-view' ]
	)
	with gradio.Column(elem_id = 'ff-target-browser', elem_classes = browser_classes(view)) as browser:
		TARGET_BROWSER = browser
		with gradio.Row(elem_classes = [ 'ff-target-bulk-bar' ]):
			TARGET_SELECT_ALL_BUTTON = gradio.Button(
				value = translator.get('uis.target_select_all') or '全选',
				size = 'sm',
				scale = 0,
				min_width = 56,
				elem_id = 'ff-target-select-all'
			)
			TARGET_SELECT_CLEAR_BUTTON = gradio.Button(
				value = translator.get('uis.target_select_clear') or '取消选择',
				size = 'sm',
				scale = 0,
				min_width = 68,
				elem_id = 'ff-target-select-clear'
			)
			TARGET_BULK_DELETE_BUTTON = gradio.Button(
				value = translator.get('uis.target_delete_selected') or '删除选中',
				variant = 'stop',
				size = 'sm',
				scale = 1,
				min_width = 84,
				elem_id = 'ff-target-bulk-delete'
			)
		TARGET_SELECTED_INDICES = gradio.Textbox(
			value = '',
			show_label = False,
			elem_id = 'ff-target-selected-indices',
			elem_classes = [ 'ff-hidden-state' ]
		)
		TARGET_PREVIEW = gradio.Dropdown(
			label = translator.get('uis.target_preview'),
			info = translator.get('uis.target_preview_info'),
			choices = choices,
			value = preview,
			visible = len(paths) > 1,
			filterable = False,
			allow_custom_value = False,
			elem_id = 'ff-target-preview'
		)
		TARGET_LIST = gradio.CheckboxGroup(
			label = translator.get('uis.target_list'),
			choices = choices,
			value = [],
			elem_id = 'ff-target-list',
			elem_classes = [ 'target-list' ]
		)
		TARGET_GALLERY = gradio.Gallery(**gallery_options(paths, preview, visible = len(paths) > 0))
		with gradio.Row(elem_classes = [ 'ff-target-step' ]):
			TARGET_PREV_BUTTON = gradio.Button(
				value = translator.get('uis.target_preview_prev'),
				elem_id = 'ff-target-prev',
				elem_classes = [ 'ff-target-step-btn' ]
			)
			TARGET_NEXT_BUTTON = gradio.Button(
				value = translator.get('uis.target_preview_next'),
				elem_id = 'ff-target-next',
				elem_classes = [ 'ff-target-step-btn' ]
			)
	target_image_options : ComponentOptions =\
	{
		'show_label': False,
		'visible': False,
		'height': 156,
		'elem_classes': [ 'ff-media-thumb', 'ff-target-image' ]
	}
	target_video_options : ComponentOptions =\
	{
		'show_label': False,
		'visible': False,
		'height': 156,
		'elem_classes': [ 'ff-media-thumb', 'ff-target-video' ]
	}
	if preview and is_image(preview):
		target_image_options['value'] = preview
		target_image_options['visible'] = True
	if preview and is_video(preview):
		target_video_options['value'] = preview
		target_video_options['visible'] = True
	with gradio.Column(elem_classes = [ 'ff-media-slot' ]):
		TARGET_IMAGE = gradio.Image(**target_image_options)
		TARGET_VIDEO = gradio.Video(**target_video_options)
		TARGET_REMOVE_CURRENT_BUTTON = media_remove_button(bool(preview))
	with gradio.Accordion(label = translator.get('uis.target_batch_accordion'), open = False, elem_classes = [ 'ff-sub-accordion' ]):
		with gradio.Row(elem_classes = [ 'target-actions' ]):
			TARGET_FOLDER = gradio.Textbox(
				label = translator.get('uis.target_folder_path'),
				max_lines = 1,
				scale = 4
			)
			TARGET_FOLDER_BUTTON = gradio.Button(
				value = translator.get('uis.target_add_folder'),
				size = 'sm',
				scale = 1,
				min_width = 108
			)
		TARGET_RECURSIVE = gradio.Checkbox(
			label = translator.get('uis.target_recursive'),
			value = False
		)
		with gradio.Row(elem_classes = [ 'target-actions' ]):
			TARGET_REMOVE_BUTTON = gradio.Button(
				value = translator.get('uis.target_remove'),
				size = 'sm'
			)
			TARGET_CLEAR_BUTTON = gradio.Button(
				value = translator.get('uis.target_clear'),
				size = 'sm'
			)
	register_ui_component('target_image', TARGET_IMAGE)
	register_ui_component('target_video', TARGET_VIDEO)


def listen() -> None:
	list_outputs = [ TARGET_COUNT, TARGET_LIST, TARGET_VIEW, TARGET_PREVIEW, TARGET_GALLERY, TARGET_IMAGE, TARGET_VIDEO, TARGET_REMOVE_CURRENT_BUTTON ]
	browse_outputs = [ TARGET_PREVIEW, TARGET_GALLERY, TARGET_IMAGE, TARGET_VIDEO, TARGET_REMOVE_CURRENT_BUTTON ]

	TARGET_FILE.change(add_files, inputs = TARGET_FILE, outputs = list_outputs + [ TARGET_FILE ], show_progress = 'hidden')
	TARGET_FOLDER_BUTTON.click(add_folder, inputs = [ TARGET_FOLDER, TARGET_RECURSIVE ], outputs = list_outputs, show_progress = 'hidden')
	TARGET_REMOVE_BUTTON.click(remove_selected, inputs = TARGET_LIST, outputs = list_outputs, show_progress = 'hidden')
	TARGET_BULK_DELETE_BUTTON.click(remove_by_selection, inputs = [ TARGET_SELECTED_INDICES, TARGET_LIST ], outputs = list_outputs + [ TARGET_SELECTED_INDICES ], show_progress = 'hidden')
	TARGET_REMOVE_CURRENT_BUTTON.click(remove_current, outputs = list_outputs, show_progress = 'hidden')
	TARGET_CLEAR_BUTTON.click(clear_targets, outputs = list_outputs, show_progress = 'hidden')
	TARGET_PREVIEW.change(select_preview, inputs = TARGET_PREVIEW, outputs = browse_outputs, show_progress = 'hidden')
	TARGET_GALLERY.select(select_gallery, outputs = browse_outputs, show_progress = 'hidden')
	TARGET_PREV_BUTTON.click(select_previous, outputs = browse_outputs, show_progress = 'hidden', queue = False)
	TARGET_NEXT_BUTTON.click(select_next, outputs = browse_outputs, show_progress = 'hidden', queue = False)
	TARGET_VIEW.change(apply_view, inputs = TARGET_VIEW, outputs = [ TARGET_VIEW, TARGET_BROWSER ], show_progress = 'hidden', queue = False, js = VIEW_APPLY_JS)


def add_files(files : object) -> Tuple:
	incoming = upload_paths(files)

	if not incoming:
		return list_view(session_targets(), state_manager.get_item('target_path')) + (gradio.skip(),)

	return store_paths(append_targets(session_targets(), incoming), added_note(session_targets(), incoming)) + (gradio.File(value = None, file_count = 'multiple', label = translator.get('uis.target_add_files'), height = 76, elem_classes = [ 'ff-compact-file' ]),)


def add_folder(folder_path : str, recursive : bool) -> Tuple:
	current = session_targets()
	normalized = normalize_path(folder_path)

	if not normalized or not os.path.exists(normalized):
		return list_view(current, state_manager.get_item('target_path'), translator.get('uis.target_folder_missing'))

	if is_media(normalized):
		incoming = [ normalized ]
		skipped = 0
	elif is_directory(normalized):
		incoming, skipped = scan_directory(normalized, bool(recursive))
	else:
		return list_view(current, state_manager.get_item('target_path'), translator.get('uis.target_folder_missing'))

	if not incoming and not skipped:
		return list_view(current, state_manager.get_item('target_path'), translator.get('uis.target_folder_empty'))

	merged = append_targets(current, incoming)
	note = added_note(current, incoming, skipped)

	if len(merged) >= TARGET_LIST_LIMIT:
		note = note + ' ' + translator.get('uis.target_list_limit').format(limit = TARGET_LIST_LIMIT)

	return store_paths(merged, note)


def parse_selected_indices(indices_text : Optional[str]) -> List[int]:
	parsed : List[int] = []

	for token in (indices_text or '').split(','):
		clean = token.strip()
		if clean.isdigit():
			value = int(clean)
			if value not in parsed:
				parsed.append(value)

	return parsed


def remove_by_selection(indices_text : Optional[str], selected : Optional[Sequence[str]]) -> Tuple:
	current = session_targets()
	to_remove : List[str] = list(selected or [])

	for index in parse_selected_indices(indices_text):
		if 0 <= index < len(current):
			to_remove.append(current[index])

	if not to_remove:
		return list_view(current, state_manager.get_item('target_path'), translator.get('uis.target_remove_none')) + ('',)

	return store_paths(remove_targets(current, to_remove)) + ('',)


def remove_selected(selected : Optional[Sequence[str]]) -> Tuple:
	current = session_targets()

	if not selected:
		return list_view(current, state_manager.get_item('target_path'), translator.get('uis.target_remove_none'))

	return store_paths(remove_targets(current, selected))


def remove_current() -> Tuple:
	current = session_targets()
	preview = preview_target(current, state_manager.get_item('target_path'))

	if not preview:
		return list_view(current, preview)

	return store_paths(remove_targets(current, [ preview ]))


def clear_targets() -> Tuple:
	clear_faces()
	return store_paths([])


def select_preview(preview_path : Optional[str]) -> Tuple:
	paths = session_targets() or active_targets()
	chosen = preview_target(paths, preview_path)
	sync_preview(chosen)

	if isinstance(state_manager.get_item('target_paths'), list):
		remember_targets(session_targets(), chosen)
	elif chosen:
		state_manager.set_item('target_path', chosen)
	else:
		state_manager.clear_item('target_path')

	return browse_view(paths, chosen)


def select_gallery(evt : gradio.SelectData) -> Tuple:
	paths = session_targets() or active_targets()
	index = evt.index if isinstance(getattr(evt, 'index', None), int) else -1
	chosen = paths[index] if 0 <= index < len(paths) else preview_target(paths, state_manager.get_item('target_path'))
	return select_preview(chosen)


def select_previous() -> Tuple:
	return step_preview(-1)


def select_next() -> Tuple:
	return step_preview(1)


def step_preview(delta : int) -> Tuple:
	paths = session_targets() or active_targets()
	chosen = neighbor_target(paths, state_manager.get_item('target_path'), delta)
	return select_preview(chosen)


def apply_view(view : str) -> Tuple[gradio.Radio, gradio.Column]:
	chosen = set_view(view)
	return gradio.Radio(value = chosen, choices = view_choices(), label = translator.get('uis.target_view'), visible = bool(session_targets() or active_targets())), gradio.Column(elem_classes = browser_classes(chosen))


def store_paths(paths : List[str], note : Optional[str] = None) -> Tuple:
	preview = preview_target(paths, state_manager.get_item('target_path'))
	sync_preview(preview)
	remember_targets(paths, preview)
	return list_view(paths, preview, note)


def sync_preview(preview : Optional[str]) -> None:
	previous = state_manager.get_item('target_path')

	if (previous or None) != (preview or None):
		clear_faces()


def list_view(paths : Sequence[str], preview : Optional[str], note : Optional[str] = None) -> Tuple:
	choices = target_choices(paths)
	chosen = preview_target(paths, preview)

	return (
		gradio.Markdown(value = describe_targets(paths, note), elem_classes = 'upload-help'),
		gradio.CheckboxGroup(choices = choices, value = [], label = translator.get('uis.target_list'), elem_classes = [ 'target-list' ]),
		gradio.Radio(choices = view_choices(), value = current_view(), label = translator.get('uis.target_view'), visible = len(paths) > 0, elem_id = 'ff-target-view', elem_classes = [ 'ff-target-view' ]),
		*browse_view(paths, chosen)
	)


def browse_view(paths : Sequence[str], preview : Optional[str]) -> Tuple:
	choices = target_choices(paths)
	chosen = preview_target(paths, preview)

	return (
		gradio.Dropdown(choices = choices, value = chosen, visible = len(paths) > 1, label = translator.get('uis.target_preview'), info = translator.get('uis.target_preview_info'), filterable = False, allow_custom_value = False, elem_id = 'ff-target-preview'),
		gradio.Gallery(**gallery_options(paths, chosen, visible = len(paths) > 0)),
		*media_view(chosen),
		media_remove_button(bool(chosen))
	)


def media_remove_button(visible : bool) -> gradio.Button:
	return gradio.Button(
		value = '×',
		visible = visible,
		size = 'sm',
		elem_classes = [ 'ff-media-remove' ]
	)


def media_view(preview : Optional[str]) -> Tuple[gradio.Image, gradio.Video]:
	if preview and is_image(preview):
		return gradio.Image(value = preview, visible = True, show_label = False, height = 156, elem_classes = [ 'ff-media-thumb', 'ff-target-image' ]), gradio.Video(value = None, visible = False, height = 156, elem_classes = [ 'ff-media-thumb', 'ff-target-video' ])

	if preview and is_video(preview):
		return gradio.Image(value = None, visible = False, show_label = False, height = 156, elem_classes = [ 'ff-media-thumb', 'ff-target-image' ]), gradio.Video(value = preview, visible = True, height = 156, elem_classes = [ 'ff-media-thumb', 'ff-target-video' ])

	return gradio.Image(value = None, visible = False, show_label = False, height = 156, elem_classes = [ 'ff-media-thumb', 'ff-target-image' ]), gradio.Video(value = None, visible = False, height = 156, elem_classes = [ 'ff-media-thumb', 'ff-target-video' ])


def target_choices(paths : Sequence[str]) -> List[Tuple[str, str]]:
	return [ (choice_label(path, paths), path) for path in paths ]


def gallery_options(paths : Sequence[str], preview : Optional[str], visible : bool) -> ComponentOptions:
	return\
	{
		'label': translator.get('uis.target_gallery'),
		'value': gallery_items(paths),
		'visible': visible,
		'columns': GALLERY_COLUMNS,
		'height': GALLERY_HEIGHT,
		'object_fit': 'cover',
		'allow_preview': False,
		'show_download_button': False,
		'show_fullscreen_button': False,
		'selected_index': preview_index(paths, preview),
		'elem_id': 'ff-target-gallery',
		'elem_classes': [ 'ff-target-gallery' ]
	}


def preview_index(paths : Sequence[str], preview : Optional[str]) -> Optional[int]:
	if not paths or not preview:
		return None

	for index, path in enumerate(paths):
		if path == preview:
			return index

	return 0


def view_choices() -> List[Tuple[str, str]]:
	return [
		(translator.get('uis.target_view_list'), 'list'),
		(translator.get('uis.target_view_thumbs'), 'thumbs')
	]


def current_view() -> str:
	return CURRENT_VIEW if CURRENT_VIEW in TARGET_VIEWS else 'list'


def set_view(view : Optional[str]) -> str:
	global CURRENT_VIEW

	CURRENT_VIEW = view if view in TARGET_VIEWS else 'list'
	return CURRENT_VIEW


def browser_classes(view : str) -> List[str]:
	return [ 'ff-target-browser', 'is-thumbs' if view == 'thumbs' else 'is-list' ]


def describe_targets(paths : Sequence[str], note : Optional[str] = None) -> str:
	if not paths:
		text = translator.get('uis.target_list_empty')
	else:
		images = sum(1 for path in paths if is_image(path))
		videos = sum(1 for path in paths if is_video(path))
		text = translator.get('uis.target_list_count').format(count = len(paths), images = images, videos = videos)

		if len(paths) > 1:
			text += ' ' + translator.get('uis.target_batch_hint')
		else:
			text += ' ' + translator.get('uis.target_single_hint')

	if note:
		return note + '\n\n' + text

	return text


def added_note(current : Sequence[str], incoming : Sequence[str], skipped : int = 0) -> str:
	merged = append_targets(current, incoming)
	added = len(merged) - len([ path for path in current if is_media(path) ])
	skipped += sum(1 for path in incoming if path and not is_media(path))

	if added <= 0 and skipped <= 0:
		return translator.get('uis.target_nothing_new')

	return translator.get('uis.target_added').format(added = max(added, 0), skipped = skipped)


VIEW_APPLY_JS = """
(view) => {
	const root = document.getElementById('ff-target-browser');
	const thumbs = view === 'thumbs';
	if (root) {
		root.classList.toggle('is-thumbs', thumbs);
		root.classList.toggle('is-list', !thumbs);
	}
	return view;
}
"""


def browse_boot_script() -> str:
	return """
() => {
	let lastStep = 0;
	const step = (delta) => {
		const now = Date.now();
		if (now - lastStep < 140) return;
		lastStep = now;
		const button = document.getElementById(delta < 0 ? 'ff-target-prev' : 'ff-target-next');
		if (button) button.click();
	};
	const inBrowser = (node) => {
		const root = document.getElementById('ff-target-browser');
		return Boolean(root && node && root.contains(node));
	};
	document.addEventListener('wheel', (event) => {
		const root = document.getElementById('ff-target-browser');
		if (!root || !root.classList.contains('is-list')) return;
		if (!event.target.closest('#ff-target-preview')) return;
		event.preventDefault();
		if (Math.abs(event.deltaY) < 2) return;
		step(event.deltaY > 0 ? 1 : -1);
	}, { passive: false, capture: true });
	document.addEventListener('keydown', (event) => {
		if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown' && event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
		if (!inBrowser(event.target) && !inBrowser(document.activeElement)) return;
		const tag = (event.target && event.target.tagName || '').toLowerCase();
		if (tag === 'textarea') return;
		event.preventDefault();
		const back = event.key === 'ArrowUp' || event.key === 'ArrowLeft';
		step(back ? -1 : 1);
	}, true);

	const selectedThumbs = new Set();
	let thumbAnchor = -1;
	let listAnchor = -1;

	const thumbItems = () => Array.from(document.querySelectorAll('.ff-target-gallery .thumbnail-item, .ff-target-gallery .thumbnail-lg'));
	const listInputs = () => Array.from(document.querySelectorAll('#ff-target-list input[type="checkbox"]'));

	const writeSelectedIndices = () => {
		const root = document.getElementById('ff-target-selected-indices');
		const field = root ? root.querySelector('textarea, input') : null;
		const sorted = Array.from(selectedThumbs).sort((a, b) => a - b);
		const value = sorted.join(',');
		if (field && field.value !== value) {
			const proto = field.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
			const setter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
			if (setter) setter.call(field, value);
			else field.value = value;
			field.dispatchEvent(new Event('input', { bubbles: true }));
		}
		const items = thumbItems();
		items.forEach((item, idx) => {
			item.classList.toggle('is-multi-selected', selectedThumbs.has(idx));
		});
		const browser = document.getElementById('ff-target-browser');
		const isThumbs = !!(browser && browser.classList.contains('is-thumbs'));
		const listCount = listInputs().filter((el) => el.checked).length;
		const count = isThumbs ? selectedThumbs.size : listCount;
		const delBtn = document.getElementById('ff-target-bulk-delete');
		if (delBtn) {
			if (!delBtn.dataset.baseLabel) delBtn.dataset.baseLabel = (delBtn.textContent || '').replace(/\\s*\\(\\d+\\)$/, '').trim();
			const base = delBtn.dataset.baseLabel;
			const nextText = count > 0 ? base + ' (' + count + ')' : base;
			if (delBtn.textContent !== nextText) delBtn.textContent = nextText;
		}
	};

	document.addEventListener('click', (event) => {
		const target = event.target;
		if (!target || !target.closest) return;

		if (target.closest('#ff-target-select-all')) {
			event.preventDefault();
			const browser = document.getElementById('ff-target-browser');
			if (browser && browser.classList.contains('is-thumbs')) {
				const items = thumbItems();
				selectedThumbs.clear();
				items.forEach((_, idx) => selectedThumbs.add(idx));
				if (items.length) thumbAnchor = items.length - 1;
			} else {
				listInputs().forEach((input) => {
					if (!input.checked) input.click();
				});
			}
			writeSelectedIndices();
			return;
		}

		if (target.closest('#ff-target-select-clear')) {
			event.preventDefault();
			selectedThumbs.clear();
			thumbAnchor = -1;
			listAnchor = -1;
			listInputs().forEach((input) => {
				if (input.checked) input.click();
			});
			writeSelectedIndices();
			return;
		}

		if (target.closest('#ff-target-bulk-delete')) {
			setTimeout(() => {
				selectedThumbs.clear();
				thumbAnchor = -1;
				listAnchor = -1;
				writeSelectedIndices();
			}, 120);
			return;
		}

		const thumb = target.closest('.ff-target-gallery .thumbnail-item, .ff-target-gallery .thumbnail-lg');
		if (thumb) {
			const items = thumbItems();
			const idx = items.indexOf(thumb);
			if (idx < 0) return;
			if (event.shiftKey) {
				event.preventDefault();
				event.stopPropagation();
				const start = thumbAnchor >= 0 ? thumbAnchor : idx;
				const low = Math.min(start, idx);
				const high = Math.max(start, idx);
				for (let i = low; i <= high; i++) selectedThumbs.add(i);
				thumbAnchor = idx;
				writeSelectedIndices();
				return;
			}
			if (event.ctrlKey || event.metaKey) {
				event.preventDefault();
				event.stopPropagation();
				if (selectedThumbs.has(idx)) selectedThumbs.delete(idx);
				else selectedThumbs.add(idx);
				thumbAnchor = idx;
				writeSelectedIndices();
				return;
			}
			selectedThumbs.clear();
			thumbAnchor = idx;
			writeSelectedIndices();
			return;
		}

		const listLabel = target.closest('#ff-target-list label');
		if (listLabel) {
			const inputs = listInputs();
			const input = listLabel.querySelector('input[type="checkbox"]');
			const idx = inputs.indexOf(input);
			if (idx < 0) return;
			if (event.shiftKey && listAnchor >= 0 && listAnchor !== idx) {
				event.preventDefault();
				event.stopPropagation();
				const wantChecked = !input.checked;
				const low = Math.min(listAnchor, idx);
				const high = Math.max(listAnchor, idx);
				for (let i = low; i <= high; i++) {
					if (inputs[i] && inputs[i].checked !== wantChecked) inputs[i].click();
				}
				listAnchor = idx;
				setTimeout(writeSelectedIndices, 30);
				return;
			}
			listAnchor = idx;
			setTimeout(writeSelectedIndices, 30);
		}
	}, true);

	document.addEventListener('change', (event) => {
		if (event.target && event.target.closest && (event.target.closest('#ff-target-list') || event.target.closest('#ff-target-view'))) {
			setTimeout(writeSelectedIndices, 30);
		}
	}, true);
}
"""
