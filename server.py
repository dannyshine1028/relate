"""Serve the read-only ReleaseTrace dashboard over loopback."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess

from releasetrace import ROOT, STORE, compare_candidates, seed_store


class Dashboard(SimpleHTTPRequestHandler):
    def __init__(self, *args, store, **kwargs):
        self.store = store
        super().__init__(*args, directory=str(ROOT / 'web'), **kwargs)

    def do_GET(self):
        if self.path != '/api/comparison':
            return super().do_GET()
        try:
            body = {'candidates': compare_candidates(self.store)}
            status = 200
        except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
            self.log_error('Relate query failed: %s', exc)
            body = {'error': 'Could not read the Relate store. Check the server log and setup steps.'}
            status = 503

        payload = json.dumps(body).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(payload)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--store', type=Path, default=STORE)
    parser.add_argument('--port', type=int, default=8091)
    parser.add_argument('--seed', action='store_true', help='Create an empty-target store, then exit.')
    args = parser.parse_args()
    if args.seed:
        try:
            seed_store(args.store)
        except (OSError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            parser.exit(1, f'Could not create store: {exc}\n')
        print(f'Created {args.store}')
        return

    handler = partial(Dashboard, store=args.store.resolve())
    with ThreadingHTTPServer(('127.0.0.1', args.port), handler) as server:
        print(f'ReleaseTrace is available at http://127.0.0.1:{server.server_port}/', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == '__main__':
    main()
