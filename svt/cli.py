"""svt: script in, placeholder template in Resolve out, real takes swapped in later.

  svt new      ID [--repo PATH | --think]        start ~/VideoContent/projects/ID: project.toml, git, .gitignore
  svt plan     SCRIPT.md  [-o shotlist.toml]     draft a shot list from a script
  svt render   SHOTLIST   [--no-tts]             cards + scratch read -> one .mov per section per angle
  svt build    SHOTLIST   [--fresh]              Resolve project, bins, 16x9 and 9x16 placeholder timelines
  svt ingest   SHOTLIST   --clips DIR            transcribe recordings, contact sheet, draft takes.toml
  svt assemble SHOTLIST   [--takes-file T] [--takes DIR]
                                                 real takes in, new 16x9 and 9x16 timelines beside v1
  svt shorts   SHOTLIST   [--only ID]            9:16 shorts from shorts.toml: pieces, captions, headline
  svt site                                      save deepgram.com's headline font and paper shapes into brand/site
  svt collage  SHOTLIST   [--sections B05]       word-board B-roll (glass, paper, site shapes) for sections with no footage
  svt sheet    SHOTLIST                       print-ready shoot sheet, organized by pass
  svt transcript SHOTLIST [--shorts]          the cut as text, to read for flow
  svt status   SHOTLIST   [--takes-file T] [--takes DIR]
                                                 which sections have real takes yet
  svt doctor                                     is everything this needs reachable
"""
import argparse
import json
import pathlib
import shutil
import sys

from . import shotlist
from .config import load_brand


def _project_name(data, override):
  return override or f'svt {data["video"]["id"]} {data["video"]["slug"]}'


def _manifest(data):
  path = pathlib.Path(data['video']['out']) / 'manifest.json'
  if not path.is_file():
    raise SystemExit(f'No manifest at {path}. Run `svt render` first.')
  return json.loads(path.read_text())


def _default_takes_file(data):
  path = pathlib.Path(data['video']['out']).parent / 'ingest' / 'takes.toml'
  return path if path.is_file() else None


def _gather_takes(data, args):
  from .assemble import find_named_takes, load_takes_file
  takes = {}
  takes_file = args.takes_file or _default_takes_file(data)
  if takes_file:
    takes.update(load_takes_file(takes_file, data))
  if args.takes:
    takes.update(find_named_takes(data, args.takes))
  return takes, takes_file


def cmd_new(args):
  from .new import create
  ask = None
  if not args.repo and not args.think and sys.stdin.isatty():
    from .new import _ask_source as ask
  create(args.id, repo=args.repo, think=args.think, title=args.title, north_star=args.north_star,
         archetype_long=args.long, archetype_shorts=args.shorts, asana_task=args.asana or '',
         root=args.root, ask=ask)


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


def _open(args, data, brand):
  from . import resolve_build as rb
  resolve = rb.connect()
  name = _project_name(data, args.project)
  if getattr(args, 'fresh', False):
    rb.delete_project(resolve, name)
  project, created = rb.open_project(resolve, name, brand)
  print(f'{"created" if created else "opened"} project "{name}"')
  return rb, resolve, project


def _music_16x9(rb, project, brand, data, plan, fps, wanted):
  from . import music
  wanted = wanted or data['video'].get('music', 'default')
  if wanted == 'none' or 'landscape' not in plan:
    return
  start, end = plan['span']
  stretches = music.stretches_from([b['clips'].get(b['audio_angle'], []) for b in plan['beats']], fps)
  used = music.add_bed(rb, project, plan['landscape'], start, end - start, fps, wanted, stretches,
                       pathlib.Path(data['video']['out']).parent, brand)
  if used:
    print(f'  music: {used["file"]} at {used["music_lufs"]} LUFS under a {used["voice_lufs"]} LUFS voice'
          + ('' if used['url'] else '  (no Pixabay URL in music.toml yet)'))
  project.SetCurrentTimeline(plan['landscape'])


def cmd_build(args):
  from .assemble import placeholder_plan
  brand = load_brand()
  data = shotlist.load(args.shotlist)
  manifest = _manifest(data)
  rb, resolve, project = _open(args, data, brand)
  plan = placeholder_plan(rb, project, data, manifest)
  made, fps = rb.build_timelines(resolve, project, brand, data, plan, args.version, args.replace,
                                 full_vertical=args.full_vertical)
  for timeline, frames in made:
    print(f'  {timeline}: {float(frames / fps):.1f}s')
  _music_16x9(rb, project, brand, data, plan, fps, args.music)
  resolve.GetProjectManager().SaveProject()


