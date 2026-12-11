#!/usr/bin/env python3
"""Fetch a Deepgram transcript with word timings, for dg-transcript and the captions template.

    # writes talk.transcript.json next to the audio: {source, duration, text, words: [{w, start, end}]}
    python3 motion/waveform/tools/transcript.py talk.mp3
    python3 motion/waveform/tools/transcript.py talk.mp3 -o out.json --keyterm Deepgram --keyterm Flux

Nova-3 with smart_format, through dgvt's ingest.transcribe, so the request, the keyterm prompting
and the cache (motion/waveform/.cache/listen) are the same ones the video pipeline uses.
DEEPGRAM_API_KEY comes from the environment or dg-video-tools/.env.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))

from dgvt.config import deepgram_key  # noqa: E402
from dgvt.ingest import transcribe  # noqa: E402

CACHE = HERE.parent / '.cache' / 'listen'


def duration(path):
    out = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                         capture_output=True, text=True).stdout.strip()
    try:
        return round(float(out), 4)
    except ValueError:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('audio')
    ap.add_argument('-o', '--output', help='default: <audio stem>.transcript.json next to the audio')
    ap.add_argument('--keyterm', action='append', default=[], help='a word to spell right (repeatable)')
    ap.add_argument('--track', type=int, default=0, help='audio track, for multi-track recordings')
    a = ap.parse_args()

    src = Path(a.audio).resolve()
    if not src.is_file():
        sys.exit(f'no such file: {src}')
    try:
        result = transcribe(src, a.track, deepgram_key(), CACHE, keyterms=a.keyterm)
    except RuntimeError as e:
        sys.exit(str(e))
    words = [{'w': w['w'], 'start': round(w['start'], 3), 'end': round(w['end'], 3)} for w in result['words']]
    data = {'version': 1, 'source': src.name, 'duration': duration(src), 'text': result['text'], 'words': words}
    out = Path(a.output) if a.output else src.with_name(src.stem + '.transcript.json')
    out.write_text(json.dumps(data, indent=1))
    print(f'wrote {out}: {len(data["words"])} words, {data["duration"]} s')


if __name__ == '__main__':
    main()
