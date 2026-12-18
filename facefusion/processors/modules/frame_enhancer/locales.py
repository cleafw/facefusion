from facefusion.types import Locales

LOCALES : Locales =\
{
	'en':
	{
		'help':
		{
			'model': 'choose the model responsible for enhancing the frame',
			'blend': 'blend the enhanced into the previous frame'
		},
		'uis':
		{
			'blend_slider': 'FRAME ENHANCER BLEND',
			'blend_slider_info': 'Higher means a stronger enhancement.',
			'model_dropdown': 'FRAME ENHANCER MODEL',
			'model_dropdown_info': 'Sharpens the whole frame, not only the face. Slower and heavier on VRAM.'
		}
	},
	'zh':
	{
		'help':
		{
			'model': '选择用于画面增强的模型',
			'blend': '将增强结果与原帧混合'
		},
		'uis':
		{
			'blend_slider': '画面增强混合',
			'blend_slider_info': '越高，增强越明显。',
			'model_dropdown': '画面增强模型',
			'model_dropdown_info': '提高整张画面的清晰度，不只是脸。更慢，也更占显存。'
		}
	}
}