def _graphics(rb, project, data, plan, fps):
  """Render each cue's template and import it, so the build lays it over the picture."""
  from . import graphics
  out_dir = pathlib.Path(data['video']['out']).parent / 'graphics'
  jobs, fresh, skipped = graphics.render_all(plan, data['video'], out_dir, fps)
  print(f'  graphics: {len(jobs)} placed ({fresh} rendered, {len(jobs) - fresh} cached) in {out_dir}')
  for beat_id, text, why in skipped:
    print(f'    {beat_id} skipped "{text}": {why}')
  for entry in jobs:
    if entry['template'] in graphics.NEEDS_TEXT and 'url' not in entry['vars']:
      print(f'    {entry["template"]} has its sample text ("{entry["text"]}" names no words to show)')
  if not jobs:
    return
  media_pool = project.GetMediaPool()
  imported = rb.import_into(media_pool, rb.folder(media_pool, media_pool.GetRootFolder(), 'Graphics'),
                            sorted({e['file'] for e in jobs}))
  for entry in jobs:
    entry['clip'] = imported.get(entry['file'])
  for beat in plan['beats']:
    for entry in [e for e in beat['graphics'] if e['template'] in graphics.BUMPERS]:
      slot = graphics.BUMPERS[entry['template']]
      if entry['clip'] is None or plan.get(slot):
        continue
      beat['graphics'].remove(entry)
      plan[slot] = (entry['clip'], rb.clip_frames(entry['clip']))
      if slot == 'opener':
        plan['opener_after'] = beat['id']
      else:
        plan['music_into_closer'] = 1.0
  # enough graphics tracks for the most graphics on screen at once
  spans, start = [], 0.0
  for beat in plan['beats']:
    for entry in beat.get('graphics', []):
      spans.append((start + entry['offset'], start + entry['offset'] + entry['seconds']))
    start += float(beat['frames'] / fps)
  busy, peak = [], 0
  for begin, end in sorted(spans):
    busy = [e for e in busy if e > begin] + [end]
    peak = max(peak, len(busy))
  plan['graphics_tracks'] = max(1, peak)


def cmd_assemble(args):
  from .assemble import apply_takes, placeholder_plan
  brand = load_brand()
  data = shotlist.load(args.shotlist)
  manifest = _manifest(data)
  takes, takes_file = _gather_takes(data, args)
  if not takes:
    raise SystemExit('No real takes: pass --takes-file, or --takes with files named by stem. '
                     '`svt status` shows the names it wants.')
  if takes_file:
    print(f'takes from {takes_file}')
  rb, resolve, project = _open(args, data, brand)
  plan = placeholder_plan(rb, project, data, manifest)
  fps = rb.fps_fraction(brand['formats']['landscape']['fps'])
  report = apply_takes(rb, project, data, plan, takes, fps, trim=args.trim,
                       handle=brand['audio']['handle_seconds'])
  for beat_id, title, summary, detail in report:
    print(f'  {beat_id}  {title[:28]:<28}  {summary}')
    if detail:
      print(f'        {detail}')
  if args.real_only:
    # real-only: the section's voice is a real take, not the scratch read
    def real(b):
      return b.get('recorded') and b['audio_angle'] in b['recorded']
    dropped = [b['id'] for b in plan['beats'] if not real(b)]
    plan['beats'] = [b for b in plan['beats'] if real(b)]
    if args.sections:
      plan['beats'] = [b for b in plan['beats'] if b['id'] in args.sections.split(',')]
    print(f'  real-only cut: left out {", ".join(dropped) or "nothing"}')
  elif args.sections:
    plan['beats'] = [b for b in plan['beats'] if b['id'] in args.sections.split(',')]
  if args.graphics:
    _graphics(rb, project, data, plan, fps)
  from .assemble import opening_issue
  plan['opening_issue'] = opening_issue(data, plan['beats'])
  if plan['opening_issue']:
    print(f'  WARNING (RULES 1d): {plan["opening_issue"]}')
  made, fps = rb.build_timelines(resolve, project, brand, data, plan, args.version, args.replace,
                                 full_vertical=args.full_vertical)
  for timeline, frames in made:
    print(f'  {timeline}: {float(frames / fps):.1f}s')
  _music_16x9(rb, project, brand, data, plan, fps, args.music)
  resolve.GetProjectManager().SaveProject()


