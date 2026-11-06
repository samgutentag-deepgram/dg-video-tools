"""svt: script in, placeholder template in Resolve out, real takes swapped in later.

  svt plan    SCRIPT.md  [-o shotlist.toml]   draft a shot list from a script
  svt render  SHOTLIST   [--no-tts]           cards + scratch read -> one .mov per beat per angle
  svt build   SHOTLIST   [--version v1]       Resolve project, bins, 16x9 and 9x16 timelines
  svt conform SHOTLIST   --takes DIR          real takes in, trimmed, new timelines beside v1
  svt status  SHOTLIST   [--takes DIR]        which beats have real takes yet
"""
import argparse
import json
import pathlib
import re
import sys

from . import shotlist
from .config import load_brand
from .media import VIDEO_EXTS, probe, speech_bounds


def _project_name(data, override):
  return override or f'svt {data["video"]["id"]} {data["video"]["slug"]}'


def cmd_plan(args):
  text = shotlist.plan(args.script, video_id=args.id, out_dir=args.out,
                       opener=args.opener, closer=args.closer,
                       angles=args.angles.split(',') if args.angles else None)
  target = pathlib.Path(args.output or pathlib.Path(args.script).with_name('shotlist.toml'))
  if target.exists() and not args.force:
    raise SystemExit(f'{target} exists. Edit it, or pass --force to overwrite.')
  target.write_text(text)
  print(f'wrote {target}')


def cmd_render(args):
  from .render import render_all
  data = shotlist.load(args.shotlist)
  print(f'rendering {data["video"]["id"]} {data["video"]["title"]}')
  render_all(data, load_brand(), use_tts=not args.no_tts, env_files=args.env or [])


def _manifest(data):
  path = pathlib.Path(data['video']['out']) / 'manifest.json'
  if not path.is_file():
    raise SystemExit(f'No manifest at {path}. Run `svt render` first.')
  return json.loads(path.read_text())


def _bumpers(rb, media_pool, root, data):
  paths = [p for p in (data['bumpers']['opener'], data['bumpers']['closer']) if p]
  if not paths:
    return None, None
  clips = rb.import_into(media_pool, rb.folder(media_pool, root, 'Bumpers'), paths)
  def entry(path):
    return (clips[path], rb.clip_frames(clips[path])) if path else None
  return entry(data['bumpers']['opener']), entry(data['bumpers']['closer'])


def _placeholder_plan(rb, project, data):
  manifest = _manifest(data)
  media_pool = project.GetMediaPool()
  root = media_pool.GetRootFolder()
  holder = rb.folder(media_pool, root, 'Placeholders')
  letters = list(data['angles'])
  clips = {}
  for letter in letters:
    paths = [b['clips'][letter] for b in manifest['beats'] if letter in b['clips']]
    if paths:
      clips.update(rb.import_into(media_pool, rb.folder(media_pool, holder, f'{letter} {data["angles"][letter]["name"]}'), paths))
  opener, closer = _bumpers(rb, media_pool, root, data)
  beats = []
  for entry in manifest['beats']:
    beat_clips = {l: (clips[p], 0, rb.clip_frames(clips[p])) for l, p in entry['clips'].items()}
    beats.append(dict(entry, frames=rb.clip_frames(clips[entry['clips'][entry['primary']]]),
                      clips=beat_clips,
                      vertical_angle=rb.vertical_angle(data, entry, list(entry['clips']))))
  return {'opener': opener, 'closer': closer, 'beats': beats}


def cmd_build(args):
  from . import resolve_build as rb
  brand = load_brand()
  data = shotlist.load(args.shotlist)
  resolve = rb.connect()
  name = _project_name(data, args.project)
  if args.fresh:
    rb.delete_project(resolve, name)
  project, created = rb.open_project(resolve, name, brand)
  print(f'{"created" if created else "opened"} project "{name}"')
  plan = _placeholder_plan(rb, project, data)
  made, fps = rb.build_timelines(resolve, project, brand, data, plan, args.version, args.replace)
  for timeline, frames in made:
    print(f'  {timeline}: {float(frames / fps):.1f}s')


def find_takes(data, takes_dir):
  """Real takes whose file name starts with a beat's stem, e.g. 01_B03_S.mov or 01_B03_S take 4.mov.
  The newest file wins when there are several."""
  wanted = {shotlist.stem(data, b, l): (b['id'], l) for b in data['beat'] for l in b['angles']}
  found = {}
  for path in sorted(pathlib.Path(takes_dir).expanduser().rglob('*')):
    if path.suffix.lower() not in VIDEO_EXTS or path.name.startswith('.'):
      continue
    for stem, key in wanted.items():
      if re.match(rf'{re.escape(stem)}(?![A-Za-z0-9])', path.stem, re.I):
        if key not in found or path.stat().st_mtime > found[key].stat().st_mtime:
          found[key] = path
  return found


