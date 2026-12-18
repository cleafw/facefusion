from typing import Optional

METADATA =\
{
	'name': 'FaceFusion',
	'description': 'Local face swap workspace',
	'version': 'V1.0',
	'license': 'OpenRAIL-AS',
	'author': 'Henry Ruhs',
	'url': 'https://facefusion.io'
}


def get(key : str) -> Optional[str]:
	return METADATA.get(key)
