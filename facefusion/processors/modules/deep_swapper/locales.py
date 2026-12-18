from facefusion.types import Locales

LOCALES : Locales =\
{
	'en':
	{
		'help':
		{
			'model': 'choose the model responsible for swapping the face',
			'morph': 'morph between source face and target faces'
		},
		'uis':
		{
			'model_dropdown': 'DEEP SWAPPER MODEL',
			'model_dropdown_info': 'An alternate swap model. It is separate from the main Swap processor.',
			'morph_slider': 'DEEP SWAPPER MORPH',
			'morph_slider_info': 'Mixes the source face into the target. Leave the default if you are unsure.'
		}
	},
	'zh':
	{
		'help':
		{
			'model': '选择用于换脸的模型',
			'morph': '在源脸与目标脸之间变形混合'
		},
		'uis':
		{
			'model_dropdown': '深度换脸模型',
			'model_dropdown_info': '另一套换脸模型，和左侧「换脸」不是同一个。',
			'morph_slider': '深度换脸混合',
			'morph_slider_info': '在源脸和目标脸之间混合。不确定就保持默认。'
		}
	}
}
