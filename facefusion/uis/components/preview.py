from time import sleep
import json
import threading
from typing import Any, List, Optional, Tuple

import cv2
import gradio
import numpy

from facefusion import logger, process_manager, state_manager, translator
from facefusion.audio import create_empty_audio_frame, get_voice_frame
from facefusion.common_helper import get_first, get_middle
from facefusion.content_analyser import analyse_frame
from facefusion.download import has_active_downloads
from facefusion.face_creator import get_one_face
from facefusion.face_selector import select_faces
from facefusion.face_store import clear_faces
from facefusion.filesystem import filter_audio_paths, is_image, is_video
from facefusion.model_availability import PROCESSOR_MODEL_KEYS, are_common_models_ready, get_registered_model_prepare_events, is_processor_ready
from facefusion.processors.core import get_processors_modules
from facefusion.types import AudioFrame, Face, Mask, VisionFrame
from facefusion.uis import choices as uis_choices
from facefusion.uis.core import get_ui_component, get_ui_components, register_ui_component
from facefusion.uis.types import ComponentOptions, PreviewMode
from facefusion.vision import detect_frame_orientation, extract_vision_mask, fit_cover_frame, is_vision_frame, merge_vision_mask, obscure_frame, read_static_image, read_static_images, read_video_frame, restrict_frame, select_video_frames, unpack_resolution

PREVIEW_IMAGE : Optional[gradio.Image] = None
_PREVIEW_GEN_LOCK = threading.Lock()
_PREVIEW_GENERATION = 0
_PREVIEW_INFERENCE_LOCK = threading.Lock()


def invalidate_preview() -> int:
	global _PREVIEW_GENERATION

	with _PREVIEW_GEN_LOCK:
		_PREVIEW_GENERATION += 1
		return _PREVIEW_GENERATION


def _current_preview_generation() -> int:
	with _PREVIEW_GEN_LOCK:
		return _PREVIEW_GENERATION


def render() -> None:
	global PREVIEW_IMAGE

	preview_image_options : ComponentOptions =\
	{
		'label': translator.get('uis.preview_image'),
		'show_label': False,
		'height': 440,
		'elem_classes': [ 'image-preview', 'ff-preview-stage' ]
	}

	source_vision_frames = read_static_images(state_manager.get_item('source_paths'))
	source_audio_path = get_first(filter_audio_paths(state_manager.get_item('source_paths')))
	source_audio_frame = create_empty_audio_frame()
	source_voice_frame = create_empty_audio_frame()

	if source_audio_path and state_manager.get_item('output_video_fps'):
		temp_voice_frame = get_voice_frame(source_audio_path, state_manager.get_item('output_video_fps'), state_manager.get_item('reference_frame_number'))
		if numpy.any(temp_voice_frame):
			source_voice_frame = temp_voice_frame

	if is_image(state_manager.get_item('target_path')):
		target_vision_frame = read_static_image(state_manager.get_item('target_path'))
		reference_vision_frame = read_static_image(state_manager.get_item('target_path'))
		if target_vision_frame is not None and reference_vision_frame is not None:
			preview_vision_frame = process_preview_frame(reference_vision_frame, source_vision_frames, source_audio_frame, source_voice_frame, [ target_vision_frame ], uis_choices.preview_modes[0], uis_choices.preview_resolutions[-1])
			preview_image_options['value'] = to_display_frame(preview_vision_frame)
			preview_image_options['elem_classes'] = [ 'image-preview', 'ff-preview-stage', 'is-' + detect_frame_orientation(preview_vision_frame) ]

	if is_video(state_manager.get_item('target_path')):
		reference_vision_frame = read_video_frame(state_manager.get_item('target_path'), state_manager.get_item('reference_frame_number'))
		target_vision_frames = select_video_frames(state_manager.get_item('target_path'), state_manager.get_item('reference_frame_number'), state_manager.get_item('target_frame_amount'))
		if reference_vision_frame is not None and target_vision_frames:
			preview_vision_frame = process_preview_frame(reference_vision_frame, source_vision_frames, source_audio_frame, source_voice_frame, target_vision_frames, uis_choices.preview_modes[0], uis_choices.preview_resolutions[-1])
			preview_image_options['value'] = to_display_frame(preview_vision_frame)
			preview_image_options['elem_classes'] = [ 'image-preview', 'ff-preview-stage', 'is-' + detect_frame_orientation(preview_vision_frame) ]
			preview_image_options['visible'] = True
	PREVIEW_IMAGE = gradio.Image(**preview_image_options)
	register_ui_component('preview_image', PREVIEW_IMAGE)


