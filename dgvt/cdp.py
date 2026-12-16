"""Drive the Chrome already on this Mac over the Chrome DevTools Protocol, with nothing to install.

Chrome runs headless with a throwaway profile, so it never touches your own windows, tabs or
sign-ins. The DevTools socket is a WebSocket; the small client here speaks just enough of it
(RFC 6455: text frames, fragments, ping and close) that dgvt needs no websocket package.
"""
import base64
import json
import os
import pathlib
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request

CHROME_PATHS = (
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Google Chrome Canary.app/Contents/MacOS/Google Chrome Canary',
  '/Applications/Chromium.app/Contents/MacOS/Chromium',
)


class CDPError(RuntimeError):
  pass


def find_chrome():
  """DGVT_CHROME wins, then the usual app locations, then whatever is on PATH."""
  wanted = os.environ.get('DGVT_CHROME')
  if wanted:
    return wanted if pathlib.Path(wanted).is_file() else None
  for path in CHROME_PATHS:
    if pathlib.Path(path).is_file():
      return path
  for name in ('google-chrome', 'chromium', 'chrome'):
    found = shutil.which(name)
    if found:
      return found
  return None


# ---------------------------------------------------------------- websocket framing

def encode_frame(payload, opcode=0x1, mask=None):
  """One client frame. Clients must mask (RFC 6455 5.3)."""
  mask = mask if mask is not None else os.urandom(4)
  head = bytearray([0x80 | opcode])
  size = len(payload)
  if size < 126:
    head.append(0x80 | size)
  elif size < 1 << 16:
    head.append(0x80 | 126)
    head += struct.pack('>H', size)
  else:
    head.append(0x80 | 127)
    head += struct.pack('>Q', size)
  head += mask
  return bytes(head) + bytes(b ^ mask[i % 4] for i, b in enumerate(payload))


def read_frame(read):
  """(fin, opcode, payload) from a `read(n)` that returns exactly n bytes."""
  b0, b1 = read(2)
  size = b1 & 0x7F
  if size == 126:
    size = struct.unpack('>H', read(2))[0]
  elif size == 127:
    size = struct.unpack('>Q', read(8))[0]
  mask = read(4) if b1 & 0x80 else None
  data = read(size) if size else b''
  if mask:
    data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
  return bool(b0 & 0x80), b0 & 0x0F, data


