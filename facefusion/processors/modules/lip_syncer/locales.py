from facefusion.types import Locales

LOCALES : Locales =\
{
	'en':
	{
		'help':
		{
			'model': 'choose the model responsible for syncing the lips',
			'weight': 'specify the degree of weight applied to the lips'
		},
		'uis':
		{
			'model_dropdown': 'LIP SYNCER MODEL',
			'model_dropdown_info': 'Matches the mouth to the source audio. The target needs to be a video.',
			'weight_slider': 'LIP SYNCER WEIGHT',
			'weight_slider_info': 'How strongly the mouth follows the audio. Leave the default if you are unsure.'
		}
	},
	'zh':
	{
		'help':
		{
			'model': '选择用于唇形同步的模型',
			'weight': '指定应用于嘴唇的权重'
		},
		'uis':
		{
			'model_dropdown': '唇形同步模型',
			'model_dropdown_info': '让嘴型跟上源音频。目标需要是视频。',
			'weight_slider': '唇形同步权重',
			'weight_slider_info': '嘴型跟随音频的强度。不确定就保持默认。'
		}
	}
}
