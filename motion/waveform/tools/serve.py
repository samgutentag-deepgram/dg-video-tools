#!/usr/bin/env python3
"""Serve motion/ for the waveform lab with caching off, so edits show on reload.

    python3 motion/waveform/tools/serve.py   ->  http://localhost:8790/waveform/demo.html
"""
import functools
import http.server
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    port = 8790
    print(f'http://localhost:{port}/waveform/demo.html')
    http.server.ThreadingHTTPServer(('', port), functools.partial(NoCache, directory=str(ROOT))).serve_forever()