def cmd_status(args):
  data = shotlist.load(args.shotlist)
  found = find_takes(data, args.takes) if args.takes else {}
  for beat in data['beat']:
    marks = []
    for letter in beat['angles']:
      marks.append(f'{letter}:{"REAL" if (beat["id"], letter) in found else "----"}')
    print(f'  {beat["id"]}  {"  ".join(marks)}  {beat["title"]}')
  total = sum(len(b['angles']) for b in data['beat'])
  print(f'  {len(found)} of {total} clips recorded')


def cmd_conform(args):
  from . import resolve_build as rb
  brand = load_brand()
  data = shotlist.load(args.shotlist)
  found = find_takes(data, args.takes)
  if not found:
    raise SystemExit(f'No takes in {args.takes} match this shot list. Run `svt status` to see the names it wants.')
  resolve = rb.connect()
  name = _project_name(data, args.project)
  project, created = rb.open_project(resolve, name, brand)
  if created:
    print(f'  note: "{name}" did not exist, so there is no v1 placeholder timeline beside this one')
  plan = _placeholder_plan(rb, project, data)
  media_pool = project.GetMediaPool()
  takes_bin = rb.folder(media_pool, media_pool.GetRootFolder(), 'Takes')
  real = rb.import_into(media_pool, takes_bin, [str(p) for p in found.values()])
  fps = rb.fps_fraction(brand['formats']['landscape']['fps'])
  handle = brand['audio']['handle_seconds']

  for beat in plan['beats']:
    letters = [l for l in beat['clips'] if (beat['id'], l) in found]
    if not letters:
      continue
    lead = beat['audio_angle'] if beat['audio_angle'] in letters else letters[0]
    lead_path = found[(beat['id'], lead)]
    info = probe(lead_path)
    head, tail = (speech_bounds(lead_path, handle) if args.trim and info['audio'] else (0.0, info['duration']))
    src_in, src_out = rb.to_frames(head, fps), rb.to_frames(tail, fps)
    beat['frames'] = src_out - src_in
    beat['cues'] = []
    for letter in letters:
      clip = real[str(found[(beat['id'], letter)])]
      beat['clips'][letter] = (clip, src_in, min(src_out, rb.clip_frames(clip)))
      clip.SetClipColor('Green')
    # real footage beats a placeholder: if the planned primary or audio angle was not
    # recorded, the recorded one takes its place, so the cut never shows a card or plays
    # the scratch read over a real take
    if beat['primary'] not in letters:
      beat['primary'] = lead
    if beat['audio_angle'] not in letters and info['audio']:
      beat['audio_angle'] = lead
    beat['vertical_angle'] = rb.vertical_angle(data, beat, letters) or beat['vertical_angle']
    print(f'  {beat["id"]}  {", ".join(letters)} real  {head:5.2f}s -> {tail:6.2f}s  ({tail - head:.1f}s)')

  made, fps = rb.build_timelines(resolve, project, brand, data, plan, args.version, args.replace)
  for timeline, frames in made:
    print(f'  {timeline}: {float(frames / fps):.1f}s')


def main(argv=None):
  parser = argparse.ArgumentParser(prog='svt', description=__doc__,
                                   formatter_class=argparse.RawDescriptionHelpFormatter)
  sub = parser.add_subparsers(dest='command', required=True)

  p = sub.add_parser('plan', help='draft a shot list from a script.md')
  p.add_argument('script')
  p.add_argument('-o', '--output')
  p.add_argument('--id', help='video id, default: the NN prefix of the script folder')
  p.add_argument('--out', help='where placeholders go, default: placeholders/ next to the script')
  p.add_argument('--opener')
  p.add_argument('--closer')
  p.add_argument('--angles', help='comma list of angle letters, default A,S,W')
  p.add_argument('--force', action='store_true')
  p.set_defaults(func=cmd_plan)

  p = sub.add_parser('render', help='render placeholder clips and the scratch read')
  p.add_argument('shotlist')
  p.add_argument('--no-tts', action='store_true', help='silent placeholders at the script timings')
  p.add_argument('--env', action='append', help='extra .env file to look for DEEPGRAM_API_KEY in')
  p.set_defaults(func=cmd_render)

  for command, func, default in (('build', cmd_build, 'v1'), ('conform', cmd_conform, 'v2-conformed')):
    p = sub.add_parser(command)
    p.add_argument('shotlist')
    p.add_argument('--project', help='Resolve project name, default: "svt <id> <slug>"')
    p.add_argument('--version', default=default, help=f'timeline name suffix, default {default}')
    p.add_argument('--replace', action='store_true', help='replace timelines with the same name')
    if command == 'build':
      p.add_argument('--fresh', action='store_true',
                     help='delete this video\'s svt project first and build it again from scratch')
    if command == 'conform':
      p.add_argument('--takes', required=True, help='folder of real takes named by stem')
      p.add_argument('--no-trim', dest='trim', action='store_false', help='keep the full take, no silence trim')
    p.set_defaults(func=func)

  p = sub.add_parser('status', help='which beats have real takes')
  p.add_argument('shotlist')
  p.add_argument('--takes')
  p.set_defaults(func=cmd_status)

  args = parser.parse_args(argv)
  try:
    args.func(args)
  except RuntimeError as error:
    sys.exit(f'error: {error}')
