"""Personnel-only mTLS service for the A3 139/140 site."""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import ssl
import threading
from types import SimpleNamespace

from control_common import ControlError, audit
from personnel_roster import RosterStore


def make_handler(roster):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, body):
            raw = json.dumps(body, ensure_ascii=False).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(raw)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            if self.path == '/healthz':
                return self.reply(200, {'status': 'ok', 'workload_control': False})
            if self.path != '/roster':
                return self.reply(404, {'message': 'Not found'})
            try:
                result = roster.snapshot()
            except ControlError as error:
                return self.reply(error.status, {'message': error.message})
            return self.reply(200, result)

        def do_POST(self):
            if self.path not in ('/roster', '/roster/remove'):
                return self.reply(404, {'message': 'Not found'})
            if self.headers.get_content_type() != 'application/json':
                return self.reply(415, {'message': 'JSON required'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 < length <= 4096 or 'Transfer-Encoding' in self.headers:
                    raise ValueError
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict) or set(body) != {'request', 'actor'}:
                    raise ValueError
            except (ValueError, RecursionError):
                return self.reply(400, {'message': 'Invalid request'})
            try:
                method = roster.add if self.path == '/roster' else roster.remove
                result = method(body['request'], body['actor'])
            except ControlError as error:
                return self.reply(error.status, {'message': error.message})
            except Exception:
                return self.reply(503, {'message': 'Roster update unconfirmed'})
            return self.reply(200, result)

        def log_message(self, *args):
            pass  # Personnel events are audited by RosterStore.

    return Handler


class RosterServer(ThreadingHTTPServer):
    def __init__(self, config):
        engine = SimpleNamespace(config=config, lock=threading.RLock(),
                                 write_audit=lambda event: audit(config['audit_log'], event))
        roster = RosterStore(engine)
        roster.snapshot()
        self.tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        self.tls.minimum_version = ssl.TLSVersion.TLSv1_2
        self.tls.load_cert_chain(config['cert'], config['key'])
        self.tls.load_verify_locations(config['ca'])
        self.tls.verify_mode = ssl.CERT_REQUIRED
        super().__init__((config['listen_ip'], config['port']), make_handler(roster))

    def get_request(self):
        sock, address = super().get_request()
        sock.settimeout(10)
        # Negotiate mTLS in the worker so one slow client cannot block the listener.
        return self.tls.wrap_socket(sock, server_side=True, do_handshake_on_connect=False), address

    def finish_request(self, request, client_address):
        try:
            request.do_handshake()
        except OSError:
            return
        super().finish_request(request, client_address)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', required=True)
    with open(parser.parse_args().config, encoding='utf-8') as source:
        config = json.load(source)
    with RosterServer(config) as server:
        server.serve_forever()


if __name__ == '__main__':
    main()
