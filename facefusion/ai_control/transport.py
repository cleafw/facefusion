import hmac
import json
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import parse_qs, urlsplit

from facefusion.ai_control import protocol, service
from facefusion.ai_control.service import ControlError


_LOOPBACK_HOSTS = { '127.0.0.1', 'localhost', '::1' }
_HTTP_BASE : Optional[str] = None
_DOC_PATHS = { '/api/docs', '/api/ai-docs', '/api/docs.md' }


def remember_http_base(host : str, port : int) -> None:
	global _HTTP_BASE

	shown = host or '127.0.0.1'

	if shown in [ '0.0.0.0', '::', '' ]:
		shown = '127.0.0.1'

	if ':' in shown and not shown.startswith('['):
		shown = '[' + shown + ']'

	_HTTP_BASE = 'http://{host}:{port}'.format(host = shown, port = int(port))


def current_http_base() -> Optional[str]:
	return _HTTP_BASE


def clear_http_base() -> None:
	global _HTTP_BASE

	_HTTP_BASE = None


def _track_server(server : 'ControlServer') -> None:
	host, port = server.server_address
	remember_http_base(str(host), int(port))
	original = server.shutdown

	def shutdown() -> None:
		clear_http_base()
		original()

	server.shutdown = shutdown # type: ignore[method-assign]


def _announce(server : 'ControlServer') -> None:
	host, port = server.server_address
	sys.stderr.write('FaceFusion AI API http://{host}:{port}/mcp\n'.format(host = host, port = port))
	base = current_http_base() or 'http://{host}:{port}'.format(host = host, port = port)
	sys.stderr.write('FaceFusion AI docs {base}/api/docs\n'.format(base = base))


def warn_host(host : str) -> None:
	if host in _LOOPBACK_HOSTS:
		return

	sys.stderr.write('FaceFusion AI API is bound to {host} without authentication by default. Do not expose it to an untrusted network unless --ai-token / --token is set.\n'.format(host = host))


class ControlServer(ThreadingHTTPServer):
	allow_reuse_address = True
	daemon_threads = True


class ControlHandler(BaseHTTPRequestHandler):
	protocol_version = 'HTTP/1.1'

	def log_message(self, format : str, *args : Any) -> None:
		return

	def _authorized(self) -> bool:
		token = service.get_token()

		if not token:
			return True

		header = self.headers.get('Authorization') or ''

		try:
			return hmac.compare_digest(header, 'Bearer ' + token)
		except Exception:
			return False

	def _send_body(self, status : int, raw : bytes, content_type : str, disposition : Optional[str] = None) -> None:
		self.send_response(status)
		self.send_header('Content-Type', content_type)
		self.send_header('Content-Length', str(len(raw)))

		if disposition:
			self.send_header('Content-Disposition', disposition)

		self.send_header('Access-Control-Allow-Origin', 'http://127.0.0.1')
		self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
		self.end_headers()
		self.wfile.write(raw)

	def _send_json(self, status : int, payload : Any) -> None:
		raw = json.dumps(payload, ensure_ascii = False).encode('utf-8')
		self._send_body(status, raw, 'application/json; charset=utf-8')

	def _send_docs(self, path : str, query : Dict[str, List[str]]) -> None:
		from facefusion.ai_control import docs as api_docs

		host = self.headers.get('Host')
		base = 'http://' + host if host else (current_http_base() or 'http://127.0.0.1:7861')
		accept = self.headers.get('Accept') or ''
		markdown_requested = path == '/api/docs.md' or query.get('format', [ '' ])[0] == 'markdown' or 'text/markdown' in accept

		if markdown_requested:
			body = api_docs.render_markdown().encode('utf-8')
			disposition = 'attachment; filename="API.md"' if path == '/api/docs.md' else None
			self._send_body(200, body, 'text/markdown; charset=utf-8', disposition)
			return

		self._send_json(200, api_docs.catalog(base))

	def _send_error(self, status : int, code : str, message : str) -> None:
		self._send_json(status, { 'ok': False, 'error': { 'code': code, 'message': message } })

	def do_OPTIONS(self) -> None:
		self._send_json(200, { 'ok': True })

	def do_GET(self) -> None:
		if not self._authorized():
			self._send_error(401, 'unauthorized', 'bearer token required')
			return

		parts = urlsplit(self.path)
		query = parse_qs(parts.query)

		try:
			if parts.path in _DOC_PATHS:
				self._send_docs(parts.path, query)
				return

			if parts.path == '/mcp/sse':
				self._send_sse()
				return

			if parts.path == '/health':
				self._send_json(200, { 'ok': True })
				return

			if parts.path == '/api/status':
				self._send_json(200, service.get_status())
				return

			if parts.path == '/api/state':
				self._send_json(200, service.get_state(query.get('keys')))
				return

			if parts.path == '/api/features':
				priority = query.get('priority', [ None ])[0]
				self._send_json(200, service.list_features(priority))
				return

			if parts.path == '/api/jobs':
				status = query.get('status', [ None ])[0]
				self._send_json(200, service.list_jobs(status))
				return

			if parts.path == '/api/choices':
				key = query.get('key', [ None ])[0]

				if not key:
					raise ControlError('key is required')

				self._send_json(200, service.list_choices(key))
				return
		except ControlError as exception:
			self._send_error(400, exception.code, exception.message)
			return
		except Exception as exception:
			self._send_error(500, 'internal', str(exception))
			return

		self._send_error(404, 'not_found', 'unknown path')

	def do_POST(self) -> None:
		length = int(self.headers.get('Content-Length') or 0)
		raw = self.rfile.read(length) if length else b''

		if not self._authorized():
			self._send_error(401, 'unauthorized', 'bearer token required')
			return

		parts = urlsplit(self.path)

		try:
			payload = json.loads(raw.decode('utf-8')) if raw else {}

			if not isinstance(payload, dict):
				raise ControlError('JSON body must be an object')
		except (json.JSONDecodeError, ControlError) as exception:
			message = exception.message if isinstance(exception, ControlError) else 'invalid JSON'
			self._send_error(400, 'invalid_json', message)
			return

		try:
			if parts.path == '/mcp':
				response = protocol.handle(payload)
				self._send_json(200, response if response is not None else {})
				return

			if parts.path == '/api/call':
				result = protocol.call_tool(payload.get('name'), payload.get('arguments') or {})
				self._send_json(200, { 'ok': True, 'result': result })
				return
		except ControlError as exception:
			self._send_json(200, { 'ok': False, 'error': { 'code': exception.code, 'message': exception.message } })
			return
		except Exception as exception:
			self._send_error(500, 'internal', str(exception))
			return

		self._send_error(404, 'not_found', 'unknown path')

	def _send_sse(self) -> None:
		self.send_response(200)
		self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
		self.send_header('Cache-Control', 'no-cache')
		self.send_header('Connection', 'close')
		self.end_headers()

		try:
			self.wfile.write(b'event: endpoint\ndata: /mcp\n\n')
			self.wfile.flush()

			while not service.shutdown_requested():
				self.wfile.write(b': ping\n\n')
				self.wfile.flush()
				service.wait_for_shutdown(15)
		except Exception:
			return


