"""Ingest a folder of recordings: inventory, transcripts, a contact sheet, and a first
guess at which clip covers which section.

Writes into <work>/:
  clips.json      every clip: size, rate, mic track, transcript with word times
  clips.md        the same, readable: what Claude and you review before assembling
  sheet.png       one row per clip, three frames each, labeled with the clip id
  takes.toml      draft assignments: clip, section, angle, in, out. Edit, then assemble
"""
import difflib
import hashlib
import json
import pathlib
import re
import subprocess
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

from . import paths, shotlist
from .config import BRAND_DIR, deepgram_key
from .media import VIDEO_EXTS, probe, run

LISTEN = 'https://api.deepgram.com/v1/listen?model=nova-3&smart_format=true&punctuate=true&utterances=true'
MIN_SECONDS = 2.0


def _tokens(text):
  return re.findall(r"[a-z0-9']+", text.lower().replace('’', "'"))


def audio_tracks(path):
  out = run(['ffprobe', '-v', 'error', '-select_streams', 'a', '-show_entries', 'stream=index',
             '-of', 'csv=p=0', str(path)]).stdout.split()
  return len(out)


def loudest_track(path, count):
  """OBS writes several audio tracks; the mic is usually the loudest one."""
  best, best_db = 0, -999.0
  for track in range(count):
    result = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-t', '90', '-i', str(path),
                             '-map', f'0:a:{track}', '-af', 'volumedetect', '-f', 'null', '-'],
                            capture_output=True, text=True)
    match = re.search(r'mean_volume: (-?[\d.]+) dB', result.stderr)
    if match and float(match.group(1)) > best_db:
      best, best_db = track, float(match.group(1))
  return best, best_db


def transcribe(path, track, key, cache, keyterms=()):
  """Nova-3 with keyterm prompting, so product names come back spelled right."""
  cache.mkdir(parents=True, exist_ok=True)
  terms = '|'.join(sorted(keyterms))
  digest = hashlib.sha1(f'{path}|{path.stat().st_size}|{path.stat().st_mtime}|{track}|{terms}'.encode()).hexdigest()[:16]
  out = cache / f'{digest}.json'
  if out.is_file():
    return json.loads(out.read_text())
  audio = cache / f'{digest}.flac'
  run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', str(path), '-map', f'0:a:{track}',
       '-ac', '1', '-ar', '16000', '-c:a', 'flac', str(audio)])
  url = LISTEN + ''.join(f'&keyterm={urllib.parse.quote(t)}' for t in sorted(keyterms))
  request = urllib.request.Request(url, data=audio.read_bytes(), method='POST',
                                   headers={'Authorization': f'Token {key}', 'Content-Type': 'audio/flac'})
  try:
    with urllib.request.urlopen(request, timeout=300) as response:
      data = json.loads(response.read())
  except urllib.error.HTTPError as error:
    raise RuntimeError(f'Deepgram {error.code} for {path.name}: {error.read().decode(errors="replace")[:300]}') from error
  audio.unlink(missing_ok=True)
  alt = data['results']['channels'][0]['alternatives'][0]
  result = {
    'text': alt.get('transcript', ''),
    'words': [{'w': w.get('punctuated_word', w['word']), 'start': w['start'], 'end': w['end']}
              for w in alt.get('words', [])],
  }
  out.write_text(json.dumps(result))
  return result


def _frames(path, duration, work, clip_id, count=3):
  frames = []
  for index in range(count):
    at = max(0.2, duration * (index + 1) / (count + 1))
    out = work / 'frames' / f'{clip_id}_{index}.jpg'
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.is_file():
      run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-ss', f'{at:.2f}', '-i', str(path),
           '-frames:v', '1', '-vf', 'scale=480:-2', str(out)])
    frames.append(out)
  return frames


