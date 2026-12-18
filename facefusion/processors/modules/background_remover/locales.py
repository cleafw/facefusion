from facefusion.types import Locales

LOCALES : Locales =\
{
	'en':
	{
		'help':
		{
			'model': 'choose the model responsible for removing the background',
			'fill_color': 'apply red, green, blue and alpha values to the background',
			'despill_color': 'remove red, green, blue and alpha values from the foreground'
		},
		'uis':
		{
			'model_dropdown': 'BACKGROUND REMOVER MODEL',
			'model_dropdown_info': 'Removes the background. Set the fill color below.',
			'fill_color_red_number': 'FILL COLOR RED',
			'fill_color_green_number': 'FILL COLOR GREEN',
			'fill_color_blue_number': 'FILL COLOR BLUE',
			'fill_color_alpha_number': 'FILL COLOR ALPHA',
			'despill_color_red_number': 'DESPILL COLOR RED',
			'despill_color_green_number': 'DESPILL COLOR GREEN',
			'despill_color_blue_number': 'DESPILL COLOR BLUE',
			'despill_color_alpha_number': 'DESPILL COLOR ALPHA'
		}
	},
	'zh':
	{
		'help':
		{
			'model': '选择用于去除背景的模型',
			'fill_color': '为背景应用红、绿、蓝与透明度值',
			'despill_color': '从前景移除红、绿、蓝与透明度溢出'
		},
		'uis':
		{
			'model_dropdown': '背景去除模型',
			'model_dropdown_info': '去掉背景。填充色在下面设置。',
			'fill_color_red_number': '填充红色',
			'fill_color_green_number': '填充绿色',
			'fill_color_blue_number': '填充蓝色',
			'fill_color_alpha_number': '填充透明度',
			'despill_color_red_number': '去溢出红色',
			'despill_color_green_number': '去溢出绿色',
			'despill_color_blue_number': '去溢出蓝色',
			'despill_color_alpha_number': '去溢出透明度'
		}
	}
}
