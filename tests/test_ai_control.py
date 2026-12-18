import copy
import http.client
import json
import os
import queue
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import get_args

import pytest

from facefusion import process_manager, state_manager, translator
from facefusion.ai_control.transport import start_background
from facefusion.jobs import job_manager
from facefusion.types import StateKey


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_TOOLS =\
[
	'get_status',
	'get_state',
	'list_features',
	'list_choices',
	'set_option',
	'set_options',
	'set_language',
	'set_theme',
	'set_processors',
	'set_source',
	'set_target',
	'set_output',
	'set_face_swapper_model',
	'set_ui',
	'set_execution',
	'set_batch_patterns',
	'plan_preview',
	'plan_batch',
	'run_instant',
	'run_batch',
	'stop_processing',
	'clear_temp',
	'list_jobs',
	'create_job',
	'add_job_step',
	'remix_job_step',
	'insert_job_step',
	'remove_job_step',
	'submit_job',
	'submit_jobs',
	'delete_job',
	'delete_jobs',
	'run_job',
	'run_jobs',
	'retry_job',
	'retry_jobs',
	'download_models',
	'get_download_status',
	'quit'
]
PROCESSOR_KEYS =\
[
	'age_modifier_model',
	'background_remover_model',
	'deep_swapper_model',
	'expression_restorer_model',
	'face_debugger_items',
	'face_editor_model',
	'face_enhancer_model',
	'face_swapper_model',
	'frame_colorizer_model',
	'frame_enhancer_model',
	'lip_syncer_model'
]


@pytest.fixture(autouse = True)
def project_root():
	previous = os.getcwd()
	os.chdir(ROOT)
	yield
	os.chdir(previous)


@pytest.fixture
def api_server(tmp_path):
	snapshot = copy.deepcopy(state_manager.STATE_SET)
	previous_language = translator.get_language()
	previous_jobs = job_manager.JOBS_PATH
	previous_process = process_manager.get_process_state()
	server, thread = start_background('127.0.0.1', 0, jobs_path = str(tmp_path / 'jobs'))
	base = 'http://127.0.0.1:{port}'.format(port = server.server_address[1])

	try:
		yield base
	finally:
		try:
			server.shutdown()
		except Exception:
			pass

		thread.join(5)
		server.server_close()
		state_manager.STATE_SET['cli'] = snapshot['cli']
		state_manager.STATE_SET['ui'] = snapshot['ui']
		translator.set_language(previous_language)
		job_manager.JOBS_PATH = previous_jobs
		process_manager.set_process_state(previous_process)


def post_json(url, payload, token = None):
	data = json.dumps(payload).encode('utf-8')
	headers = { 'Content-Type': 'application/json' }

	if token:
		headers['Authorization'] = 'Bearer ' + token

	request = urllib.request.Request(url, data = data, headers = headers)

	with urllib.request.urlopen(request, timeout = 60) as response:
		return json.loads(response.read().decode('utf-8'))


def mcp_result(base, method, params = None, token = None, message_id = 1):
	return post_json(base + '/mcp',
	{
		'jsonrpc': '2.0',
		'id': message_id,
		'method': method,
		'params': params or {}
	}, token)


def tool(base, name, arguments = None, token = None):
	response = mcp_result(base, 'tools/call', { 'name': name, 'arguments': arguments or {} }, token)
	assert 'result' in response, response
	result = response['result']
	body = json.loads(result['content'][0]['text'])
	assert body == result['structuredContent']
	return result, body


