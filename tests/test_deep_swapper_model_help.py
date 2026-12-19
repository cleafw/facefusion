from facefusion import state_manager, translator
from facefusion.processors.modules.deep_swapper import choices as deep_swapper_choices
from facefusion.processors.modules.deep_swapper.locales import LOCALES
from facefusion.processors.modules.deep_swapper.model_help import catalog_models, dropdown_note, install_locale_entries, markdown_help, parse_model_id, sibling_models
from facefusion.uis.components import deep_swapper_options


DEEP_SWAPPER_MODULE = 'facefusion.processors.modules.deep_swapper'


def test_every_catalog_model_has_bilingual_help_and_notes() -> None:
	install_locale_entries()
	models = catalog_models()

	assert models == list(deep_swapper_choices.deep_swapper_models)
	assert len(models) >= 157

	for language in ( 'zh', 'en' ):
		identities = LOCALES[language]['help']['identities']
		for model_id in models:
			if model_id.startswith('custom/'):
				continue
			parsed = parse_model_id(model_id)
			assert parsed['pack']
			assert parsed['slug']
			assert parsed['resolution']
			assert parsed['slug'] in identities

			note = dropdown_note(model_id, language)
			help_text = markdown_help(model_id, language)
			assert note
			assert help_text
			assert model_id in help_text
			assert parsed['resolution'] in help_text
			assert parsed['pack'] in help_text
			if language == 'zh':
				assert '身份专用' in help_text
				assert '不是通用换脸模型' in help_text
				assert '换成' in note
			else:
				assert 'identity-specific' in help_text
				assert 'not a general face-swap model' in help_text
				assert 'toward ' in note


def test_help_explains_opaque_ids_without_inventing_biography() -> None:
	zh_help = markdown_help('iperov/nicolas_coppola_224', 'zh')
	en_help = markdown_help('druuzil/thomas_cruise_320', 'en')
	opaque_help = markdown_help('jen/angelica_trae_288', 'zh')
	alias_help = markdown_help('mats/claire_boucher_224', 'en')

	assert '尼古拉斯·科波拉' in zh_help
	assert '尼古拉斯·凯奇' in zh_help
	assert 'iperov/nicolas_coppola_224' in zh_help
	assert 'Thomas Cruise' in en_help
	assert 'Tom Cruise' in en_help
	assert 'Angelica Trae' in opaque_help
	assert 'jen/angelica_trae_288' in opaque_help
	assert 'Claire Boucher' in alias_help
	assert 'Grimes' in alias_help
	assert 'biography' not in en_help.lower()


def test_same_identity_lists_sibling_models() -> None:
	assert sibling_models('iperov/elon_musk_224') == [ 'druuzil/elon_musk_320' ]
	help_text = markdown_help('iperov/elon_musk_224', 'zh')
	assert 'druuzil/elon_musk_320' in help_text
	assert '埃隆·马斯克' in help_text


def test_translator_reads_slash_model_keys() -> None:
	install_locale_entries()
	translator.set_language('zh')
	note = translator.get('help.model_notes.iperov/elon_musk_224', DEEP_SWAPPER_MODULE)
	help_text = translator.get('help.models.druuzil/thomas_cruise_320', DEEP_SWAPPER_MODULE)

	assert note
	assert '马斯克' in note
	assert help_text
	assert '汤姆·克鲁斯' in help_text


def test_dropdown_labels_keep_badges_and_purpose_notes() -> None:
	translator.set_language('zh')
	state_manager.init_item('deep_swapper_model', 'iperov/elon_musk_224')
	choices = deep_swapper_options._choices()
	labels = [ label for label, _value in choices ]
	values = [ value for _label, value in choices ]

	assert values
	assert set(values) == set(deep_swapper_choices.deep_swapper_models)
	assert all(label.startswith('[已下载] ') or label.startswith('[需下载] ') for label in labels)
	assert any('iperov/elon_musk_224（换成埃隆·马斯克' in label for label in labels)
	assert any('druuzil/adrianne_palicki_384（换成阿德里安·帕里基' in label for label in labels)
	assert deep_swapper_options.resolve_deep_swapper_model('[需下载] druuzil/thomas_cruise_320（换成汤姆·克鲁斯 · 320 · druuzil 身份模型）') == 'druuzil/thomas_cruise_320'


def test_help_panel_updates_from_labeled_choice_without_download(monkeypatch) -> None:
	translator.set_language('zh')
	state_manager.init_item('deep_swapper_model', 'iperov/elon_musk_224')
	state_manager.init_item('processors', [ 'deep_swapper' ])

	def fake_switch(model_module, state_key, raw_value, valid_models, model_group = None) -> str:
		model_name = deep_swapper_options.resolve_deep_swapper_model(raw_value)
		state_manager.set_item(state_key, model_name)
		return model_name

	monkeypatch.setattr(deep_swapper_options, 'begin_model_switch', fake_switch)
	updated = deep_swapper_options.update_deep_swapper_model('[需下载] iperov/jackie_chan_224（换成成龙 · 224 · iperov 身份模型）')
	choices = [ choice[0] if isinstance(choice, tuple) else choice for choice in updated[0].choices ]

	current_model = (state_manager.STATE_SET.get('ui') or {}).get('deep_swapper_model') or state_manager.get_item('deep_swapper_model')
	assert current_model == 'iperov/jackie_chan_224'
	assert updated[0].value == 'iperov/jackie_chan_224'
	assert any('iperov/jackie_chan_224（换成成龙' in label and (label.startswith('[已下载] ') or label.startswith('[需下载] ')) for label in choices)
	assert '成龙' in updated[1].value
	assert '不是通用换脸模型' in updated[1].value
	assert 'iperov/jackie_chan_224' in updated[1].value


def test_custom_model_help_uses_file_name() -> None:
	help_text = markdown_help('custom/my_actor', 'en')
	note = dropdown_note('custom/my_actor', 'zh')

	assert 'custom/my_actor' in help_text
	assert 'my_actor' in help_text
	assert 'identity-specific' in help_text
	assert 'my_actor' in note
