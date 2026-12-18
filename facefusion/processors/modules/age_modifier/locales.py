from facefusion.types import Locales

LOCALES : Locales =\
{
	'en':
	{
		'help':
		{
			'model': 'choose the model responsible for aging the face',
			'direction': 'specify the direction in which the age should be modified'
		},
		'uis':
		{
			'direction_slider': 'AGE MODIFIER DIRECTION',
			'direction_slider_info': 'Positive usually looks older, negative usually looks younger. Change it in small steps.',
			'model_dropdown': 'AGE MODIFIER MODEL',
			'model_dropdown_info': 'Changes the apparent age of the face.'
		}
	},
	'zh':
	{
		'help':
		{
			'model': '选择用于年龄变换的模型',
			'direction': '指定年龄修改方向'
		},
		'uis':
		{
			'direction_slider': '年龄修改方向',
			'direction_slider_info': '正数通常更老，负数通常更年轻。先小幅调整。',
			'model_dropdown': '年龄修改模型',
			'model_dropdown_info': '改变脸看起来的年龄。'
		}
	}
}
