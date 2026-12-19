import numpy

from facefusion import state_manager
from facefusion.uis import choices as uis_choices
from facefusion.uis.components import preview
from facefusion.uis.ui_helper import labeled_choices
from facefusion import translator


def _frame(color : tuple, size : int = 32) -> numpy.ndarray:
	frame = numpy.zeros((size, size, 3), dtype = numpy.uint8)
	frame[:] = color
	return frame


def test_preview_modes_cover_original_and_compare() -> None:
	assert uis_choices.preview_modes == [ 'default', 'original', 'frame-by-frame', 'face-by-face' ]
	translator.set_language('zh')
	labels = [ label for label, _value in labeled_choices(uis_choices.preview_modes, 'uis.preview_mode_labels') ]
	assert labels == [ '处理结果', '原图', '原图与结果并列', '脸部对照' ]
	translator.set_language('en')


def test_original_and_side_by_side_preview(monkeypatch) -> None:
	state_manager.init_item('processors', [])
	state_manager.init_item('background_remover_fill_color', [ 0, 0, 0, 0 ])
	monkeypatch.setattr(preview, 'analyse_frame', lambda frame : False)
	monkeypatch.setattr(preview, 'get_processors_modules', lambda processors : [])

	target = _frame((10, 20, 30))
	original = preview.process_preview_frame(target, [], None, None, [ target ], 'original', '512x512')
	side = preview.process_preview_frame(target, [], None, None, [ target ], 'frame-by-frame', '512x512')
	result = preview.process_preview_frame(target, [], None, None, [ target ], 'default', '512x512')

	assert original.shape[1] == result.shape[1]
	assert side.shape[1] == result.shape[1] * 2
	assert original.shape[0] == result.shape[0]


def test_face_by_face_and_obscured_channels(monkeypatch) -> None:
	from types import SimpleNamespace

	state_manager.init_item('processors', [])
	state_manager.init_item('background_remover_fill_color', [ 0, 0, 0, 0 ])
	monkeypatch.setattr(preview, 'analyse_frame', lambda frame : False)
	monkeypatch.setattr(preview, 'get_processors_modules', lambda processors : [])

	target = _frame((20, 40, 80), size = 128)
	# With a matched face, face-by-face crops and places target/output side by side
	fake_face = SimpleNamespace(bounding_box = numpy.array([ 24, 24, 104, 104 ]))
	monkeypatch.setattr(preview, 'select_faces', lambda *args : [ fake_face ])
	face_compare = preview.process_preview_frame(target, [], None, None, [ target ], 'face-by-face', '512x512')
	assert face_compare.shape[1] == face_compare.shape[0] * 2
	assert preview.to_display_frame(face_compare).shape == face_compare.shape

	# With no face found, fallback frame is visible (alpha=255) instead of invisible alpha=0
	monkeypatch.setattr(preview, 'select_faces', lambda *args : [])
	empty_compare = preview.process_preview_frame(target, [], None, None, [ target ], 'face-by-face', '512x512')
	assert empty_compare.shape == (512, 1024, 4)
	assert int(empty_compare[:, :, 3].min()) == 255

	# Obscured 3-channel frame-by-frame converts cleanly without cv2 channel error
	monkeypatch.setattr(preview, 'analyse_frame', lambda frame : True)
	obscured = preview.process_preview_frame(target, [], None, None, [ target ], 'frame-by-frame', '512x512')
	display = preview.to_display_frame(obscured)
	assert display.shape == obscured.shape


def test_preview_frame_slider_clamps_and_resets(monkeypatch) -> None:
	from facefusion.uis.components import preview_options

	state_manager.init_item('target_path', 'clip.mp4')
	monkeypatch.setattr(preview_options, 'is_video', lambda path : True)
	monkeypatch.setattr(preview_options, 'count_video_frame_total', lambda path : 1)
	slider = preview_options.update_preview_frame_slider()
	assert slider.visible is False
	assert slider.value == 0
	assert slider.maximum == 1

	monkeypatch.setattr(preview_options, 'count_video_frame_total', lambda path : 25)
	multi = preview_options.update_preview_frame_slider()
	assert multi.visible is True
	assert multi.value == 0
	assert multi.maximum == 24
