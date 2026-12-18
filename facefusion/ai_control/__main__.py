import argparse
import sys

from facefusion.ai_control import service
from facefusion.ai_control.transport import _serve_thread, serve_http, serve_stdio


def main() -> None:
	program = argparse.ArgumentParser(description = 'FaceFusion AI control server')
	program.add_argument('--jobs-path', default = None)
	program.add_argument('--host', default = '127.0.0.1')
	program.add_argument('--port', type = int, default = 7861)
	program.add_argument('--http', action = 'store_true', help = 'serve HTTP/MCP on the bind address')
	program.add_argument('--stdio', action = 'store_true', help = 'serve MCP on standard input')
	program.add_argument('--token', default = None, help = 'optional bearer token for HTTP')
	args = program.parse_args()

	if args.http and args.stdio:
		service.bootstrap(jobs_path = args.jobs_path, force = True)
		service.set_token(args.token)
		_serve_thread(args.host, args.port)
		sys.exit(serve_stdio())

	if args.http:
		sys.exit(serve_http(args.host, args.port, args.jobs_path, args.token))

	sys.exit(serve_stdio(args.jobs_path))


if __name__ == '__main__':
	main()
