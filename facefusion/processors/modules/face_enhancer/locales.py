from facefusion.types import Locales

LOCALES : Locales =\
{
	'en':
	{
		'help':
		{
			'model': 'choose the model responsible for enhancing the face',
			'blend': 'blend the enhanced into the previous face',
			'weight': 'specify the degree of weight applied to the face'
		},
		'uis':
		{
			'blend_slider': 'FACE ENHANCER BLEND',
			'blend_slider_info': 'Higher means a stronger enhancement. The default is fine.',
			'model_dropdown': 'FACE ENHANCER MODEL',
			'model_dropdown_info': 'Sharpens the face after a swap. It adds time and VRAM.',
			'weight_slider': 'FACE ENHANCER WEIGHT',
			'weight_slider_info': 'Only some models use this. It adjusts enhancement strength. Leave the default if you are unsure.'
		}
	},
	'zh':
	{
		'help':
		{
			'model': '选择用于人脸增强的模型',
			'blend': '将增强结果与原人脸混合',
			'weight': '指定应用于人脸的权重'
		},
		'uis':
		{
			'blend_slider': '人脸增强混合',
			'blend_slider_info': '越高，增强越明显。默认即可。',
			'model_dropdown': '人脸增强模型',
			'model_dropdown_info': '让脸更清晰。换脸之后再开，会多花时间和显存。',
			'weight_slider': '人脸增强权重',
			'weight_slider_info': '只有部分模型会用到。用来调节增强强度，不确定就保持默认。'
		}
	}
}