def cmd_shorts(args):
  from . import shorts as sh
  from .assemble import build_plan
  brand = load_brand()
  data = shotlist.load(args.shotlist)
  project_dir = pathlib.Path(data['video']['out']).parent
  shorts_file = pathlib.Path(args.shorts_file or project_dir / 'shorts.toml')
  if not shorts_file.is_file():
    raise SystemExit(f'No {shorts_file}. Write one (see svt/shorts.py for the format).')
  wanted = sh.load(shorts_file)
  for index, short in enumerate(wanted):
    short['_index'] = index   # the texture rotation follows the file's order, even with --only
  if args.only:
    wanted = [s for s in wanted if s['id'] in args.only]
  takes, _ = _gather_takes(data, args)
  rb, resolve, project = _open(args, data, brand)
  fps = rb.fps_fraction(brand['formats']['vertical']['fps'])
  plan, _ = build_plan(rb, project, data, _manifest(data), takes, fps, trim=True,
                       handle=brand['audio']['handle_seconds'])
  transcripts = sh.Transcripts(project_dir / 'ingest', env_files=args.env or [],
                               keyterms=data['video'].get('keyterms', []))
  low, high = 20.0, float(brand['shorts']['hard_max_seconds'])
  first = None
  for short in wanted:
    name, seconds, count = sh.build_short(rb, project, brand, data, plan, short, transcripts, fps,
                                          project_dir / 'shorts', args.replace)
    first = first or name
    flag = '' if low <= seconds <= high else f'  outside {low:.0f}-{high:.0f}s'
    print(f'  {name}: {seconds:.1f}s from {count} piece(s){flag}')
  for index in range(1, project.GetTimelineCount() + 1):
    if project.GetTimelineByIndex(index).GetName() == first:
      project.SetCurrentTimeline(project.GetTimelineByIndex(index))
  resolve.GetProjectManager().SaveProject()


def cmd_guide(args):
  from . import guide
  print(guide.face_guide(load_brand(), args.output))


def cmd_collage(args):
  from . import collage
  brand = load_brand()
  data = shotlist.load(args.shotlist)
  project_dir = pathlib.Path(data['video']['out']).parent
  wanted = args.sections.split(',') if args.sections else None
  beats = [b for b in data['beat'] if (b['id'] in wanted if wanted else 'broll' in b['angles'])]
  if not beats:
    raise SystemExit('No sections to collage: none has a broll angle. Name some with --sections B05,B06.')
  for index, beat in enumerate(beats):
    out, variables, fresh = collage.render(data, beat, brand, index, project_dir)
    words = ' / '.join(variables['words'].split('\n'))
    print(f'  {beat["id"]}: {"wrote" if fresh else "have"} {out.name}  [{words}]')
  print(f'Put them on the broll angle: svt assemble {args.shotlist} --takes {project_dir / "broll"}')


def cmd_site(args):
  from . import site
  for path in site.fetch():
    print(f'wrote {path}')


def cmd_sheet(args):
  from . import sheet
  data = shotlist.load(args.shotlist)
  project_dir = pathlib.Path(data['video']['out']).parent
  out = pathlib.Path(args.output or project_dir / 'shoot-sheet.html')
  notes = pathlib.Path(args.notes or project_dir / 'sheet-notes.md')
  sheet.write(data, out, notes if notes.is_file() else None)
  print(f'wrote {out}' + ('' if notes.is_file() else f'  (no {notes.name}: add one for this video\'s own notes)'))


def cmd_transcript(args):
  from . import transcript
  data = shotlist.load(args.shotlist)
  takes, _ = _gather_takes(data, args)
  if args.shorts:
    from . import shorts as sh
    project_dir = pathlib.Path(data['video']['out']).parent
    print(transcript.shorts_text(data, takes, sh.load(args.shorts_file or project_dir / 'shorts.toml')))
  else:
    print(transcript.long_form(data, takes))


