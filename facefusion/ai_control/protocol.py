import json
from typing import Any, Dict, List, Optional

from facefusion.ai_control.service import ControlError
from facefusion.ai_control import service
from facefusion.metadata import get as get_metadata


PROTOCOL_VERSIONS = [ '2024-11-05', '2025-03-26', '2025-06-18' ]
UI_KEYS = [ 'ui_workflow', 'ui_layouts', 'open_browser', 'preview_mode', 'preview_resolution', 'preview_frame', 'ui_view', 'show_guide', 'webcam_mode', 'webcam_resolution', 'webcam_fps', 'webcam_device_id' ]
EXECUTION_KEYS = [ 'execution_providers', 'execution_device_ids', 'execution_thread_count', 'video_memory_strategy', 'log_level' ]
RESOURCES =\
[
	{ 'uri': 'facefusion://status', 'name': 'status', 'mimeType': 'application/json', 'description': '语言、路径、处理器和进度。' },
	{ 'uri': 'facefusion://state', 'name': 'state', 'mimeType': 'application/json', 'description': '功能目录里每个键的当前值。' },
	{ 'uri': 'facefusion://features', 'name': 'features', 'mimeType': 'application/json', 'description': '可控制功能：键、类型、合法值和优先级。' },
	{ 'uri': 'facefusion://jobs', 'name': 'jobs', 'mimeType': 'application/json', 'description': 'drafted、queued、completed、failed 中的任务。' }
]


def _flag(arguments : Dict[str, Any], key : str, default : bool = False) -> bool:
	if key not in arguments:
		return default

	value = arguments.get(key)

	if not isinstance(value, bool):
		raise ControlError('{key} must be a boolean'.format(key = key))

	return value


def _object(arguments : Dict[str, Any], key : str) -> Dict[str, Any]:
	value = arguments.get(key) or {}

	if not isinstance(value, dict):
		raise ControlError('{key} must be an object'.format(key = key))

	return value