def content_box(frame_path, threshold=50):
  """Where the picture sits when a recording is inset on a colorful desktop wallpaper:
  the low-saturation box around the center, as fractions, pulled in 1% for rounded
  corners. None when the picture already fills the frame."""
  image = Image.open(frame_path).convert('RGB')
  width, height = image.size
  px = image.load()

  def span(values):
    inside = [n for n, v in enumerate(values) if v < threshold]
    return (inside[0], inside[-1]) if inside else (0, len(values) - 1)

  sat = lambda p: max(p) - min(p)
  ys = [span([sat(px[x, y]) for y in range(height)]) for x in (width // 3, width // 2)]
  xs = [span([sat(px[x, y]) for x in range(width)]) for y in (height // 3, height // 2)]
  x0, x1 = max(a for a, _ in xs) / width, min(b for _, b in xs) / width
  y0, y1 = max(a for a, _ in ys) / height, min(b for _, b in ys) / height
  if x0 < 0.015 and y0 < 0.015 and x1 > 0.985 and y1 > 0.985:
    return None
  if x1 - x0 < 0.5 or y1 - y0 < 0.5:
    return None   # not a clean inset; leave it to review
  return [round(x0 + 0.01, 3), round(y0 + 0.012, 3), round(x1 - 0.01, 3), round(y1 - 0.012, 3)]


def contact_sheet(clips, out_path):
  font = ImageFont.truetype(str(BRAND_DIR / 'fonts' / 'AzeretMono-Medium.ttf'), 18)
  rows = []
  for clip in clips:
    images = [Image.open(f).convert('RGB') for f in clip['frames']]
    width = sum(i.width for i in images) + 280
    height = max(i.height for i in images)
    row = Image.new('RGB', (width, height), (29, 29, 29))
    draw = ImageDraw.Draw(row)
    draw.text((14, 14), clip['id'], font=ImageFont.truetype(str(BRAND_DIR / 'fonts' / 'AzeretMono-Bold.ttf'), 34), fill=(224, 66, 255))
    lines = [f'{clip["duration"]:.0f}s', f'{clip["width"]}x{clip["height"]}', clip['name'][:22], clip['name'][22:44]]
    for n, line in enumerate(lines):
      draw.text((14, 70 + n * 26), line, font=font, fill=(196, 196, 196))
    x = 280
    for image in images:
      row.paste(image, (x, 0))
      x += image.width
    rows.append(row)
  sheet = Image.new('RGB', (max(r.width for r in rows), sum(r.height + 6 for r in rows)), (12, 12, 12))
  y = 0
  for row in rows:
    sheet.paste(row, (0, y))
    y += row.height + 6
  sheet.save(out_path)


def match_sections(beats, words, min_coverage=0.25):
  """Where in this clip each section is spoken. Returns {beat_id: (coverage, start, end)}.

  The script's words are aligned to the transcript; matched words are grouped into runs,
  and the densest run is the section. With several takes of one section in a clip, the
  later of two similar runs wins, since the last take is usually the keeper.
  """
  spoken = [_tokens(w['w']) for w in words]
  flat, owner = [], []
  for index, tokens in enumerate(spoken):
    for token in tokens:
      flat.append(token)
      owner.append(index)
  found = {}
  for beat in beats:
    target = _tokens(' '.join(p['text'] for p in beat['part'] if p['type'] == 'say'))
    if len(target) < 4 or not flat:
      continue
    matcher = difflib.SequenceMatcher(None, target, flat, autojunk=False)
    hits = [b + k for _, b, size in matcher.get_matching_blocks() if size >= 2 for k in range(size)]
    if not hits:
      continue
    runs, current = [], [hits[0]]
    for hit in hits[1:]:
      if hit - current[-1] <= 25:
        current.append(hit)
      else:
        runs.append(current)
        current = [hit]
    runs.append(current)
    best = max(runs, key=len)
    for run_ in reversed(runs):
      if len(run_) >= 0.85 * len(best):
        best = run_
        break
    coverage = len(best) / len(target)
    if coverage >= min_coverage:
      a, z = owner[best[0]], owner[best[-1]]
      found[beat['id']] = (round(coverage, 3), *pause_bounds(words, a, z))
  return found


PAUSE_PAD = 1.0   # at most this much of a pause is kept on each side of a section


def pause_bounds(words, first, last):
  """In and out for words[first..last], cut in the middle of the pause around them so the
  cut lands in silence, not on a word. Two sections read back to back share the cut point."""
  start, end = words[first]['start'], words[last]['end']
  before = words[first - 1]['end'] if first > 0 else max(0.0, start - 2 * PAUSE_PAD)
  after = words[last + 1]['start'] if last + 1 < len(words) else end + 2 * PAUSE_PAD
  cut_in = max(start - PAUSE_PAD, (before + start) / 2)
  cut_out = min(end + PAUSE_PAD, (end + after) / 2)
  return round(max(0.0, cut_in), 3), round(cut_out, 3)


def bring_in_recordings(folder, move=False):
  """Replace each link in `folder` with the recording it points at, so the project holds its own
  footage (storage layout plan). Copies by default and leaves the original where it was: on the
  same APFS disk the copy is a clone, instant and free of extra space. `move=True` moves it
  instead (dgvt migrate, for projects that already own their footage). Returns [(from, to)]."""
  import shutil
  import subprocess
  done = []
  for link in sorted(pathlib.Path(folder).iterdir()):
    if not link.is_symlink() or link.suffix.lower() not in VIDEO_EXTS:
      continue
    target = link.resolve()
    if not target.is_file():
      raise SystemExit(f'{link} points at {target}, which is missing. Fix the link, then ingest again.')
    link.unlink()
    if move:
      try:
        target.rename(link)
        done.append((target, link))
        continue
      except OSError:
        pass  # another disk: copy, check, then remove the original below
    if subprocess.run(['cp', '-c', str(target), str(link)], capture_output=True).returncode != 0:
      shutil.copy2(target, link)
    if link.stat().st_size != target.stat().st_size:
      link.unlink()
      link.symlink_to(target)
      raise SystemExit(f'Copying {target} into the project came out the wrong size. The link is back; nothing was removed.')
    if move:
      target.unlink()
    done.append((target, link))
  return done


def ingest(folder, data, work, env_files=()):
  folder = pathlib.Path(folder).expanduser().resolve()
  work = pathlib.Path(work)
  work.mkdir(parents=True, exist_ok=True)
  key = deepgram_key(env_files)
  recordings = sorted(p for p in folder.rglob('*') if p.suffix.lower() in VIDEO_EXTS and not p.name.startswith('.'))
  clips = []
  for number, path in enumerate(recordings, start=1):
    info = probe(path)
    if info['duration'] < MIN_SECONDS or not info['video']:
      print(f'  skip {path.name}: {info["duration"]:.1f}s')
      continue
    clip = {'id': f'c{number:02d}', 'name': path.name, 'path': str(path), 'duration': round(info['duration'], 2),
            'width': info['video']['width'], 'height': info['video']['height'],
            'fps': round(info['video']['fps'], 3), 'mic_track': None, 'mic_db': None,
            'text': '', 'words': []}
    tracks = audio_tracks(path)
    if tracks:
      clip['mic_track'], clip['mic_db'] = loudest_track(path, tracks)
      transcript = transcribe(path, clip['mic_track'], key, work / '.cache' / 'listen',
                              keyterms=data['video'].get('keyterms', []))
      clip['text'], clip['words'] = transcript['text'], transcript['words']
    clip['frames'] = [str(f) for f in _frames(path, info['duration'], work, clip['id'])]
    clip['content'] = content_box(clip['frames'][1])
    clip['matches'] = match_sections(data['beat'], clip['words'])
    clips.append(clip)
    best = max(clip['matches'].items(), key=lambda kv: kv[1][0], default=None)
    hint = f'{best[0]} {best[1][0]:.0%}' if best else 'no script match'
    print(f'  {clip["id"]}  {clip["duration"]:6.1f}s  {clip["width"]}x{clip["height"]}  {hint:>16}  {path.name}')

  (work / 'clips.json').write_text(json.dumps(clips, indent=1))
  contact_sheet(clips, work / 'sheet.png')
  _write_clips_md(clips, data, work / 'clips.md')
  project = paths.of(data)
  takes = project.takes_file if work.resolve() == project.ingest.resolve() else work / 'takes.toml'
  takes.parent.mkdir(parents=True, exist_ok=True)
  if takes.exists():
    draft = takes.with_suffix('.draft.toml')
    draft.write_text(_draft_takes(clips, data))
    print(f'  {takes.name} exists and was kept; new draft at {draft}')
  else:
    takes.write_text(_draft_takes(clips, data))
  print(f'  {len(clips)} clips -> {work}')
  return clips


def _write_clips_md(clips, data, out):
  lines = ['# Clips', '', f'Shot list: {data["_path"]}', '', '## Sections', '']
  for beat in data['beat']:
    lines.append(f'- **{beat["id"]}** {beat["title"]} (primary {beat["primary"]}, ~{beat["est"]:.0f}s). {beat.get("cue", "")}')
  lines += ['', '## Clips', '']
  for clip in clips:
    matches = ', '.join(f'{b} {c:.0%} at {s:.1f}-{e:.1f}s' for b, (c, s, e) in
                        sorted(clip['matches'].items(), key=lambda kv: -kv[1][0])) or 'none'
    lines += [f'### {clip["id"]} · {clip["name"]}',
              f'{clip["duration"]:.1f}s, {clip["width"]}x{clip["height"]} at {clip["fps"]} fps, mic track {clip["mic_track"]} ({clip["mic_db"]} dB)'
              + (f', picture inset at {clip["content"]}' if clip.get('content') else ''),
              f'Script matches: {matches}',
              '', f'> {clip["text"][:900]}{" ..." if len(clip["text"]) > 900 else ""}', '']
  out.write_text('\n'.join(lines))


def _q(value):
  return json.dumps(value, ensure_ascii=False)


def _draft_takes(clips, data):
  """One [[take]] per section per angle where a clip matched the script; the rest is left
  for review. `angle` is a guess: a clip that reads a camera section is the face cam."""
  lines = ['# Takes: which clip covers which section. Drafted by `dgvt ingest`, then reviewed.',
           '# in/out are seconds into the clip. focus_x (0 left .. 1 right) places the 9:16 crop.',
           '# Set angle per clip in [clips]; a take inherits it unless it sets its own.', '', '[clips]']
  face = next((a for a, v in data['angles'].items() if v.get('audio')), 'face')
  camera_beats = {b['id'] for b in data['beat'] if b['primary'] == face}
  guesses = {}
  for clip in clips:
    reads_camera = any(b in camera_beats and c >= 0.5 for b, (c, _, _) in clip['matches'].items())
    guesses[clip['id']] = face if reads_camera else '?'
    box = f', content = {_q(clip["content"])}' if clip.get('content') else ''
    lines.append(f'{clip["id"]} = {{ angle = {_q(guesses[clip["id"]])}{box}, file = {_q(paths.of(data).rel(clip["path"]))} }}')
  lines.append('')
  for beat in data['beat']:
    candidates = [(clip['matches'][beat['id']], clip) for clip in clips if beat['id'] in clip['matches']]
    if not candidates:
      lines += [f'# {beat["id"]} {beat["title"]}: no clip reads this section. Assign one by hand.', '']
      continue
    (coverage, start, end), clip = max(candidates, key=lambda c: (c[0][0], c[1]['name']))
    lines += ['[[take]]', f'beat = {_q(beat["id"])}', f'clip = {_q(clip["id"])}',
              f'in = {start:.2f}', f'out = {end:.2f}', 'focus_x = 0.5',
              f'note = {_q(f"auto: {coverage:.0%} of the script words, best of {len(candidates)} clip(s)")}', '']
  return '\n'.join(lines)
