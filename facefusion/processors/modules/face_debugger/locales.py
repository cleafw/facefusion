from facefusion.types import Locales

LOCALES : Locales =\
{
	'en':
	{
		'help':
		{
			'items': 'load a single or multiple processors (choices: {choices})'
		},
		'uis':
		{
			'items_checkbox_group': 'FACE DEBUGGER ITEMS',
			'items_checkbox_group_info': 'Draws detection boxes and landmarks so you can see why a face was missed.'
		}
	},
	'zh':
	{
		'help':
		{
			'items': '加载一个或多个调试项（可选：{choices}）'
		},
		'uis':
		{
			'items_checkbox_group': '人脸调试项',
			'items_checkbox_group_info': '在预览上画出检测框和关键点，用来排查没换到脸。'
		}
	}
}
