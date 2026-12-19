from pathlib import Path

from facefusion import translator
from facefusion.uis.components import preview
from facefusion.uis.core import compose_boot_scripts


def test_preview_stage_grows_with_window() -> None:
	css = Path('facefusion/uis/assets/overrides.css').read_text(encoding = 'utf-8')

	assert 'max-height: 540px' not in css
	assert 'clamp(340px, 53vh, 540px)' not in css
	assert 'height: max(320px, calc(100vh - 19.5rem))' in css
	assert '.ff-preview-stage .fixed-height' in css
	assert '.ff-preview-stage .empty' in css
	assert 'max-width: 120em' not in css
	assert '.ff-preview-zoom' in css
	assert '.ff-preview-stage.fullscreen .image-frame > img' in css
	assert 'transform: none !important' in css


def test_preview_zoom_boot_script_is_view_only() -> None:
	translator.set_language('zh')
	boot = preview.preview_boot_script()

	assert 'MIN_ZOOM = 0.25' in boot
	assert 'MAX_ZOOM = 5' in boot
	assert "addEventListener('wheel'" in boot
	assert 'passive: false' in boot
	assert 'if (syncing) return;' in boot
	assert "addEventListener('dblclick'" in boot
	assert 'overPreviewImage' in boot
	assert 'preview_resolution' not in boot
	assert '适应' in boot
	assert 'ff-preview-zoom-fit' in boot
	assert '.ff-preview-stage' in boot

	translator.set_language('en')
	english = preview.preview_boot_script()
	assert 'Fit' in english
	assert translator.get('uis.preview_zoom_fit') == 'Fit'
	assert translator.get('uis.preview_zoom_hint')
	translator.set_language('zh')
	assert translator.get('uis.preview_zoom_fit') == '适应'
	assert translator.get('uis.preview_zoom_info')


def test_preview_boot_script_is_composed_into_ui() -> None:
	from facefusion.uis.components.theme import theme_boot_script

	translator.set_language('zh')
	composed = compose_boot_scripts(theme_boot_script(), preview.preview_boot_script())
	assert 'MIN_ZOOM = 0.25' in composed
	assert 'ff-preview-zoom-fit' in composed
	assert composed.count('(() => {') >= 2
	assert composed.count('const apply') >= 2
	core_source = Path('facefusion/uis/core.py').read_text(encoding = 'utf-8')
	assert 'preview_boot_script()' in core_source
