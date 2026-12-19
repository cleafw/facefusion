from typing import Dict, List, Optional, Tuple

from facefusion import translator
from facefusion.processors.modules.deep_swapper import choices as deep_swapper_choices
from facefusion.processors.modules.deep_swapper.locales import LOCALES

DEEP_SWAPPER_MODULE = 'facefusion.processors.modules.deep_swapper'
KNOWN_PACKS = ( 'druuzil', 'edel', 'iperov', 'jen', 'mats', 'rumateus' )


def parse_model_id(model_id : Optional[str]) -> Dict[str, Optional[str]]:
	parsed =\
	{
		'model_id': model_id or '',
		'pack': None,
		'slug': None,
		'resolution': None,
		'custom_name': None
	}

	if not model_id or '/' not in model_id:
		parsed['custom_name'] = model_id
		return parsed

	pack, rest = model_id.split('/', 1)
	parsed['pack'] = pack

	if pack == 'custom':
		parsed['custom_name'] = rest
		return parsed

	if '_' in rest and rest.rsplit('_', 1)[1].isdigit():
		slug, resolution = rest.rsplit('_', 1)
		parsed['slug'] = slug
		parsed['resolution'] = resolution
	else:
		parsed['slug'] = rest

	return parsed


def catalog_models() -> List[str]:
	return list(deep_swapper_choices.deep_swapper_models)


def sibling_models(model_id : str) -> List[str]:
	parsed = parse_model_id(model_id)
	slug = parsed.get('slug')
	if not slug:
		return []

	siblings = []
	for other_id in catalog_models():
		if other_id == model_id:
			continue
		other = parse_model_id(other_id)
		if other.get('slug') == slug:
			siblings.append(other_id)
	return siblings


def _language_table(language : Optional[str] = None) -> dict:
	language = language or translator.get_language() or 'zh'
	if language not in LOCALES:
		language = 'en'
	return LOCALES[language]


def _identity_name(slug : Optional[str], language_table : dict) -> str:
	if not slug:
		return ''
	identities = language_table.get('help', {}).get('identities', {})
	if slug in identities:
		return identities[slug]
	return ' '.join(part.capitalize() for part in slug.split('_'))


def _alias_name(slug : Optional[str], language_table : dict) -> Optional[str]:
	if not slug:
		return None
	aliases = language_table.get('help', {}).get('identity_aliases', {})
	return aliases.get(slug)


def _short_identity(slug : Optional[str], language_table : dict) -> str:
	return _alias_name(slug, language_table) or _identity_name(slug, language_table)


def _format(template : str, **values : str) -> str:
	text = template
	for key, value in values.items():
		text = text.replace('{' + key + '}', value)
	return text


def dropdown_note(model_id : Optional[str], language : Optional[str] = None) -> str:
	if not model_id:
		return ''

	language_table = _language_table(language)
	help_table = language_table.get('help', {})
	parsed = parse_model_id(model_id)

	if parsed.get('pack') == 'custom' or not parsed.get('slug'):
		custom_name = parsed.get('custom_name') or model_id
		return _format(help_table.get('custom_note', '{custom_name}'), custom_name = custom_name)

	return _format(
		help_table.get('model_note', '{identity} · {resolution} · {pack}'),
		identity = _short_identity(parsed.get('slug'), language_table),
		resolution = parsed.get('resolution') or '?',
		pack = parsed.get('pack') or ''
	)


def markdown_help(model_id : Optional[str], language : Optional[str] = None) -> str:
	language_table = _language_table(language)
	help_table = language_table.get('help', {})

	if not model_id:
		return help_table.get('model') or ''

	parsed = parse_model_id(model_id)

	if parsed.get('pack') == 'custom' or not parsed.get('slug'):
		custom_name = parsed.get('custom_name') or model_id
		return _format(
			help_table.get('custom_model', ''),
			model_id = model_id,
			custom_name = custom_name
		).strip()

	slug = parsed.get('slug')
	identity = _identity_name(slug, language_table)
	alias = _alias_name(slug, language_table)
	alias_clause = ''
	if alias and alias != identity:
		alias_clause = _format(help_table.get('alias_clause', ' ({alias})'), alias = alias)

	pack = parsed.get('pack') or ''
	pack_help = help_table.get('packs', {}).get(pack) or _format(help_table.get('unknown_pack', ''), pack = pack)
	siblings = sibling_models(model_id)
	if siblings:
		others_clause = _format(help_table.get('others_clause', '{others}'), others = ', '.join(siblings))
	else:
		others_clause = help_table.get('no_others_clause', '')

	return _format(
		help_table.get('model_detail', ''),
		identity = identity,
		alias_clause = alias_clause,
		model_id = model_id,
		identity_from_id = ' '.join(part.capitalize() for part in (slug or '').split('_')),
		pack = pack,
		pack_help = pack_help,
		resolution = parsed.get('resolution') or '?',
		others_clause = others_clause
	).strip()


def install_locale_entries(locales : Optional[dict] = None) -> None:
	locales = locales or LOCALES

	for language, language_table in locales.items():
		help_table = language_table.setdefault('help', {})
		models_table = help_table.setdefault('models', {})
		notes_table = help_table.setdefault('model_notes', {})

		for model_id in catalog_models():
			models_table[model_id] = markdown_help(model_id, language)
			notes_table[model_id] = dropdown_note(model_id, language)


install_locale_entries()
