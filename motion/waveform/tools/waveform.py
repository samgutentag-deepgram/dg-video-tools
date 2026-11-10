#!/usr/bin/env python3
"""Analyze audio for dg-waveform, and render the waveform as an alpha video.

    # the data file a website or template reads: whole-file shape, loudness and spectrum per frame
    python3 motion/waveform/tools/waveform.py peaks talk.mp3 -o talk.json

    # an alpha MOV of the waveform playing that audio, for Resolve
    python3 motion/waveform/tools/waveform.py render talk.mp3 --material copper --style progress
    python3 motion/waveform/tools/waveform.py render talk.mp3 --style spectrum --panel none \
        --set bars=24 --set align=bottom
    python3 motion/waveform/tools/waveform.py render talk.mp3 --preset card --captions

render copies the audio and its data into the template's media/ folder, then runs
motion/templates/tools/render.py extra/waveform. Output lands in motion/renders/templates/extra/.

Only numpy and ffmpeg.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
MOTION = HERE.parent.parent
TEMPLATE = MOTION / 'templates' / 'extra' / 'waveform'
CAPTIONS = MOTION / 'templates' / 'extra' / 'waveform-captions'
TRANSCRIPT = HERE / 'transcript.py'

# Looks measured from the official Speak video, the same ones as the lab's preset buttons.
# They set template variables; --material, --panel and --set still win over them.
PRESETS = {
    # the outline glass glyph at the start of each chapter: bars that touch, thin rim
    'glyph': {'material': 'glass-outline', 'panel': 'none', 'bars': 21, 'gap': 0.04, 'radius': 0.16,
              'min_height': 0.3, 'shadow': 0, 'unplayed': 'auto', 'playhead': 0, 'align': 'center'},
    # the voice agent card: small white pills with a thin playhead
    'card': {'material': 'flat', 'panel': 'none', 'bars': 48, 'gap': 0.46, 'radius': 0.5,
             'min_height': 0.18, 'shadow': 0, 'unplayed': 'same', 'playhead': 1, 'align': 'center'},
}
RENDER = MOTION / 'templates' / 'tools' / 'render.py'
SR = 16000


def decode(path):
    try:
        raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', str(SR),
                                       '-f', 'f32le', '-'])
    except subprocess.CalledProcessError as e:
        sys.exit(f'ffmpeg could not read {path}: {e}')
    x = np.frombuffer(raw, np.float32)
    if not len(x):
        sys.exit(f'no audio in {path}')
    return x


def smooth(a, attack, release):
    """Per-frame attack/release, the same follower the browser uses for live input."""
    out = np.empty_like(a)
    p = 0.0
    for i, v in enumerate(a):
        p += (v - p) * (attack if v > p else release)
        out[i] = p
    return out


def analyze(path, rate=30, bands=32, overview=1000, lo=90.0, hi=7000.0, attack=0.6, release=0.25):
    x = decode(path)
    dur = len(x) / SR
    hop = SR / rate
    n = int(np.ceil(len(x) / hop))

    # loudness per frame: RMS over a window twice the hop, so it doesn't flicker
    win = int(hop * 2)
    pad = np.pad(x, (win // 2, win))
    levels = np.array([np.sqrt(np.mean(pad[int(i * hop):int(i * hop) + win] ** 2)) for i in range(n)])

    # whole-file shape: RMS per 10 ms, max-pooled to `overview` points
    w10 = SR // 100
    fine = np.sqrt(np.mean(x[:len(x) // w10 * w10].reshape(-1, w10) ** 2, axis=1)) if len(x) >= w10 else levels
    m = min(overview, len(fine))
    edges = np.linspace(0, len(fine), m + 1).astype(int)
    # mean, not max: max-pooling speech flattens it into a wall of equal bars
    ov = np.array([fine[a:max(a + 1, b)].mean() for a, b in zip(edges[:-1], edges[1:])])

    # spectrum per frame: log-spaced bands, dB mapped from 60 dB below the loudest band to 0..1
    nfft = 2048
    window = np.hanning(nfft)
    freqs = np.fft.rfftfreq(nfft, 1 / SR)
    cuts = lo * (hi / lo) ** (np.arange(bands + 1) / bands)
    idx = [(np.searchsorted(freqs, a), max(np.searchsorted(freqs, a) + 1, np.searchsorted(freqs, b)))
           for a, b in zip(cuts[:-1], cuts[1:])]
    padf = np.pad(x, (nfft // 2, nfft))
    spec = np.zeros((n, bands))
    for i in range(n):
        s = int(i * hop)
        mag = np.abs(np.fft.rfft(padf[s:s + nfft] * window))
        spec[i] = [mag[a:b].max() for a, b in idx]
    db = 20 * np.log10(np.maximum(spec, 1e-9))
    top = np.percentile(db, 99.5)
    spec = np.clip((db - (top - 60)) / 60, 0, 1)

    peak = max(ov.max(), 1e-9)
    levels = smooth(np.clip(levels / peak, 0, 1), attack, release)
    for b in range(bands):
        spec[:, b] = smooth(spec[:, b], attack, release)

    q = lambda a: [int(round(v * 255)) for v in np.clip(a, 0, 1)]
    return {
        'version': 1, 'source': Path(path).name, 'duration': round(dur, 4), 'rate': rate, 'scale': 255,
        'overview': q(ov / peak), 'levels': q(levels), 'bands': [q(row) for row in spec],
    }


def cmd_peaks(a):
    data = analyze(a.audio, rate=a.rate, bands=a.bands)
    out = Path(a.output) if a.output else Path(a.audio).with_suffix('.json')
    out.write_text(json.dumps(data, separators=(',', ':')))
    print(f'wrote {out}: {data["duration"]} s, {len(data["levels"])} frames, {len(data["bands"][0])} bands, '
          f'{out.stat().st_size // 1024} KB')


def cmd_render(a):
    src = Path(a.audio)
    if not src.exists():
        sys.exit(f'no such file: {src}')
    template = CAPTIONS if a.captions else TEMPLATE
    media = template / 'media'
    media.mkdir(exist_ok=True)
    audio_dst = media / src.name
    if src.resolve() != audio_dst.resolve():
        shutil.copyfile(src, audio_dst)
    data = analyze(src, rate=a.rate)
    data_dst = media / (src.stem + '.json')
    data_dst.write_text(json.dumps(data, separators=(',', ':')))

    v = dict(PRESETS[a.preset]) if a.preset else {}
    v.update({'data': f'media/{data_dst.name}', 'audio': '' if a.silent else f'media/{audio_dst.name}', 'style': a.style})
    if a.material or 'material' not in v:
        v['material'] = a.material or 'glass'
    if a.panel or 'panel' not in v:
        v['panel'] = a.panel or 'frost'

    if a.captions:
        words = Path(a.words) if a.words else src.with_suffix('.transcript.json')
        if not words.exists():
            cmd = [sys.executable, str(TRANSCRIPT), str(src), '-o', str(words)]
            for k in a.keyterm or []:
                cmd += ['--keyterm', k]
            print('transcribing', src.name, flush=True)
            if subprocess.call(cmd) != 0:
                sys.exit('transcript failed; pass --words with an existing transcript JSON')
        words_dst = media / (src.stem + '.transcript.json')
        if words.resolve() != words_dst.resolve():
            shutil.copyfile(words, words_dst)
        v['words'] = f'media/{words_dst.name}'

    for kv in a.set or []:
        if '=' not in kv:
            sys.exit(f'--set wants key=value, got {kv}')
        k, val = kv.split('=', 1)
        try:
            val = json.loads(val)
        except json.JSONDecodeError:
            pass
        v[k] = val
    kind = 'captions' if a.captions else 'waveform'
    name = a.name or f'{kind}-{src.stem}-{a.preset or a.style}-{v["material"]}'
    target = f'extra/{template.name}'
    if a.vertical:
        if a.captions:
            sys.exit('captions are 16:9 only for now')
        target += '/vertical.html'
    cmd = [sys.executable, str(RENDER), target, '--vars', json.dumps(v), '--name', name]
    print('rendering', target, 'as', name, flush=True)
    sys.exit(subprocess.call(cmd))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('peaks', help='write the waveform data JSON for an audio file')
    p.add_argument('audio')
    p.add_argument('-o', '--output')
    p.add_argument('--rate', type=int, default=30, help='frames per second of levels and bands')
    p.add_argument('--bands', type=int, default=32)
    p.set_defaults(fn=cmd_peaks)

    r = sub.add_parser('render', help='render the waveform for an audio file as an alpha MOV')
    r.add_argument('audio')
    r.add_argument('--preset', choices=sorted(PRESETS), help='glyph (Speak glass outline) or card (voice agent dots)')
    r.add_argument('--material', help='glass glass-outline flat paper clay stone dark-stone bakelite vinyl copper aluminum')
    r.add_argument('--style', default='progress', help='progress, scroll, spectrum, level')
    r.add_argument('--panel', help='frost (default) or none; glass blur needs footage behind it')
    r.add_argument('--captions', action='store_true', help='add Deepgram captions under the waveform (extra/waveform-captions)')
    r.add_argument('--words', help='captions: an existing transcript JSON; default <audio>.transcript.json, fetched if missing')
    r.add_argument('--keyterm', action='append', help='captions: a term to spell right, e.g. Deepgram (repeatable)')
    r.add_argument('--set', action='append', help='any other template variable, key=value (repeatable)')
    r.add_argument('--silent', action='store_true', help='leave the audio out of the MOV')
    r.add_argument('--vertical', action='store_true', help='9:16 composition')
    r.add_argument('--rate', type=int, default=30)
    r.add_argument('--name', help='output name')
    r.set_defaults(fn=cmd_render)
    a = ap.parse_args()
    a.fn(a)


if __name__ == '__main__':
    main()
