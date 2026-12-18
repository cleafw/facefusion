from facefusion.types import Locales

LOCALES : Locales =\
{
	'en':
	{
		'help':
		{
			'model': 'choose the model responsible for restoring the expression',
			'factor': 'restore factor of expression from the target face',
			'areas': 'choose the items used for the expression areas (choices: {choices})'
		},
		'uis':
		{
			'model_dropdown': 'EXPRESSION RESTORER MODEL',
			'model_dropdown_info': 'Keeps more of the target expression on the swapped face.',
			'factor_slider': 'EXPRESSION RESTORER FACTOR',
			'factor_slider_info': 'Higher keeps more of the target expression.',
			'areas_checkbox_group': 'EXPRESSION RESTORER AREAS',
			'areas_checkbox_group_info': 'Which parts of the face keep the target expression.'
		}
	},
	'zh':
	{
		'help':
		{
			'model': '选择用于表情恢复的模型',
			'factor': '从目标脸恢复表情的强度',
			'areas': '选择表情区域项目（可选：{choices}）'
		},
		'uis':
		{
			'model_dropdown': '表情恢复模型',
			'model_dropdown_info': '尽量把目标原来的表情留在换过的脸上。',
			'factor_slider': '表情恢复强度',
			'factor_slider_info': '越大，越保留目标表情。',
			'areas_checkbox_group': '表情恢复区域',
			'areas_checkbox_group_info': '选择要恢复表情的部位。'
		}
	}
}