def listen() -> None:
	preview_frame_slider = get_ui_component('preview_frame_slider')
	preview_mode_dropdown = get_ui_component('preview_mode_dropdown')
	preview_resolution_dropdown = get_ui_component('preview_resolution_dropdown')

	if preview_mode_dropdown:
		preview_mode_dropdown.change(update_preview_image, inputs = [ preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, concurrency_limit = None)

	if preview_resolution_dropdown:
		preview_resolution_dropdown.change(update_preview_image, inputs = [ preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, concurrency_limit = None)

	if preview_frame_slider:
		preview_frame_slider.release(update_preview_image, inputs = [ preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, show_progress = 'hidden', concurrency_limit = None)
		preview_frame_slider.change(update_preview_image, inputs = [ preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, show_progress = 'hidden', trigger_mode = 'once', concurrency_limit = None)

		reference_face_position_gallery = get_ui_component('reference_face_position_gallery')
		if reference_face_position_gallery:
			reference_face_position_gallery.select(clear_and_update_preview_image, inputs = [ preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, concurrency_limit = None)

	for ui_component in get_ui_components(
	[
		'source_audio',
		'source_image',
		'target_image',
		'target_video'
	]):
		for method in [ 'change', 'clear' ]:
			getattr(ui_component, method)(update_preview_image, inputs = [ preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, concurrency_limit = None)

	for ui_component in get_ui_components(
	[
		'background_remover_fill_color_red_number',
		'background_remover_fill_color_green_number',
		'background_remover_fill_color_blue_number',
		'background_remover_fill_color_alpha_number',
		'background_remover_despill_color_red_number',
		'background_remover_despill_color_green_number',
		'background_remover_despill_color_blue_number',
		'background_remover_despill_color_alpha_number',
		'face_debugger_items_checkbox_group',
		'frame_colorizer_size_dropdown',
		'face_mask_types_checkbox_group',
		'face_mask_areas_checkbox_group',
		'face_mask_regions_checkbox_group',
		'expression_restorer_areas_checkbox_group'
	]):
		ui_component.change(update_preview_image, inputs = [ preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, concurrency_limit = None)

	for ui_component in get_ui_components(
	[
		'age_modifier_direction_slider',
		'deep_swapper_morph_slider',
		'expression_restorer_factor_slider',
		'face_editor_eyebrow_direction_slider',
		'face_editor_eye_gaze_horizontal_slider',
		'face_editor_eye_gaze_vertical_slider',
		'face_editor_eye_open_ratio_slider',
		'face_editor_lip_open_ratio_slider',
		'face_editor_mouth_grim_slider',
		'face_editor_mouth_pout_slider',
		'face_editor_mouth_purse_slider',
		'face_editor_mouth_smile_slider',
		'face_editor_mouth_position_horizontal_slider',
		'face_editor_mouth_position_vertical_slider',
		'face_editor_head_pitch_slider',
		'face_editor_head_yaw_slider',
		'face_editor_head_roll_slider',
		'face_enhancer_blend_slider',
		'face_enhancer_weight_slider',
		'face_swapper_weight_slider',
		'frame_colorizer_blend_slider',
		'frame_enhancer_blend_slider',
		'lip_syncer_weight_slider',
		'reference_face_distance_slider',
		'face_selector_age_range_slider',
		'face_tracker_score_slider',
		'face_mask_blur_slider',
		'face_mask_padding_top_slider',
		'face_mask_padding_bottom_slider',
		'face_mask_padding_left_slider',
		'face_mask_padding_right_slider',
		'output_video_fps_slider'
	]):
		ui_component.release(update_preview_image, inputs = [ preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, concurrency_limit = None)

	prepare_events = get_registered_model_prepare_events()
	model_dropdown_names =\
	[
		'age_modifier_model_dropdown',
		'background_remover_model_dropdown',
		'deep_swapper_model_dropdown',
		'expression_restorer_model_dropdown',
		'face_editor_model_dropdown',
		'face_enhancer_model_dropdown',
		'face_swapper_model_dropdown',
		'frame_colorizer_model_dropdown',
		'frame_enhancer_model_dropdown',
		'lip_syncer_model_dropdown',
		'face_detector_model_dropdown',
		'face_landmarker_model_dropdown',
		'face_occluder_model_dropdown',
		'face_parser_model_dropdown',
		'voice_extractor_model_dropdown'
	]

	for component_name in model_dropdown_names:
		if component_name in prepare_events:
			prepare_event, ready_state = prepare_events[component_name]
			prepare_event.then(update_preview_after_model, inputs = [ ready_state, preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, concurrency_limit = None)
		else:
			ui_component = get_ui_component(component_name)
			if ui_component:
				ui_component.change(clear_and_update_preview_image, inputs = [ preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, concurrency_limit = None)

	for ui_component in get_ui_components(
	[
		'processors_checkbox_group',
		'face_swapper_pixel_boost_dropdown',
		'face_selector_mode_dropdown',
		'face_selector_order_dropdown',
		'face_selector_gender_dropdown',
		'face_selector_race_dropdown',
		'face_detector_size_dropdown',
		'face_detector_angles_checkbox_group'
	]):
		ui_component.change(clear_and_update_preview_image, inputs = [ preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, concurrency_limit = None)

	for ui_component in get_ui_components(
	[
		'face_detector_margin_slider',
		'face_detector_score_slider',
		'face_landmarker_score_slider'
	]):
		ui_component.release(clear_and_update_preview_image, inputs = [ preview_mode_dropdown, preview_resolution_dropdown, preview_frame_slider ], outputs = PREVIEW_IMAGE, concurrency_limit = None)


def to_display_frame(vision_frame : VisionFrame) -> VisionFrame:
	if vision_frame.ndim == 3 and vision_frame.shape[2] == 4:
		return cv2.cvtColor(vision_frame, cv2.COLOR_BGRA2RGBA)
	if vision_frame.ndim == 3 and vision_frame.shape[2] == 3:
		return cv2.cvtColor(vision_frame, cv2.COLOR_BGR2RGB)
	return vision_frame


def update_preview_image(preview_mode : PreviewMode, preview_resolution : str, frame_number : int = 0) -> Any:
	my_gen = invalidate_preview()

	while process_manager.is_checking() or has_active_downloads():
		if my_gen != _current_preview_generation():
			return gradio.skip()
		sleep(0.15)

	if my_gen != _current_preview_generation():
		return gradio.skip()

	preview_mode = preview_mode if preview_mode in uis_choices.preview_modes else uis_choices.preview_modes[0]
	preview_resolution = preview_resolution if preview_resolution in uis_choices.preview_resolutions else uis_choices.preview_resolutions[-1]
	frame_number = int(frame_number or 0)

	with _PREVIEW_INFERENCE_LOCK:
		if my_gen != _current_preview_generation():
			return gradio.skip()

		source_vision_frames = read_static_images(state_manager.get_item('source_paths'))
		source_audio_path = get_first(filter_audio_paths(state_manager.get_item('source_paths')))
		source_audio_frame = create_empty_audio_frame()
		source_voice_frame = create_empty_audio_frame()

		if source_audio_path and state_manager.get_item('output_video_fps'):
			audio_frame_number = frame_number
			if state_manager.get_item('trim_frame_start'):
				audio_frame_number -= state_manager.get_item('trim_frame_start')
			temp_voice_frame = get_voice_frame(source_audio_path, state_manager.get_item('output_video_fps'), audio_frame_number)
			if numpy.any(temp_voice_frame):
				source_voice_frame = temp_voice_frame

		if is_image(state_manager.get_item('target_path')):
			reference_vision_frame = read_static_image(state_manager.get_item('target_path'))
			target_vision_frame = read_static_image(state_manager.get_item('target_path'), 'rgba')
			if reference_vision_frame is not None and target_vision_frame is not None:
				preview_vision_frame = process_preview_frame(reference_vision_frame, source_vision_frames, source_audio_frame, source_voice_frame, [ target_vision_frame ], preview_mode, preview_resolution)
				if my_gen != _current_preview_generation():
					return gradio.skip()
				preview_vision_frame = to_display_frame(preview_vision_frame)
				return gradio.Image(value = preview_vision_frame, show_label = False, height = 440, elem_classes = [ 'image-preview', 'ff-preview-stage', 'is-' + detect_frame_orientation(preview_vision_frame) ])

		if is_video(state_manager.get_item('target_path')):
			reference_vision_frame = read_video_frame(state_manager.get_item('target_path'), state_manager.get_item('reference_frame_number'))
			target_vision_frames = select_video_frames(state_manager.get_item('target_path'), frame_number, state_manager.get_item('target_frame_amount'))
			if reference_vision_frame is not None and target_vision_frames:
				preview_vision_frame = process_preview_frame(reference_vision_frame, source_vision_frames, source_audio_frame, source_voice_frame, target_vision_frames, preview_mode, preview_resolution)
				if my_gen != _current_preview_generation():
					return gradio.skip()
				preview_vision_frame = to_display_frame(preview_vision_frame)
				return gradio.Image(value = preview_vision_frame, show_label = False, height = 440, elem_classes = [ 'image-preview', 'ff-preview-stage', 'is-' + detect_frame_orientation(preview_vision_frame) ])

	return gradio.Image(value = None, show_label = False, height = 440, elem_classes = [ 'image-preview', 'ff-preview-stage' ])


def clear_and_update_preview_image(preview_mode : PreviewMode, preview_resolution : str, frame_number : int = 0) -> Any:
	clear_faces()
	return update_preview_image(preview_mode, preview_resolution, frame_number)


def update_preview_after_model(ready : bool, preview_mode : PreviewMode, preview_resolution : str, frame_number : int = 0) -> Any:
	if not ready:
		return gradio.skip()
	return clear_and_update_preview_image(preview_mode, preview_resolution, frame_number)


def process_preview_frame(reference_vision_frame : VisionFrame, source_vision_frames : List[VisionFrame], source_audio_frame : AudioFrame, source_voice_frame : AudioFrame, target_vision_frames : List[VisionFrame], preview_mode : PreviewMode, preview_resolution : str) -> VisionFrame:
	target_vision_frame = get_middle(target_vision_frames)
	target_vision_frame = restrict_frame(target_vision_frame, unpack_resolution(preview_resolution))
	temp_vision_mask = extract_vision_mask(target_vision_frame)
	target_vision_frame = merge_vision_mask(target_vision_frame, temp_vision_mask)
	target_vision_frames = [ restrict_frame(vision_frame, unpack_resolution(preview_resolution))[:, :, :3] for vision_frame in target_vision_frames ]
	temp_vision_frame = target_vision_frame.copy()

	if analyse_frame(target_vision_frame[:, :, :3]):
		if preview_mode == 'original':
			return obscure_frame(temp_vision_frame)

		if preview_mode == 'frame-by-frame':
			temp_vision_frame = obscure_frame(temp_vision_frame[:, :, :3])
			return numpy.hstack((temp_vision_frame, temp_vision_frame))

		if preview_mode == 'face-by-face':
			target_crop_vision_frame, output_crop_vision_frame = create_face_by_face(reference_vision_frame, source_vision_frames, target_vision_frame[:, :, :3], temp_vision_frame[:, :, :3])
			target_crop_vision_frame = obscure_frame(target_crop_vision_frame)
			output_crop_vision_frame = obscure_frame(output_crop_vision_frame)
			return numpy.hstack((target_crop_vision_frame, output_crop_vision_frame))

		temp_vision_frame = obscure_frame(temp_vision_frame)
		return temp_vision_frame

	if preview_mode == 'original':
		return target_vision_frame

	if are_common_models_ready():
		for processor_module in get_processors_modules(state_manager.get_item('processors')):
			module_parts = getattr(processor_module, '__name__', '').split('.')
			processor_id = module_parts[-2] if len(module_parts) >= 2 else ''
			if processor_id in PROCESSOR_MODEL_KEYS and not is_processor_ready(processor_id):
				continue

			logger.disable()
			if processor_module.pre_process('preview'):
				logger.enable()
				temp_vision_frame, temp_vision_mask = processor_module.process_frame(
				{
					'reference_vision_frame': reference_vision_frame,
					'source_audio_frame': source_audio_frame,
					'source_voice_frame': source_voice_frame,
					'source_vision_frames': source_vision_frames,
					'target_vision_frames': target_vision_frames,
					'temp_vision_frame': temp_vision_frame[:, :, :3],
					'temp_vision_mask': temp_vision_mask
				})
			logger.enable()

	temp_vision_frame = prepare_output_frame(target_vision_frame, temp_vision_frame, temp_vision_mask)

	if preview_mode == 'frame-by-frame':
		return numpy.hstack((target_vision_frame, temp_vision_frame))

	if preview_mode == 'face-by-face':
		target_crop_vision_frame, output_crop_vision_frame = create_face_by_face(reference_vision_frame, source_vision_frames, target_vision_frame, temp_vision_frame)
		return numpy.hstack((target_crop_vision_frame, output_crop_vision_frame))

	return temp_vision_frame


def create_face_by_face(reference_vision_frame : VisionFrame, source_vision_frames : List[VisionFrame], target_vision_frame : VisionFrame, temp_vision_frame : VisionFrame) -> Tuple[VisionFrame, VisionFrame]:
	target_faces = select_faces(reference_vision_frame[:, :, :3], source_vision_frames, [ target_vision_frame[:, :, :3] ])
	target_face = get_one_face(target_faces)

	if target_face:
		target_crop_vision_frame = extract_crop_frame(target_vision_frame, target_face)
		output_crop_vision_frame = extract_crop_frame(temp_vision_frame, target_face)

		if is_vision_frame(target_crop_vision_frame) and is_vision_frame(output_crop_vision_frame):
			target_crop_dimension = min(target_crop_vision_frame.shape[:2])
			target_crop_vision_frame = fit_cover_frame(target_crop_vision_frame, (target_crop_dimension, target_crop_dimension))
			output_crop_vision_frame = fit_cover_frame(output_crop_vision_frame, (target_crop_dimension, target_crop_dimension))
			return target_crop_vision_frame, output_crop_vision_frame

	channels = target_vision_frame.shape[2] if target_vision_frame.ndim == 3 else 4
	empty_vision_frame = numpy.zeros((512, 512, channels), dtype = numpy.uint8)
	empty_vision_frame[:, :, :3] = (30, 24, 20)
	if channels == 4:
		empty_vision_frame[:, :, 3] = 255
	return empty_vision_frame, empty_vision_frame


def extract_crop_frame(vision_frame : VisionFrame, face : Face) -> Optional[VisionFrame]:
	start_x, start_y, end_x, end_y = map(int, face.bounding_box)
	padding_x = int((end_x - start_x) * 0.25)
	padding_y = int((end_y - start_y) * 0.25)
	start_x = max(0, start_x - padding_x)
	start_y = max(0, start_y - padding_y)
	end_x = max(0, end_x + padding_x)
	end_y = max(0, end_y + padding_y)
	crop_vision_frame = vision_frame[start_y:end_y, start_x:end_x]
	return crop_vision_frame


def prepare_output_frame(target_vision_frame : VisionFrame, temp_vision_frame : VisionFrame, temp_vision_mask : Mask) -> VisionFrame:
	temp_vision_mask = temp_vision_mask.clip(state_manager.get_item('background_remover_fill_color')[-1], 255)
	temp_vision_frame = merge_vision_mask(temp_vision_frame, temp_vision_mask)
	temp_vision_frame = cv2.resize(temp_vision_frame, target_vision_frame.shape[1::-1])
	return temp_vision_frame


def preview_boot_script() -> str:
	fit_label = json.dumps(translator.get('uis.preview_zoom_fit') or 'Fit', ensure_ascii = False)
	hint = json.dumps(translator.get('uis.preview_zoom_hint') or '', ensure_ascii = False)
	return """
() => {
	const MIN_ZOOM = 0.25;
	const MAX_ZOOM = 5;
	const FIT_LABEL = """ + fit_label + """;
	const HINT = """ + hint + """;
	const state = { scale: 1, x: 0, y: 0, dragging: false, lastX: 0, lastY: 0, src: '', pointerId: null };

	const stage = () => document.querySelector('.ff-preview-stage');
	const frameOf = (root) => root ? (root.querySelector('.image-frame') || root.querySelector('.image-container') || root) : null;
	const imageOf = (root) => root ? root.querySelector('img') : null;
	const isFullscreen = (root) => !!(root && (root.classList.contains('fullscreen') || root.closest('.fullscreen')));
	const overPreviewImage = (target) => {
		if (!target || !target.closest) return false;
		if (target.closest('.ff-preview-zoom, .icon-buttons, .icon-button')) return false;
		const root = target.closest('.ff-preview-stage');
		if (!root || isFullscreen(root)) return false;
		return !!(target.closest('img, .image-frame, .image-container') || target === root);
	};

	const clamp = (value, low, high) => Math.min(high, Math.max(low, value));

	const clampPan = (root) => {
		const frame = frameOf(root);
		if (!frame) return;
		if (state.scale === 1) {
			state.x = 0;
			state.y = 0;
			return;
		}
		const width = frame.clientWidth;
		const height = frame.clientHeight;
		const visible = 48;
		state.x = clamp(state.x, visible - width * state.scale, width - visible);
		state.y = clamp(state.y, visible - height * state.scale, height - visible);
	};

	const apply = () => {
		const root = stage();
		if (!root) return;
		const image = imageOf(root);
		const hud = root.querySelector('.ff-preview-zoom');
		if (!image) {
			root.classList.remove('is-zoomed', 'is-panning');
			if (hud && !hud.hidden) hud.hidden = true;
			return;
		}
		if (isFullscreen(root) || (state.scale === 1 && state.x === 0 && state.y === 0)) {
			if (image.style.transform) image.style.transform = '';
			if (image.style.transformOrigin) image.style.transformOrigin = '';
			root.classList.remove('is-zoomed', 'is-panning');
		} else {
			if (image.style.transformOrigin !== '0 0') image.style.transformOrigin = '0 0';
			const transform = 'translate(' + state.x + 'px, ' + state.y + 'px) scale(' + state.scale + ')';
			if (image.style.transform !== transform) image.style.transform = transform;
			root.classList.toggle('is-zoomed', state.scale !== 1);
			root.classList.toggle('is-panning', state.dragging);
		}
		if (hud) {
			const level = hud.querySelector('.ff-preview-zoom-level');
			const pct = Math.round(state.scale * 100) + '%';
			if (level && level.textContent !== pct) level.textContent = pct;
			const shouldHide = !image.getAttribute('src') || isFullscreen(root);
			if (hud.hidden !== shouldHide) hud.hidden = shouldHide;
		}
	};

	const reset = () => {
		state.scale = 1;
		state.x = 0;
		state.y = 0;
		state.dragging = false;
		state.pointerId = null;
		apply();
	};

	const zoomAt = (clientX, clientY, nextScale) => {
		const root = stage();
		const frame = frameOf(root);
		if (!frame) return;
		const rect = frame.getBoundingClientRect();
		const mx = clientX - rect.left;
		const my = clientY - rect.top;
		const scale = state.scale || 1;
		let zoom = clamp(nextScale, MIN_ZOOM, MAX_ZOOM);
		if (Math.abs(zoom - 1) < 0.03) zoom = 1;
		state.x = mx - (mx - state.x) * (zoom / scale);
		state.y = my - (my - state.y) * (zoom / scale);
		state.scale = zoom;
		clampPan(root);
		apply();
	};

	const ensureHud = () => {
		const root = stage();
		if (!root) return;
		let hud = root.querySelector('.ff-preview-zoom');
		if (!hud) {
			hud = document.createElement('div');
			hud.className = 'ff-preview-zoom';
			hud.innerHTML = '<span class="ff-preview-zoom-level">100%</span><button type="button" class="ff-preview-zoom-fit"></button>';
			root.appendChild(hud);
			hud.querySelector('.ff-preview-zoom-fit').addEventListener('click', (event) => {
				event.preventDefault();
				event.stopPropagation();
				reset();
			});
		}
		const fit = hud.querySelector('.ff-preview-zoom-fit');
		if (fit) {
			if (fit.textContent !== FIT_LABEL) fit.textContent = FIT_LABEL;
			if (fit.title !== HINT) fit.title = HINT;
		}
		if (hud.title !== HINT) hud.title = HINT;
		apply();
	};

	const syncImage = () => {
		const root = stage();
		const image = imageOf(root);
		const src = image ? (image.currentSrc || image.getAttribute('src') || '') : '';
		if (src !== state.src) {
			state.src = src;
			reset();
		}
		if (isFullscreen(root)) reset();
		ensureHud();
	};

	document.addEventListener('wheel', (event) => {
		if (event.ctrlKey || !overPreviewImage(event.target)) return;
		event.preventDefault();
		const factor = Math.exp(-event.deltaY * 0.0018);
		zoomAt(event.clientX, event.clientY, state.scale * factor);
	}, { passive: false, capture: true });

	document.addEventListener('dblclick', (event) => {
		if (!overPreviewImage(event.target)) return;
		event.preventDefault();
		reset();
	}, true);

	document.addEventListener('pointerdown', (event) => {
		if (event.button !== 0 || !overPreviewImage(event.target) || state.scale === 1) return;
		const root = stage();
		state.dragging = true;
		state.pointerId = event.pointerId;
		state.lastX = event.clientX;
		state.lastY = event.clientY;
		if (root) root.classList.add('is-panning');
		event.preventDefault();
	}, true);

	document.addEventListener('pointermove', (event) => {
		if (!state.dragging || (state.pointerId !== null && event.pointerId !== state.pointerId)) return;
		state.x += event.clientX - state.lastX;
		state.y += event.clientY - state.lastY;
		state.lastX = event.clientX;
		state.lastY = event.clientY;
		clampPan(stage());
		apply();
	}, true);

	const endPan = (event) => {
		if (!state.dragging) return;
		if (event && state.pointerId !== null && event.pointerId !== state.pointerId) return;
		state.dragging = false;
		state.pointerId = null;
		apply();
	};
	document.addEventListener('pointerup', endPan, true);
	document.addEventListener('pointercancel', endPan, true);

	let syncing = false;
	const observer = new MutationObserver(() => {
		if (syncing) return;
		syncing = true;
		try {
			syncImage();
		} finally {
			observer.takeRecords();
			syncing = false;
		}
	});
	if (document.body) {
		observer.observe(document.body, { childList: true, subtree: true, attributes: true, attributeFilter: [ 'src', 'class' ] });
	}
	window.addEventListener('resize', () => {
		clampPan(stage());
		apply();
	});
	syncImage();
	setTimeout(syncImage, 80);
	setTimeout(syncImage, 400);
}
"""