def cmd_status(args):
  data = shotlist.load(args.shotlist)
  takes, _ = _gather_takes(data, args)
  for beat in data['beat']:
    marks = [f'{l}:{"REAL" if (beat["id"], l) in takes else "----"}' for l in data['angles']]
    star = '' if (beat['id'], beat['primary']) in takes else f'   needs {beat["primary"]}'
    print(f'  {beat["id"]}  {"  ".join(marks)}  {beat["title"]}{star}')
  covered = sum(1 for b in data['beat'] if (b['id'], b['primary']) in takes)
  print(f'  {covered} of {len(data["beat"])} sections have their primary angle')


def cmd_ingest(args):
  from .ingest import ingest
  data = shotlist.load(args.shotlist)
  work = pathlib.Path(args.work or pathlib.Path(data['video']['out']).parent / 'ingest')
  print(f'ingesting {args.clips}')
  ingest(args.clips, data, work, env_files=args.env or [])


def cmd_doctor(args):
  from .config import deepgram_key
  ok = True
  for tool in ('ffmpeg', 'ffprobe'):
    found = shutil.which(tool)
    print(f'  {"ok  " if found else "MISS"} {tool} {found or ""}')
    ok &= bool(found)
  try:
    import PIL
    print(f'  ok   Pillow {PIL.__version__}')
  except ImportError:
    print('  MISS Pillow (pip install pillow)')
    ok = False
  try:
    deepgram_key(args.env or [])
    print('  ok   DEEPGRAM_API_KEY')
  except SystemExit as error:
    print(f'  MISS {error}')
    ok = False
  import subprocess
  probe = subprocess.run([sys.executable, '-c', 'from svt import resolve_build as rb; r = rb.connect(); '
                          'print(r.GetProductName(), r.GetVersionString())'],
                         capture_output=True, text=True, timeout=20, cwd=pathlib.Path(__file__).parent.parent)
  if probe.returncode == 0:
    print(f'  ok   {probe.stdout.strip()}')
  else:
    print('  MISS Resolve: open it, and set Preferences > System > General > External scripting using: Local')
    ok = False
  sys.exit(0 if ok else 1)