def test_http_mcp_drives_state(api_server, tmp_path) -> None:
	ini_path = ROOT / 'facefusion.ini'
	ini_mtime = ini_path.stat().st_mtime_ns
	source = tmp_path / 'ai-control-source.png'
	target = tmp_path / 'ai-control-target.png'
	output = tmp_path / 'output.png'
	source.write_bytes(b'png')
	target.write_bytes(b'png')
	batch = tmp_path / 'batch'
	batch.mkdir()
	(batch / 'source-a.png').write_bytes(b'png')
	(batch / 'target-a.png').write_bytes(b'png')
	(batch / 'target-b.png').write_bytes(b'png')

	initialized = mcp_result(api_server, 'initialize', { 'protocolVersion': '2024-11-05', 'capabilities': {}, 'clientInfo': { 'name': 'pytest', 'version': '1' } })
	assert initialized['result']['protocolVersion'] == '2024-11-05'
	assert initialized['result']['serverInfo']['name'] == 'facefusion'

	tools = mcp_result(api_server, 'tools/list')['result']['tools']
	assert [ item['name'] for item in tools ] == EXPECTED_TOOLS

	features = tool(api_server, 'list_features')[1]
	feature_keys = { item['key'] for item in features['features'] }
	missing_state = [ key for key in get_args(StateKey) if key not in feature_keys ]
	missing_processors = [ key for key in PROCESSOR_KEYS if key not in feature_keys ]
	assert missing_state == []
	assert missing_processors == []

	assert tool(api_server, 'set_language', { 'language': 'en', 'persist': False })[1]['value'] == 'en'
	assert state_manager.STATE_SET['cli']['language'] == 'en'
	assert state_manager.STATE_SET['ui']['language'] == 'en'
	assert translator.get_language() == 'en'

	assert tool(api_server, 'set_processors', { 'processors': [ 'face_enhancer', 'face_swapper' ] })[1]['value'] == [ 'face_enhancer', 'face_swapper' ]
	assert tool(api_server, 'set_source', { 'paths': [ str(source) ] })[1]['value'] == [ str(source) ]
	assert tool(api_server, 'set_target', { 'path': str(target) })[1]['value'] == str(target)
	assert tool(api_server, 'set_output', { 'path': str(output) })[1]['value'] == str(output)

	swapped = tool(api_server, 'set_face_swapper_model', { 'model': 'simswap_unofficial_512' })[1]
	assert swapped['face_swapper_model'] == 'simswap_unofficial_512'
	assert swapped['face_swapper_pixel_boost'] == '512x512'
	weighted = tool(api_server, 'set_face_swapper_model', { 'model': 'inswapper_128', 'pixel_boost': '128x128', 'weight': 0.5 })[1]
	assert weighted['face_swapper_pixel_boost'] == '128x128'
	assert weighted['face_swapper_weight'] == 0.5

	assert tool(api_server, 'set_option', { 'key': 'face_detector_score', 'value': 0.65 })[1]['value'] == 0.65
	rejected, rejected_body = tool(api_server, 'set_option', { 'key': 'face_detector_score', 'value': 0.51 })
	assert rejected['isError'] is True
	assert rejected_body['error']['code'] == 'invalid_argument'
	assert tool(api_server, 'get_state', { 'keys': [ 'face_detector_score' ] })[1]['values']['face_detector_score'] == 0.65

	assert tool(api_server, 'set_option', { 'key': 'face_detector_margin', 'value': 8 })[1]['value'] == [ 8, 8, 8, 8 ]
	assert tool(api_server, 'set_options', { 'values': { 'age_modifier_direction': 10, 'workflow_mode': 'image-to-image' } })[1]['ok'] is True
	assert tool(api_server, 'set_theme', { 'theme': 'light', 'persist': False })[1]['value'] == 'light'
	assert tool(api_server, 'set_ui', { 'ui_workflow': 'job_runner', 'preview_mode': 'frame-by-frame', 'preview_resolution': '512x512', 'preview_frame': 3, 'webcam_mode': 'inline' })[1]['ok'] is True

	providers = tool(api_server, 'list_choices', { 'key': 'execution_providers' })[1]['choices']
	assert 'cpu' in providers
	assert tool(api_server, 'set_execution', { 'execution_providers': [ 'cpu' ], 'execution_thread_count': 4, 'video_memory_strategy': 'tolerant' })[1]['ok'] is True

	status = tool(api_server, 'get_status')[1]
	assert status['language'] == 'en'
	assert status['ui_theme'] == 'light'
	assert status['processors'] == [ 'face_enhancer', 'face_swapper' ]
	assert status['embedded'] is False

	preview = tool(api_server, 'plan_preview')[1]
	assert preview['ready'] is True
	assert preview['executed'] is False
	assert preview['detected_workflow_mode'] == 'image-to-image'
	assert preview['preview_frame'] == 3
	instant = tool(api_server, 'run_instant', { 'dry_run': True })[1]
	assert instant['executed'] is False
	assert instant['ready'] is True
	assert 'processors' in instant['step_args']

	patterns = tool(api_server, 'set_batch_patterns',
	{
		'source_pattern': str(batch / 'source-*.png'),
		'target_pattern': str(batch / 'target-*.png'),
		'output_pattern': str(batch / '{index}-{source_name}-{target_name}{target_extension}')
	})[1]
	assert patterns['ok'] is True
	planned = tool(api_server, 'plan_batch')[1]
	assert planned['executed'] is False
	assert len(planned['steps']) == 2
	dry_batch = tool(api_server, 'run_batch', { 'dry_run': True })[1]
	assert dry_batch['executed'] is False
	assert len(dry_batch['steps']) == 2

	assert tool(api_server, 'list_jobs')[1]['jobs']['drafted'] == {}
	assert tool(api_server, 'create_job', { 'job_id': 'ai-job-1' })[1]['status'] == 'drafted'
	assert tool(api_server, 'add_job_step', { 'job_id': 'ai-job-1' })[1]['step_total'] == 1
	assert tool(api_server, 'insert_job_step', { 'job_id': 'ai-job-1', 'step_index': 0 })[1]['step_total'] == 2
	assert tool(api_server, 'remove_job_step', { 'job_id': 'ai-job-1', 'step_index': 1 })[1]['step_total'] == 1
	assert tool(api_server, 'remix_job_step', { 'job_id': 'ai-job-1', 'step_index': 0 })[1]['step_total'] == 2
	assert tool(api_server, 'submit_job', { 'job_id': 'ai-job-1' })[1]['status'] == 'queued'
	queued = tool(api_server, 'list_jobs', { 'status': 'queued' })[1]['jobs']['queued']
	assert 'ai-job-1' in queued
	dry_run = tool(api_server, 'run_job', { 'job_id': 'ai-job-1', 'dry_run': True })[1]
	assert dry_run['executed'] is False
	assert dry_run['matches'] is True
	assert 'ai-job-1' in tool(api_server, 'list_jobs', { 'status': 'queued' })[1]['jobs']['queued']
	retry = tool(api_server, 'retry_job', { 'job_id': 'ai-job-1', 'dry_run': True })[1]
	assert retry['matches'] is False
	assert tool(api_server, 'run_jobs', { 'dry_run': True })[1]['matches'] == [ 'ai-job-1' ]
	refused, refused_body = tool(api_server, 'delete_jobs', {})
	assert refused['isError'] is True
	assert refused_body['error']['code'] == 'confirmation_required'
	assert tool(api_server, 'delete_job', { 'job_id': 'ai-job-1' })[1]['ok'] is True
	assert 'ai-job-1' not in tool(api_server, 'list_jobs', { 'status': 'queued' })[1]['jobs']['queued']

	download = tool(api_server, 'download_models', { 'download_scope': 'lite', 'download_providers': [ 'huggingface' ], 'execute': False })[1]
	assert download['executed'] is False
	assert download['download_scope'] == 'lite'
	assert tool(api_server, 'get_download_status')[1]['download_scope'] == 'lite'
	assert tool(api_server, 'stop_processing')[1]['process_state'] == 'stopping'
	assert tool(api_server, 'clear_temp')[1]['ok'] is True

	unknown, unknown_body = tool(api_server, 'no-such-tool', {})
	assert unknown['isError'] is True
	assert unknown_body['error']['code'] == 'unknown_tool'

	resource = mcp_result(api_server, 'resources/read', { 'uri': 'facefusion://status' })
	assert json.loads(resource['result']['contents'][0]['text'])['language'] == 'en'
	resources = mcp_result(api_server, 'resources/list')['result']['resources']
	assert { item['uri'] for item in resources } >= { 'facefusion://state', 'facefusion://jobs' }

	rest = post_json(api_server + '/api/call', { 'name': 'set_option', 'arguments': { 'key': 'log_level', 'value': 'warn' } })
	assert rest['ok'] is True
	assert rest['result']['value'] == 'warn'
	assert json.loads(urllib.request.urlopen(api_server + '/api/status', timeout = 30).read().decode('utf-8'))['language'] == 'en'

	parsed = urllib.parse.urlsplit(api_server)
	connection = http.client.HTTPConnection(parsed.hostname, parsed.port, timeout = 5)
	connection.request('GET', '/mcp/sse')
	sse = connection.getresponse()
	assert sse.readline().decode('utf-8') == 'event: endpoint\n'
	assert sse.readline().decode('utf-8') == 'data: /mcp\n'
	connection.close()

	assert ini_path.stat().st_mtime_ns == ini_mtime
	assert os.path.isfile(source)
	assert os.path.isfile(target)


