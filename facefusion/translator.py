import importlib
from typing import Any, Optional

from facefusion.types import Language, LocalePoolSet, Locales

LOCALE_POOL_SET : LocalePoolSet = {}
CURRENT_LANGUAGE : Language = 'en'


def __autoload__(module_name : str) -> None:
	try:
		__locales__ = importlib.import_module(module_name + '.locales')
		load(__locales__.LOCALES, module_name)
	except ImportError:
		pass


def load(__locales__ : Locales, module_name : str) -> None:
	LOCALE_POOL_SET[module_name] = __locales__


def set_language(language : Language) -> None:
	global CURRENT_LANGUAGE

	CURRENT_LANGUAGE = language


def get_language() -> Language:
	return CURRENT_LANGUAGE


def get(notation : str, module_name : str = 'facefusion') -> Optional[str]:
	value = resolve(notation, CURRENT_LANGUAGE, module_name)

	if value is None and CURRENT_LANGUAGE != 'en':
		value = resolve(notation, 'en', module_name)

	return value


def resolve(notation : str, language : Language, module_name : str = 'facefusion') -> Optional[str]:
	if module_name not in LOCALE_POOL_SET:
		__autoload__(module_name)

	locales = LOCALE_POOL_SET.get(module_name)
	if not locales:
		return None

	current : Any = locales.get(language)
	if current is None:
		return None

	for fragment in notation.split('.'):
		if not isinstance(current, dict) or fragment not in current:
			return None
		current = current.get(fragment)
		if isinstance(current, str):
			return current

	return None