def main(argv=None):
  parser = argparse.ArgumentParser(prog='svt', description=__doc__,
                                   formatter_class=argparse.RawDescriptionHelpFormatter)
  sub = parser.add_subparsers(dest='command', required=True)

  p = sub.add_parser('new', help='start a video project folder with project.toml and its own git repo')
  p.add_argument('id', help='short project id, like tts03')
  p.add_argument('--repo', help='lab repo the video demos (a demo-led project)')
  p.add_argument('--think', action='store_true', help='a think piece: no repo, starts from brain-dump.md')
  p.add_argument('--title')
  p.add_argument('--north-star', help='NS1 to NS4, default suggested by type')
  p.add_argument('--long', help='archetype for the long video, default Builder (demo) or Explorer (think)')
  p.add_argument('--shorts', help='archetype for the shorts, default Curious dev')
  p.add_argument('--asana', help='advocacy parent task URL, can be pasted into project.toml later')
  p.add_argument('--root', help='projects folder, default ~/VideoContent/projects (or $SVT_PROJECTS)')
  p.set_defaults(func=cmd_new)

  p = sub.add_parser('plan', help='draft a shot list from a script.md')
  p.add_argument('script')
  p.add_argument('-o', '--output')
  p.add_argument('--id', help='video id, default: the NN prefix of the script folder')
  p.add_argument('--out', help='where placeholders go, default: placeholders/ next to the script')
  p.add_argument('--opener')
  p.add_argument('--closer')
  p.add_argument('--angles', help='comma list of angle names, default face,screen,wide '
                 '(also terminal, editor, browser, broll)')
  p.add_argument('--force', action='store_true')
  p.set_defaults(func=cmd_plan)

  p = sub.add_parser('render', help='render placeholder clips and the scratch read')
  p.add_argument('shotlist')
  p.add_argument('--no-tts', action='store_true', help='silent placeholders at the script timings')
  p.add_argument('--env', action='append', help='extra .env file to look for DEEPGRAM_API_KEY in')
  p.set_defaults(func=cmd_render)

  for command, func, default in (('build', cmd_build, 'v1'), ('assemble', cmd_assemble, 'v2'),
                                 ('conform', cmd_assemble, 'v2')):
    p = sub.add_parser(command, help='same as assemble' if command == 'conform' else None)
    p.add_argument('shotlist')
    p.add_argument('--project', help='Resolve project name, default: "svt <id> <slug>"')
    p.add_argument('--version', default=default, help=f'timeline name suffix, default {default}')
    p.add_argument('--replace', action='store_true', help='replace timelines with the same name')
    p.add_argument('--music', help='music track by use tag or file name (default: the shot list\'s '
                   'music, else "default"); "none" for no bed')
    p.add_argument('--full-vertical', action='store_true',
                   help='also build the whole video at 9:16 (to check the crop; shorts are the deliverable)')
    if command == 'build':
      p.add_argument('--fresh', action='store_true',
                     help='delete this video\'s svt project first and build it again from scratch')
    else:
      p.add_argument('--takes-file', help='takes.toml, default: <project>/ingest/takes.toml if it exists')
      p.add_argument('--takes', help='folder of real takes named by stem, e.g. 01_B03_S.mov')
      p.add_argument('--no-trim', dest='trim', action='store_false', help='keep named takes whole')
      p.add_argument('--real-only', action='store_true',
                     help='leave out sections whose voice is not a real take: a cut of only what was recorded')
      p.add_argument('--sections', help='comma list of section ids to keep, in shot-list order')
      p.add_argument('--no-graphics', dest='graphics', action='store_false',
                     help='skip rendering and placing the cue graphics')
    p.set_defaults(func=func)

  p = sub.add_parser('shorts', help='build the 9:16 shorts listed in shorts.toml')
  p.add_argument('shotlist')
  p.add_argument('--shorts-file', help='default: <project>/shorts.toml')
  p.add_argument('--only', action='append', help='build just this short id (repeatable)')
  p.add_argument('--takes-file')
  p.add_argument('--takes')
  p.add_argument('--project')
  p.add_argument('--replace', action='store_true')
  p.add_argument('--env', action='append')
  p.set_defaults(func=cmd_shorts)

  p = sub.add_parser('ingest', help='transcribe a folder of clips and draft takes.toml')
  p.add_argument('shotlist')
  p.add_argument('--clips', required=True, help='folder of recordings')
  p.add_argument('--work', help='where clips.json, sheet.png and takes.toml go')
  p.add_argument('--env', action='append')
  p.set_defaults(func=cmd_ingest)

  p = sub.add_parser('guide', help='face cam safe-area overlay PNG for OBS')
  p.add_argument('-o', '--output', default=str(pathlib.Path(__file__).parent.parent / 'brand' / 'obs' / 'face-safe-area.png'))
  p.set_defaults(func=cmd_guide)

  p = sub.add_parser('collage', help='word-board B-roll for sections with no footage (HyperFrames)')
  p.add_argument('shotlist')
  p.add_argument('--sections', help='comma list of section ids, default: every section with a broll angle')
  p.set_defaults(func=cmd_collage)

  p = sub.add_parser('site', help='save deepgram.com\'s Perfektta font and paper shapes into brand/site')
  p.set_defaults(func=cmd_site)

  p = sub.add_parser('sheet', help='print-ready shoot sheet, pass by pass')
  p.add_argument('shotlist')
  p.add_argument('-o', '--output', help='default: <project>/shoot-sheet.html')
  p.add_argument('--notes', help='markdown notes for this video, default: <project>/sheet-notes.md')
  p.set_defaults(func=cmd_sheet)

  p = sub.add_parser('transcript', help='read the cut back as text, to check that it flows')
  p.add_argument('shotlist')
  p.add_argument('--shorts', action='store_true', help='the shorts instead of the long cut')
  p.add_argument('--shorts-file')
  p.add_argument('--takes-file')
  p.add_argument('--takes')
  p.set_defaults(func=cmd_transcript)

  p = sub.add_parser('status', help='which sections have real takes')
  p.add_argument('shotlist')
  p.add_argument('--takes-file')
  p.add_argument('--takes')
  p.set_defaults(func=cmd_status)

  p = sub.add_parser('doctor', help='check ffmpeg, Pillow, the Deepgram key and Resolve')
  p.add_argument('--env', action='append')
  p.set_defaults(func=cmd_doctor)

  args = parser.parse_args(argv)
  try:
    args.func(args)
  except RuntimeError as error:
    sys.exit(f'error: {error}')