def _tools() -> List[Dict[str, Any]]:
	return\
	[
		('get_status', '读取语言、路径、处理器、下载进度和进程状态。', { 'type': 'object', 'properties': {} }, lambda arguments : service.get_status()),
		('get_state', '读取全部或指定状态键。', { 'type': 'object', 'properties': { 'keys': { 'type': 'array', 'items': { 'type': 'string' } } } }, lambda arguments : service.get_state(arguments.get('keys'))),
		('list_features', '列出可控制功能。priority 可选 P0、P1、P2。', { 'type': 'object', 'properties': { 'priority': { 'type': 'string' } } }, lambda arguments : service.list_features(arguments.get('priority'))),
		('list_choices', '列出某个状态键当前允许的取值。', { 'type': 'object', 'required': [ 'key' ], 'properties': { 'key': { 'type': 'string' } } }, lambda arguments : service.list_choices(arguments['key'])),
		('set_option', '校验并写入一个状态键或会话键。', { 'type': 'object', 'required': [ 'key', 'value' ], 'properties': { 'key': { 'type': 'string' } } }, lambda arguments : service.set_option(arguments['key'], arguments.get('value'))),
		('set_options', '按对象顺序写入多个键。', { 'type': 'object', 'required': [ 'values' ], 'properties': { 'values': { 'type': 'object' } } }, lambda arguments : service.set_options(_object(arguments, 'values'))),
		('set_language', '设置语言。persist=true 才写入 ini，且不重启界面。', { 'type': 'object', 'required': [ 'language' ], 'properties': { 'language': { 'type': 'string' }, 'persist': { 'type': 'boolean' } } }, lambda arguments : service.set_language(arguments['language'], _flag(arguments, 'persist'))),
		('set_theme', '设置 dark 或 light。persist=true 才写入 ini。', { 'type': 'object', 'required': [ 'theme' ], 'properties': { 'theme': { 'type': 'string' }, 'persist': { 'type': 'boolean' } } }, lambda arguments : service.set_theme(arguments['theme'], _flag(arguments, 'persist'))),
		('set_processors', '设置处理器列表。', { 'type': 'object', 'required': [ 'processors' ], 'properties': { 'processors': { 'type': 'array', 'items': { 'type': 'string' } } } }, lambda arguments : service.set_processors(arguments['processors'])),
		('set_source', '设置源文件列表。', { 'type': 'object', 'required': [ 'paths' ], 'properties': { 'paths': { 'type': 'array', 'items': { 'type': 'string' } } } }, lambda arguments : service.set_source(arguments['paths'])),
		('set_target', '设置目标文件。', { 'type': 'object', 'required': [ 'path' ], 'properties': { 'path': { 'type': 'string' } } }, lambda arguments : service.set_target(arguments['path'])),
		('set_output', '设置输出路径。', { 'type': 'object', 'required': [ 'path' ], 'properties': { 'path': { 'type': 'string' } } }, lambda arguments : service.set_output(arguments['path'])),
		('set_face_swapper_model', '设置换脸模型，并可同时设置像素提升和权重。', { 'type': 'object', 'required': [ 'model' ], 'properties': { 'model': { 'type': 'string' }, 'pixel_boost': { 'type': 'string' }, 'weight': { 'type': 'number' } } }, lambda arguments : service.set_face_swapper_model(arguments['model'], arguments.get('pixel_boost'), arguments.get('weight'))),
		('set_ui', '设置界面工作流、预览和摄像头会话项。', { 'type': 'object', 'properties': { key : {} for key in UI_KEYS } }, lambda arguments : service.set_ui(**{ key : arguments[key] for key in UI_KEYS if key in arguments })),
		('set_execution', '设置推理后端、线程、显存策略和日志级别。', { 'type': 'object', 'properties': { key : {} for key in EXECUTION_KEYS } }, lambda arguments : service.set_execution(**{ key : arguments[key] for key in EXECUTION_KEYS if key in arguments })),
		('set_batch_patterns', '设置批量通配。', { 'type': 'object', 'properties': { 'source_pattern': { 'type': 'string' }, 'target_pattern': { 'type': 'string' }, 'output_pattern': { 'type': 'string' } } }, lambda arguments : service.set_batch_patterns(arguments.get('source_pattern'), arguments.get('target_pattern'), arguments.get('output_pattern'))),
		('plan_preview', '检查素材并返回将使用的工作流，不渲染预览。', { 'type': 'object', 'properties': {} }, lambda arguments : service.plan_preview()),
		('plan_batch', '展开批量通配，不创建任务。', { 'type': 'object', 'properties': {} }, lambda arguments : service.plan_batch()),
		('run_instant', '按当前状态做即时处理。dry_run=true 只返回计划。', { 'type': 'object', 'properties': { 'dry_run': { 'type': 'boolean' } } }, lambda arguments : service.run_instant(_flag(arguments, 'dry_run'))),
		('run_batch', '按通配批量处理。dry_run=true 只返回计划。', { 'type': 'object', 'properties': { 'dry_run': { 'type': 'boolean' } } }, lambda arguments : service.run_batch(_flag(arguments, 'dry_run'))),
		('stop_processing', '请求停止当前处理。', { 'type': 'object', 'properties': {} }, lambda arguments : service.stop_processing()),
		('clear_temp', '清理当前目标的临时帧目录。', { 'type': 'object', 'properties': {} }, lambda arguments : service.clear_temp()),
		('list_jobs', '按状态列出任务。省略 status 时返回全部。', { 'type': 'object', 'properties': { 'status': { 'type': 'string' } } }, lambda arguments : service.list_jobs(arguments.get('status'))),
		('create_job', '创建草稿任务。', { 'type': 'object', 'required': [ 'job_id' ], 'properties': { 'job_id': { 'type': 'string' } } }, lambda arguments : service.create_job(arguments['job_id'])),
		('add_job_step', '把当前状态追加为草稿步骤，可用 values 先改状态。', { 'type': 'object', 'required': [ 'job_id' ], 'properties': { 'job_id': { 'type': 'string' }, 'values': { 'type': 'object' } } }, lambda arguments : service.add_job_step(arguments['job_id'], _object(arguments, 'values') if arguments.get('values') is not None else None)),
		('remix_job_step', '基于已有步骤追加 remix。', { 'type': 'object', 'required': [ 'job_id', 'step_index' ], 'properties': { 'job_id': { 'type': 'string' }, 'step_index': { 'type': 'integer' }, 'values': { 'type': 'object' } } }, lambda arguments : service.remix_job_step(arguments['job_id'], arguments['step_index'], arguments.get('values'))),
		('insert_job_step', '在指定位置插入步骤。', { 'type': 'object', 'required': [ 'job_id', 'step_index' ], 'properties': { 'job_id': { 'type': 'string' }, 'step_index': { 'type': 'integer' }, 'values': { 'type': 'object' } } }, lambda arguments : service.insert_job_step(arguments['job_id'], arguments['step_index'], arguments.get('values'))),
		('remove_job_step', '删除草稿中的步骤。', { 'type': 'object', 'required': [ 'job_id', 'step_index' ], 'properties': { 'job_id': { 'type': 'string' }, 'step_index': { 'type': 'integer' } } }, lambda arguments : service.remove_job_step(arguments['job_id'], arguments['step_index'])),
		('submit_job', '提交草稿任务到队列。', { 'type': 'object', 'required': [ 'job_id' ], 'properties': { 'job_id': { 'type': 'string' } } }, lambda arguments : service.submit_job(arguments['job_id'])),
		('submit_jobs', '提交全部草稿。', { 'type': 'object', 'properties': { 'halt_on_error': { 'type': 'boolean' } } }, lambda arguments : service.submit_jobs(_flag(arguments, 'halt_on_error'))),
		('delete_job', '删除一个任务。', { 'type': 'object', 'required': [ 'job_id' ], 'properties': { 'job_id': { 'type': 'string' } } }, lambda arguments : service.delete_job(arguments['job_id'])),
		('delete_jobs', '删除全部任务。必须 confirm=true。', { 'type': 'object', 'properties': { 'halt_on_error': { 'type': 'boolean' }, 'confirm': { 'type': 'boolean' } } }, lambda arguments : service.delete_jobs(_flag(arguments, 'halt_on_error'), _flag(arguments, 'confirm'))),
		('run_job', '运行已排队任务。dry_run=true 不执行推理。', { 'type': 'object', 'required': [ 'job_id' ], 'properties': { 'job_id': { 'type': 'string' }, 'dry_run': { 'type': 'boolean' } } }, lambda arguments : service.run_job(arguments['job_id'], _flag(arguments, 'dry_run'))),
		('run_jobs', '运行全部排队任务。dry_run=true 只报告队列。', { 'type': 'object', 'properties': { 'dry_run': { 'type': 'boolean' }, 'halt_on_error': { 'type': 'boolean' } } }, lambda arguments : service.run_jobs(_flag(arguments, 'dry_run'), _flag(arguments, 'halt_on_error'))),
		('retry_job', '重试失败任务。dry_run=true 不改状态。', { 'type': 'object', 'required': [ 'job_id' ], 'properties': { 'job_id': { 'type': 'string' }, 'dry_run': { 'type': 'boolean' } } }, lambda arguments : service.retry_job(arguments['job_id'], _flag(arguments, 'dry_run'))),
		('retry_jobs', '重试全部失败任务。dry_run=true 只报告。', { 'type': 'object', 'properties': { 'dry_run': { 'type': 'boolean' }, 'halt_on_error': { 'type': 'boolean' } } }, lambda arguments : service.retry_jobs(_flag(arguments, 'dry_run'), _flag(arguments, 'halt_on_error'))),
		('download_models', '设置下载范围。execute=false 时不下载。', { 'type': 'object', 'properties': { 'download_scope': { 'type': 'string' }, 'download_providers': { 'type': 'array', 'items': { 'type': 'string' } }, 'execute': { 'type': 'boolean' } } }, lambda arguments : service.download_models(arguments.get('download_scope'), arguments.get('download_providers'), _flag(arguments, 'execute'))),
		('get_download_status', '读取下载进度。', { 'type': 'object', 'properties': {} }, lambda arguments : service.get_download_status()),
		('quit', '停止 AI 接口。terminate_app=true 才会退出整个程序。', { 'type': 'object', 'properties': { 'terminate_app': { 'type': 'boolean' } } }, lambda arguments : service.quit(_flag(arguments, 'terminate_app')))
	]