def _shutdown_later(server : ControlServer) -> None:
	def stop() -> None:
		try:
			server.shutdown()
		except Exception:
			return

	threading.Thread(target = stop, name = 'facefusion-ai-stop', daemon = True).start()


def _bind(host : str, port : int) -> ControlServer:
	warn_host(host)
	server = ControlServer((host, int(port)), ControlHandler)
	service.set_shutdown_hook(lambda : _shutdown_later(server))
	_track_server(server)
	return server


def _serve_thread(host : str, port : int) -> Tuple[ControlServer, threading.Thread]:
	server = _bind(host, port)
	thread = threading.Thread(target = server.serve_forever, name = 'facefusion-ai-http', daemon = True)
	thread.start()
	_announce(server)
	return server, thread


def start_background(host : str = '127.0.0.1', port : int = 7861, jobs_path : Optional[str] = None, token : Optional[str] = None) -> Tuple[ControlServer, threading.Thread]:
	service.bootstrap(jobs_path = jobs_path, force = True)
	service.set_token(token)
	return _serve_thread(host, port)


def start_embedded_http(args : Dict[str, Any]) -> Tuple[ControlServer, threading.Thread]:
	service.attach()
	service.set_token(args.get('ai_token'))
	host = args.get('ai_host') or '127.0.0.1'
	port = int(args.get('ai_port') or 7861)
	return _serve_thread(host, port)


def _write_stdout(payload : Any) -> None:
	sys.stdout.write(json.dumps(payload, ensure_ascii = False) + '\n')
	sys.stdout.flush()


def _read_message() -> Optional[Any]:
	while True:
		line = sys.stdin.readline()

		if line == '':
			return None

		if line.lower().startswith('content-length:'):
			length = int(line.split(':', 1)[1].strip())

			while True:
				extra = sys.stdin.readline()

				if extra in [ '\n', '\r\n', '' ]:
					break

			body = sys.stdin.read(length)

			if not body:
				return None

			return json.loads(body)

		stripped = line.strip()

		if not stripped:
			continue

		return json.loads(stripped)


def serve_stdio(jobs_path : Optional[str] = None) -> int:
	service.ensure_started(jobs_path)
	sys.stderr.write('FaceFusion MCP stdio ready\n')

	while not service.shutdown_requested():
		try:
			message = _read_message()
		except json.JSONDecodeError:
			_write_stdout(protocol._error(None, -32700, 'parse error'))
			continue

		if message is None:
			break

		response = protocol.handle(message)

		if response is not None:
			_write_stdout(response)

	return 0


def serve_http(host : str = '127.0.0.1', port : int = 7861, jobs_path : Optional[str] = None, token : Optional[str] = None) -> int:
	service.bootstrap(jobs_path = jobs_path, force = True)
	service.set_token(token)
	server = _bind(host, port)
	_announce(server)

	try:
		server.serve_forever()
	except KeyboardInterrupt:
		server.shutdown()

	return 0


def serve_from_cli(args : Dict[str, Any]) -> int:
	service.attach()
	service.set_token(args.get('ai_token'))
	host = args.get('ai_host') or '127.0.0.1'
	port = int(args.get('ai_port') or 7861)
	use_http = bool(args.get('ai_http'))
	use_stdio = bool(args.get('ai_stdio')) or not use_http

	if use_http and not use_stdio:
		return _serve_attached_http(host, port)

	if use_http:
		_serve_thread(host, port)

	return serve_stdio()


def _serve_attached_http(host : str, port : int) -> int:
	server = _bind(host, port)
	_announce(server)

	try:
		server.serve_forever()
	except KeyboardInterrupt:
		server.shutdown()

	return 0