class WebSocket:
  def __init__(self, url, timeout=60):
    parts = urllib.parse.urlparse(url)
    self.sock = socket.create_connection((parts.hostname, parts.port or 80), timeout=timeout)
    key = base64.b64encode(os.urandom(16)).decode()
    path = parts.path + (f'?{parts.query}' if parts.query else '')
    self.sock.sendall((f'GET {path} HTTP/1.1\r\nHost: {parts.hostname}:{parts.port}\r\n'
                       'Upgrade: websocket\r\nConnection: Upgrade\r\n'
                       f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
    head = b''
    while b'\r\n\r\n' not in head:
      chunk = self.sock.recv(1)
      if not chunk:
        raise CDPError('Chrome closed the DevTools socket during the handshake')
      head += chunk
    status = head.split(b'\r\n', 1)[0]
    if b' 101 ' not in status:
      raise CDPError(f'DevTools handshake refused: {status.decode(errors="replace")}')

  def _read(self, n):
    out = bytearray()
    while len(out) < n:
      chunk = self.sock.recv(min(n - len(out), 1 << 20))
      if not chunk:
        raise CDPError('Chrome closed the DevTools socket')
      out += chunk
    return bytes(out)

  def send(self, text):
    self.sock.sendall(encode_frame(text.encode()))

  def recv(self):
    parts = []
    while True:
      fin, opcode, data = read_frame(self._read)
      if opcode == 0x9:                      # ping
        self.sock.sendall(encode_frame(data, opcode=0xA))
        continue
      if opcode == 0x8:
        raise CDPError('Chrome closed the DevTools socket')
      if opcode in (0x1, 0x2, 0x0):
        parts.append(data)
        if fin:
          return b''.join(parts).decode()

  def close(self):
    try:
      self.sock.sendall(encode_frame(b'', opcode=0x8))
    except OSError:
      pass
    self.sock.close()


# ---------------------------------------------------------------- a Chrome page

class Page:
  """One headless Chrome tab. `send` waits for its reply; events seen meanwhile are kept."""

  def __init__(self, ws):
    self.ws = ws
    self.next_id = 0
    self.events = []

  def send(self, method, **params):
    self.next_id += 1
    mine = self.next_id
    self.ws.send(json.dumps({'id': mine, 'method': method, 'params': params}))
    while True:
      message = json.loads(self.ws.recv())
      if message.get('id') == mine:
        if 'error' in message:
          raise CDPError(f'{method}: {message["error"].get("message")}')
        return message.get('result', {})
      if 'method' in message:
        self.events.append(message)

  def wait_event(self, method, timeout=30):
    """Block until the named event arrives (or was already seen since the last call)."""
    end = time.monotonic() + timeout
    while True:
      for n, event in enumerate(self.events):
        if event['method'] == method:
          del self.events[:n + 1]
          return event.get('params', {})
      if time.monotonic() > end:
        raise CDPError(f'timed out waiting for {method}')
      self.ws.sock.settimeout(max(0.1, end - time.monotonic()))
      try:
        message = json.loads(self.ws.recv())
      except socket.timeout:
        continue
      finally:
        self.ws.sock.settimeout(60)
      if 'method' in message:
        self.events.append(message)

  def evaluate(self, expression, await_promise=False):
    result = self.send('Runtime.evaluate', expression=expression, returnByValue=True,
                       awaitPromise=await_promise)
    if 'exceptionDetails' in result:
      detail = result['exceptionDetails']
      text = detail.get('exception', {}).get('description') or detail.get('text')
      raise CDPError(f'page script failed: {text}')
    return result.get('result', {}).get('value')


class Chrome:
  """Headless Chrome with its own temporary profile. Use as a context manager."""

  def __init__(self, binary=None, extra_args=()):
    self.binary = binary or find_chrome()
    if not self.binary:
      raise SystemExit('No Chrome found. Install Google Chrome, or set DGVT_CHROME to a Chrome or '
                       'Chromium binary.')
    self.extra_args = list(extra_args)
    self.proc = None
    self.profile = None
    self.ws = None

  def __enter__(self):
    self.profile = tempfile.mkdtemp(prefix='dgvt-chrome-')
    args = [self.binary, '--headless=new', '--remote-debugging-port=0',
            f'--user-data-dir={self.profile}', '--no-first-run', '--no-default-browser-check',
            '--disable-extensions', '--hide-scrollbars', '--mute-audio', '--disable-gpu',
            '--force-color-profile=srgb', '--font-render-hinting=none',
            '--disable-background-timer-throttling', '--disable-renderer-backgrounding',
            *self.extra_args, 'about:blank']
    self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    port = self._port()
    targets = json.loads(urllib.request.urlopen(f'http://127.0.0.1:{port}/json/list', timeout=10).read())
    page = next((t for t in targets if t.get('type') == 'page'), None)
    if not page:
      raise CDPError('headless Chrome opened no page')
    self.ws = WebSocket(page['webSocketDebuggerUrl'])
    return Page(self.ws)

  def _port(self):
    """Chrome writes the port it picked to DevToolsActivePort in the profile."""
    marker = pathlib.Path(self.profile) / 'DevToolsActivePort'
    end = time.monotonic() + 20
    while time.monotonic() < end:
      if self.proc.poll() is not None:
        raise CDPError(f'Chrome exited at start (code {self.proc.returncode})')
      if marker.is_file():
        first = marker.read_text().split('\n', 1)[0].strip()
        if first.isdigit():
          return int(first)
      time.sleep(0.05)
    raise CDPError('Chrome did not open its DevTools port within 20 s')

  def __exit__(self, *exc):
    if self.ws:
      self.ws.close()
    if self.proc and self.proc.poll() is None:
      self.proc.terminate()
      try:
        self.proc.wait(timeout=5)
      except subprocess.TimeoutExpired:
        self.proc.kill()
    if self.profile:
      shutil.rmtree(self.profile, ignore_errors=True)