def test_http_token_and_quit(tmp_path) -> None:
	snapshot = copy.deepcopy(state_manager.STATE_SET)
	previous_language = translator.get_language()
	previous_jobs = job_manager.JOBS_PATH
	previous_process = process_manager.get_process_state()
	server, thread = start_background('127.0.0.1', 0, jobs_path = str(tmp_path / 'jobs'), token = 'secret-token')
	base = 'http://127.0.0.1:{port}'.format(port = server.server_address[1])

	try:
		with pytest.raises(urllib.error.HTTPError) as caught:
			post_json(base + '/mcp', { 'jsonrpc': '2.0', 'id': 1, 'method': 'ping' })

		assert caught.value.code == 401
		pong = mcp_result(base, 'ping', token = 'secret-token')
		assert pong['result'] == {}
		stopped = tool(base, 'quit', { 'terminate_app': False }, token = 'secret-token')[1]
		assert stopped['shutdown'] is True

		deadline = time.time() + 5

		while time.time() < deadline:
			try:
				urllib.request.urlopen(base + '/health', timeout = 1)
			except Exception:
				break
			time.sleep(0.1)
		else:
			raise AssertionError('HTTP server did not stop after quit')
	finally:
		try:
			server.shutdown()
		except Exception:
			pass

		thread.join(5)
		server.server_close()
		state_manager.STATE_SET['cli'] = snapshot['cli']
		state_manager.STATE_SET['ui'] = snapshot['ui']
		translator.set_language(previous_language)
		job_manager.JOBS_PATH = previous_jobs
		process_manager.set_process_state(previous_process)


