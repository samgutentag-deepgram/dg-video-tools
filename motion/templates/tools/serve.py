#!/usr/bin/env python3
"""Serve the preview gallery to phones and tablets on the same network.

    python3 motion/templates/tools/serve.py            # port 8765
    python3 motion/templates/tools/serve.py --port 9000

Rebuilds the gallery, then serves motion/renders/templates/ on every interface and prints the
address to open on the phone. Anyone on the network can read it while it runs; Ctrl-C stops it.
"""
import argparse
import functools
import http.server
import socket
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent / 'renders' / 'templates'
# the templates themselves, for the cue block builder's live preview
LIVE = HERE.parent


def lan_ip():
    # the address the Mac uses to reach the network; no packet is sent
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(('10.255.255.255', 1))
            return s.getsockname()[0]
        except OSError:
            return '127.0.0.1'


class Handler(http.server.SimpleHTTPRequestHandler):
    """Adds byte ranges: Safari on iPhone will not play a video from a server without them.
    /live/... is the templates folder, so the gallery's builder can run a template live."""

    live = LIVE

    def translate_path(self, path):
        clean = path.split('?', 1)[0].split('#', 1)[0]
        if clean.startswith('/live/'):
            saved, self.directory = self.directory, str(self.live)
            try:
                return super().translate_path(path[len('/live'):])
            finally:
                self.directory = saved
        return super().translate_path(path)

    def send_head(self):
        rng = self.headers.get('Range', '')
        path = Path(self.translate_path(self.path))
        if not rng.startswith('bytes=') or not path.is_file():
            return super().send_head()
        size = path.stat().st_size
        first, _, last = rng[6:].split(',')[0].partition('-')
        try:
            start = int(first) if first else max(0, size - int(last))
            end = min(int(last), size - 1) if first and last else size - 1
        except ValueError:
            return super().send_head()
        if start >= size or start > end:
            self.send_response(416)
            self.send_header('Content-Range', f'bytes */{size}')
            self.end_headers()
            return None
        f = open(path, 'rb')
        f.seek(start)
        self.send_response(206)
        self.send_header('Content-Type', self.guess_type(str(path)))
        self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.send_header('Content-Length', str(end - start + 1))
        self.send_header('Accept-Ranges', 'bytes')
        self.end_headers()
        self._left = end - start + 1
        return f

    def copyfile(self, source, outputfile):
        left = getattr(self, '_left', None)
        if left is None:
            return super().copyfile(source, outputfile)
        while left > 0:
            chunk = source.read(min(65536, left))
            if not chunk:
                break
            try:
                outputfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError):
                break  # the player skipped ahead and dropped this request
            left -= len(chunk)
        self._left = None

    def log_message(self, *args):
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=8765)
    ap.add_argument('--live', default=str(LIVE), help='templates folder served at /live/ (default: this checkout)')
    args = ap.parse_args()
    subprocess.run([sys.executable, str(HERE / 'gallery.py')], check=True)
    Handler.live = Path(args.live).resolve()
    handler = functools.partial(Handler, directory=str(ROOT))
    # threaded, so a phone streaming one video does not block the next request
    with http.server.ThreadingHTTPServer(('0.0.0.0', args.port), handler) as server:
        print(f'Open on your phone: http://{lan_ip()}:{args.port}/   (Ctrl-C stops it)', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    main()
