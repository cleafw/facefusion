from facefusion.types import Locales

LOCALES : Locales =\
{
	'en':
	{
		'help':
		{
			'model': 'choose the model responsible for colorizing the frame',
			'size': 'specify the frame size provided to the frame colorizer',
			'blend': 'blend the colorized into the previous frame'
		},
		'uis':
		{
			'blend_slider': 'FRAME COLORIZER BLEND',
			'blend_slider_info': 'Higher means stronger color.',
			'model_dropdown': 'FRAME COLORIZER MODEL',
			'model_dropdown_info': 'Adds color to a black-and-white or faded frame.',
			'size_dropdown': 'FRAME COLORIZER SIZE',
			'size_dropdown_info': 'Frame size sent to the colorizer. Larger is slower.'
		}
	},
	'zh':
	{
		'help':
		{
			'model': '选择用于画面上色的模型',
			'size': '指定提供给上色器的帧尺寸',
			'blend': '将上色结果与原帧混合'
		},
		'uis':
		{
			'blend_slider': '画面上色混合',
			'blend_slider_info': '越高，上色越明显。',
			'model_dropdown': '画面上色模型',
			'model_dropdown_info': '给黑白或褪色画面上色。',
			'size_dropdown': '画面上色尺寸',
			'size_dropdown_info': '送给上色模型的尺寸。越大越慢。'
		}
	}
}