def tool_definitions() -> List[Dict[str, Any]]:
	definitions = []

	for name, description, schema, _handler in _tools():
		definitions.append(
		{
			'name': name,
			'description': description,
			'inputSchema': schema
		})

	return definitions


def call_tool(name : str, arguments : Optional[Dict[str, Any]]) -> Dict[str, Any]:
	if arguments is None:
		arguments = {}

	if not isinstance(arguments, dict):
		raise ControlError('arguments must be an object')

	for tool_name, _description, _schema, handler in _tools():
		if tool_name == name:
			return handler(arguments)

	raise ControlError('unknown tool {name}'.format(name = name), 'unknown_tool')


def _result(message_id : Any, payload : Dict[str, Any]) -> Dict[str, Any]:
	return\
	{
		'jsonrpc': '2.0',
		'id': message_id,
		'result': payload
	}


def _error(message_id : Any, code : int, message : str) -> Dict[str, Any]:
	return\
	{
		'jsonrpc': '2.0',
		'id': message_id,
		'error':
		{
			'code': code,
			'message': message
		}
	}


def _tool_result(message_id : Any, body : Dict[str, Any], is_error : bool) -> Dict[str, Any]:
	return _result(message_id,
	{
		'content':
		[
			{
				'type': 'text',
				'text': json.dumps(body, ensure_ascii = False)
			}
		],
		'structuredContent': body,
		'isError': is_error
	})


