#!/usr/bin/env python3
"""Serve motion/ for the waveform lab with caching off, so edits show on reload, and with
byte ranges, so audio and video can seek (Chrome won't seek media without them).

    python3 motion/waveform/tools/serve.py   ->  http://localhost:8790/waveform/visualizer.html
"""
import functools
import http.server
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header('Cache-Control', 'no-store')
        super().end_headers()

    def send_head(self):
        m = re.fullmatch(r'bytes=(\d*)-(\d*)', self.headers.get('Range', '').strip())
        path = self.translate_path(self.path)
        if not m or not os.path.isfile(path):
            return super().send_head()
        size = os.path.getsize(path)
        a, b = m.groups()
        if a == '':
            start, end = max(0, size - int(b or 0)), size - 1
        else:
            start, end = int(a), min(size - 1, int(b) if b else size - 1)
        if start >= size or start > end:
            self.send_response(416)
            self.send_header('Content-Range', f'bytes */{size}')
            self.end_headers()
            return None
        f = open(path, 'rb')
        f.seek(start)
        self.send_response(206)
        self.send_header('Content-Type', self.guess_type(path))
        self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Content-Length', str(end - start + 1))
        self.send_header('Accept-Ranges', 'bytes')
        self.end_headers()
        self._left = end - start + 1
        return f

    def copyfile(self, src, dst):
        left = getattr(self, '_left', None)
        if left is None:
            return super().copyfile(src, dst)
        while left > 0:
            chunk = src.read(min(64 * 1024, left))
            if not chunk:
                break
            dst.write(chunk)
            left -= len(chunk)
        self._left = None

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    port = 8790
    print(f'http://localhost:{port}/waveform/visualizer.html')
    http.server.ThreadingHTTPServer(('', port), functools.partial(NoCache, directory=str(ROOT))).serve_forever()
