from pathlib import Path

import gradio

from facefusion import state_manager, translator
from facefusion.processors.modules.face_swapper import choices as face_swapper_choices
from facefusion.uis.components import face_swapper_options, source, target
from facefusion.uis.ui_helper import noted_model_choices


def test_face_swapper_dropdown_shows_tradeoff_notes() -> None:
	translator.set_language('zh')
	choices = noted_model_choices(face_swapper_choices.face_swapper_models, face_swapper_options.FACE_SWAPPER_MODULE)
	labels = [ label for label, _value in choices ]
	values = [ value for _label, value in choices ]

	assert values == list(face_swapper_choices.face_swapper_models)
	assert any(label.startswith('hyperswap_1a_256（') and '默认推荐' in label for label in labels)
	assert all('（' in label and label.endswith('）') for label in labels)


def test_face_swapper_help_updates_before_download() -> None:
	translator.set_language('zh')
	state_manager.init_item('face_swapper_model', 'hyperswap_1a_256')
	state_manager.init_item('processors', [ 'face_swapper' ])
	state_manager.init_item('execution_device_ids', [ 0 ])
	state_manager.init_item('execution_providers', [ 'cpu' ])

	updated = face_swapper_options.update_face_swapper_model('inswapper_128（快且省显存，原生更糊）')
	choices = [ choice[0] if isinstance(choice, tuple) else choice for choice in updated[0].choices ]
	current_model = (state_manager.STATE_SET.get('ui') or {}).get('face_swapper_model') or state_manager.get_item('face_swapper_model')

	assert current_model == 'inswapper_128'
	assert updated[0].value == 'inswapper_128'
	assert any(('inswapper_128（' in label) and ('快且省显存' in label) and (label.startswith('[已下载] ') or label.startswith('[需下载] ')) for label in choices)
	assert '经典换脸模型' in updated[2].value
	assert face_swapper_options.resolve_face_swapper_model('inswapper_128_fp16（更快更省，画质可能略差）') == 'inswapper_128_fp16'
	assert face_swapper_options.resolve_face_swapper_model('[需下载] ghost_3_256（更像，更慢更占显存）') == 'ghost_3_256'


def test_source_clear_removes_uploaded_face(tmp_path : Path) -> None:
	translator.set_language('zh')
	source_path = tmp_path / 'face.png'
	source_path.write_bytes(b'png')
	state_manager.init_item('source_paths', [ str(source_path) ])

	class Upload:
		def __init__(self, name : str) -> None:
			self.name = name

	with gradio.Blocks():
		source.render()

	updated = source.update([ Upload(str(source_path)) ])
	assert updated[1].visible is True
	assert updated[2].visible is True
	assert updated[2].elem_classes == [ 'ff-media-remove' ]
	assert state_manager.get_item('source_paths') == [ str(source_path) ]

	cleared = source.clear_source()
	assert cleared[0].value is None
	assert cleared[2].visible is False
	assert cleared[3].visible is False
	assert not (state_manager.STATE_SET.get('ui') or {}).get('source_paths')


def test_target_remove_current_clears_preview(tmp_path : Path) -> None:
	translator.set_language('zh')
	first = tmp_path / 'one.jpg'
	second = tmp_path / 'two.jpg'
	first.write_bytes(b'jpg')
	second.write_bytes(b'jpg')
	state_manager.init_item('target_path', None)
	state_manager.init_item('target_paths', None)

	class Upload:
		def __init__(self, name : str) -> None:
			self.name = name

	with gradio.Blocks():
		target.render()

	added = target.add_files([ Upload(str(first)), Upload(str(second)) ])
	assert added[2].visible is True
	assert added[5].visible is True
	assert added[7].visible is True
	assert added[7].elem_classes == [ 'ff-media-remove' ]
	assert (state_manager.STATE_SET.get('ui') or {}).get('target_path')

	removed = target.remove_current()
	remaining = [ choice[1] if isinstance(choice, tuple) else choice for choice in removed[1].choices ]
	assert len(remaining) == 1
	assert removed[7].visible is True

	cleared = target.remove_current()
	assert cleared[5].visible is False
	assert cleared[7].visible is False
	assert not (state_manager.STATE_SET.get('ui') or {}).get('target_path')
	translator.set_language('en')