def handle(message : Any) -> Optional[Dict[str, Any]]:
	if isinstance(message, list):
		responses = [ handle(item) for item in message ]
		return [ item for item in responses if item is not None ]

	if not isinstance(message, dict):
		return _error(None, -32600, 'invalid request')

	method = message.get('method')
	message_id = message.get('id')
	params = message.get('params') or {}

	if isinstance(method, str) and method.startswith('notifications/'):
		return None

	if 'id' not in message:
		return None

	if method == 'initialize':
		requested = params.get('protocolVersion')
		version = requested if requested in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0]

		return _result(message_id,
		{
			'protocolVersion': version,
			'capabilities':
			{
				'tools': { 'listChanged': False },
				'resources': { 'subscribe': False, 'listChanged': False }
			},
			'serverInfo':
			{
				'name': 'facefusion',
				'version': get_metadata('version') or '0'
			}
		})

	if method == 'ping':
		return _result(message_id, {})

	if method == 'tools/list':
		return _result(message_id, { 'tools': tool_definitions() })

	if method == 'tools/call':
		try:
			body = call_tool(params.get('name'), params.get('arguments') or {})
			return _tool_result(message_id, body, False)
		except ControlError as exception:
			body =\
			{
				'ok': False,
				'error':
				{
					'code': exception.code,
					'message': exception.message
				}
			}
			return _tool_result(message_id, body, True)
		except KeyError as exception:
			body =\
			{
				'ok': False,
				'error':
				{
					'code': 'invalid_argument',
					'message': 'missing {field}'.format(field = exception.args[0] if exception.args else 'field')
				}
			}
			return _tool_result(message_id, body, True)
		except Exception as exception:
			return _error(message_id, -32603, str(exception))

	if method == 'resources/list':
		return _result(message_id, { 'resources': RESOURCES })

	if method == 'resources/read':
		try:
			body = service.read_resource(params.get('uri'))
			return _result(message_id,
			{
				'contents':
				[
					{
						'uri': params.get('uri'),
						'mimeType': 'application/json',
						'text': json.dumps(body, ensure_ascii = False)
					}
				]
			})
		except ControlError as exception:
			return _error(message_id, -32004, exception.message)

	return _error(message_id, -32601, 'method not found')