def test_stdio_mcp_roundtrip(tmp_path) -> None:
	env = os.environ.copy()
	env['PYTHONIOENCODING'] = 'utf-8'
	env['PYTHONUNBUFFERED'] = '1'
	process = subprocess.Popen(
		[ sys.executable, '-m', 'facefusion.ai_control', '--jobs-path', str(tmp_path / 'jobs') ],
		stdin = subprocess.PIPE,
		stdout = subprocess.PIPE,
		stderr = subprocess.PIPE,
		cwd = ROOT,
		env = env,
		text = True,
		encoding = 'utf-8'
	)
	messages = queue.Queue()
	stderr_parts = []

	def read_stdout() -> None:
		assert process.stdout is not None

		for line in process.stdout:
			messages.put(line)
		messages.put(None)

	def read_stderr() -> None:
		assert process.stderr is not None
		stderr_parts.append(process.stderr.read())

	threading.Thread(target = read_stdout, daemon = True).start()
	threading.Thread(target = read_stderr, daemon = True).start()

	def send(payload) -> None:
		assert process.stdin is not None
		process.stdin.write(json.dumps(payload) + '\n')
		process.stdin.flush()

	def read_json(timeout = 120):
		deadline = time.time() + timeout

		while time.time() < deadline:
			try:
				line = messages.get(timeout = 0.5)
			except queue.Empty:
				if process.poll() is not None:
					break
				continue

			if line is None:
				break

			line = line.strip()

			if not line:
				continue

			try:
				return json.loads(line)
			except json.JSONDecodeError:
				continue

		if process.poll() is None:
			process.kill()
			process.wait(timeout = 10)

		time.sleep(0.2)
		raise AssertionError('stdio MCP did not return JSON\n' + ''.join(stderr_parts))

	try:
		send({ 'jsonrpc': '2.0', 'id': 1, 'method': 'initialize', 'params': { 'protocolVersion': '2025-03-26', 'capabilities': {} } })
		initialized = read_json()
		assert initialized['result']['protocolVersion'] == '2025-03-26'
		send({ 'jsonrpc': '2.0', 'method': 'notifications/initialized' })
		send({ 'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call', 'params': { 'name': 'set_processors', 'arguments': { 'processors': [ 'face_swapper' ] } } })
		changed = read_json()
		assert changed['result']['isError'] is False
		assert json.loads(changed['result']['content'][0]['text'])['value'] == [ 'face_swapper' ]
		send({ 'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call', 'params': { 'name': 'get_state', 'arguments': { 'keys': [ 'processors', 'command' ] } } })
		state = json.loads(read_json()['result']['content'][0]['text'])
		assert state['values']['processors'] == [ 'face_swapper' ]
		assert state['values']['command'] == 'mcp'
		send({ 'jsonrpc': '2.0', 'id': 4, 'method': 'tools/call', 'params': { 'name': 'quit', 'arguments': { 'terminate_app': False } } })
		quit_body = json.loads(read_json()['result']['content'][0]['text'])
		assert quit_body['shutdown'] is True
		assert process.wait(timeout = 20) == 0
	finally:
		if process.poll() is None:
			process.kill()
			process.wait(timeout = 10)
