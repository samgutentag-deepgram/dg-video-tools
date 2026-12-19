"""dgvt: script in, placeholder template in Resolve out, real takes swapped in later.

  dgvt new      ID [--repo PATH | --think]        start projects/<yyyy-mm>-ID: source/ build/ export/, git
  dgvt plan     SCRIPT.md  [-o shotlist.toml]     draft a shot list from a script
  dgvt render   SHOTLIST   [--no-tts]             cards + scratch read -> one .mov per section per angle
  dgvt graphics SHOTLIST   [--sections B05]       render the cue overlays, no Resolve: check them before a shoot
  dgvt build    SHOTLIST   [--fresh]              Resolve project, bins, the 16x9 placeholder timeline
  dgvt ingest   SHOTLIST   --clips DIR            transcribe recordings, contact sheet, draft 04-takes.toml
  dgvt assemble SHOTLIST   [--takes-file T] [--takes DIR]
                                                 real takes in, a new 16x9 timeline beside v1
  dgvt shorts   SHOTLIST   [--only ID]            9:16 shorts from 03-shorts.toml: pieces, captions, headline
  dgvt site                                      save deepgram.com's headline font and paper shapes into brand/site
  dgvt collage  SHOTLIST   [--sections B05]       word-board B-roll (glass, paper, site shapes) for sections with no footage
  dgvt sheet    SHOTLIST                       print-ready shoot sheet, organized by pass
  dgvt capture  PLAN.toml  [--project DIR | -o F] scripted browser take: a web page to ProRes in source/screen/
  dgvt capture  DEMO.tape  [--project DIR | -o F] terminal demo replayed by VHS, wrapped to ProRes the same way
  dgvt transcript SHOTLIST [--shorts]          the cut as text, to read for flow
  dgvt transcribe FILE     [-o OUT]            one recording (a ramble) to source/00-transcript.md
  dgvt notes    SHOTLIST   [--done FRAME...]      your review markers on the cut, to fix one by one
dgvt status   SHOTLIST   [--takes-file T] [--takes DIR]
                                                 which sections have real takes yet
  dgvt master   RENDER.mp4 [-o OUT]               upload master: the whole mix at -14 LUFS, peaks under -1 dBTP
  dgvt render-out SHOTLIST [--timeline T]     render from Resolve to <project>/export (shorts in export/shorts/<id>/), then the master
  dgvt migrate  [--apply] [--rename-resolve]      move older projects into source/ build/ export/ (logs/)
  dgvt clean    ID... | --every [--all]           delete renders dgvt makes again; asks first
  dgvt index                                      rebuild projects/index.html, every project on one page
  dgvt publish  ID [URL]                          mark it published, add the URL, save the .drp
  dgvt archive  ID                                copy to the archive drive, check every file, ask to delete
  dgvt setup                                      first run on a machine: motion packages and the brand pack
  dgvt cues     [--port 8770]                     the cue block builder: every motion template live in the browser
  dgvt brand    status|fetch|publish              the brand pack (official textures and props)
  dgvt doctor                                     is everything this needs reachable
"""
import subprocess
import argparse
import json
import pathlib
import shutil
import sys

from . import paths, shotlist
from .config import load_brand


def _project_name(data, override):
  """The Resolve project: named after the folder in the new layout, the old pattern before it."""
  project = paths.of(data)
  if override:
    return override
  return project.name if project.new else f'dgvt {data["video"]["id"]} {data["video"]["slug"]}'


def _manifest(data):
  path = pathlib.Path(data['video']['out']) / 'manifest.json'
  if not path.is_file():
    raise SystemExit(f'No manifest at {path}. Run `dgvt render` first.')
  return json.loads(path.read_text())


def _default_takes_file(data):
  path = paths.of(data).takes_file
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
  _reindex(args.root)


def cmd_plan(args):
  text = shotlist.plan(args.script, video_id=args.id, out_dir=args.out,
                       opener=args.opener, closer=args.closer,
                       angles=args.angles.split(',') if args.angles else None)
  given = pathlib.Path(args.script).expanduser().resolve()
  root = paths.root_for(given)
  default = paths.Project(root).shotlist if root else given.with_name('shotlist.toml')
  target = pathlib.Path(args.output or default)
  if target.exists() and not args.force:
    raise SystemExit(f'{target} exists. Edit it, or pass --force to overwrite.')
  if target.exists():
    old = target.read_text()
    text = shotlist.keep_hand_tables(shotlist.keep_video(text, old), old)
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
    project_dir = paths.of(data)
    rb.delete_project(resolve, name, project_dir.name if project_dir.new else None)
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
                       paths.of(data).root, brand)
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
  _long_video_only(data, plan)
  made, fps = rb.build_timelines(resolve, project, brand, data, plan, args.version, args.replace,
                                 full_vertical=args.full_vertical, bump=args.bump)
  for timeline, frames in made:
    print(f'  {timeline}: {float(frames / fps):.1f}s')
  _music_16x9(rb, project, brand, data, plan, fps, args.music)
  resolve.GetProjectManager().SaveProject()


def _long_video_only(data, plan):
  """Drop the short-only sections (D23) from a plan the long video is built from."""
  left_out = [b['id'] for b in plan['beats'] if b['id'] in shotlist.short_only(data)]
  plan['beats'] = shotlist.long_video(data, plan['beats'])
  if left_out:
    print(f'  short-only, left out of the long video: {", ".join(left_out)}')


def _stereo(path, folder):
  """A stereo 48 kHz WAV of an audio clip, or the clip itself when it is already stereo."""
  import subprocess
  from .media import probe
  path = pathlib.Path(path)
  if probe(path).get('channels') == 2 and path.suffix.lower() in ('.wav', '.mov'):
    return str(path)
  folder.mkdir(parents=True, exist_ok=True)
  out = folder / f'{path.stem}.wav'
  if not out.is_file() or out.stat().st_mtime < path.stat().st_mtime:
    subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-i', str(path), '-vn', '-ac', '2',
                    '-ar', '48000', '-c:a', 'pcm_s24le', str(out)], check=True)
  return str(out)


def _source_at(rb, fps):
  def source_at(beat, seconds):
    """The take file and the second in it that plays `seconds` into the section."""
    left = round(seconds * fps)
    for segment in beat['clips'].get(beat.get('audio_angle'), []):
      clip, src_in, src_out = segment[:3]
      span = rb.to_timeline(clip, src_out - src_in)
      if left < span:
        own = rb.clip_fps(clip)
        return clip.GetClipProperty('File Path'), float((src_in + rb.to_source(clip, left)) / own)
      left -= span
    return None
  return source_at


def _graphics_report(jobs, fresh, skipped, out_dir):
  from . import graphics
  print(f'  graphics: {len(jobs)} placed ({fresh} rendered, {len(jobs) - fresh} cached) in {out_dir}')
  for beat_id, text, why in skipped:
    print(f'    {beat_id} skipped "{text}": {why}')
  for entry in jobs:
    if entry['template'] in graphics.NEEDS_TEXT and 'url' not in entry['vars']:
      print(f'    {entry["template"]} has its sample text ("{entry["text"]}" names no words to show)')


def cmd_graphics(args):
  """Render every cue's overlay from the placeholder timing, without Resolve: the graphics to
  check before a shoot. `assemble` renders them again on the real takes' timing."""
  from . import graphics
  from .resolve_build import fps_fraction
  from .tighten import plays_of
  data = shotlist.load(args.shotlist)
  manifest = _manifest(data)
  fps = fps_fraction(load_brand()['formats']['landscape']['fps'])
  beats = []
  for entry in manifest['beats']:
    seconds = graphics.probe(entry['clips'][entry['primary']])['duration']
    beats.append(dict(entry, frames=round(seconds * fps)))
  plan = {'beats': beats}
  _long_video_only(data, plan)
  if args.sections:
    plan['beats'] = [b for b in plan['beats'] if b['id'] in args.sections.split(',')]
  out_dir = paths.of(data).graphics
  jobs, fresh, skipped = graphics.render_all(plan, data['video'], out_dir, fps,
                                             plays=plays_of(data, paths.of(data).root))
  _graphics_report(jobs, fresh, skipped, out_dir)
  for beat in plan['beats']:
    for entry in beat['graphics']:
      print(f'    {beat["id"]} +{entry["offset"]:5.1f}s  {pathlib.Path(entry["file"]).name}')


def _graphics(rb, project, data, plan, fps):
  """Render each cue's template and import it, so the build lays it over the picture."""
  from . import graphics
  from .tighten import plays_of
  project_dir = paths.of(data).root
  out_dir = paths.of(data).graphics
  jobs, fresh, skipped = graphics.render_all(plan, data['video'], out_dir, fps, plays=plays_of(data, project_dir),
                                             source_at=_source_at(rb, fps))
  _graphics_report(jobs, fresh, skipped, out_dir)
  media_pool = project.GetMediaPool()
  if data['video'].get('logo_bug', True) is not False:
    # the logo bug on its own track for the whole cut; `logo_bug = false` in [video] leaves it off
    still = str(graphics.logo_bug_still(out_dir))
    plan['logo_bug'] = rb.import_into(media_pool, rb.folder(media_pool, media_pool.GetRootFolder(), 'Graphics'),
                                      [still]).get(still)
  if not jobs:
    return
  imported = rb.import_into(media_pool, rb.folder(media_pool, media_pool.GetRootFolder(), 'Graphics'),
                            sorted({e['file'] for e in jobs}))
  for entry in jobs:
    entry['clip'] = imported.get(entry['file'])
  sounds = sorted({s['file'] for b in plan['beats'] for s in b.get('sounds', [])})
  if sounds:
    # the Voices track is stereo, and Resolve won't put a mono clip (a TTS mp3) on it
    stereo = {path: _stereo(path, out_dir / 'voices') for path in sounds}
    heard = rb.import_into(media_pool, rb.folder(media_pool, media_pool.GetRootFolder(), 'Voices'),
                           sorted(set(stereo.values())))
    for beat in plan['beats']:
      for sound in beat.get('sounds', []):
        sound['clip'] = heard.get(stereo[sound['file']])
    print(f'  voices: {sum(len(b.get("sounds", [])) for b in plan["beats"])} clips on the Voices track')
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
        # a sign-off of 12 s or less keeps the bed under all of it, fading out at its end;
        # a long end screen gets 1 s of bed, then plays on in silence or on its own music
        seconds = plan[slot][1] / float(fps)
        plan['music_into_closer'] = seconds if seconds <= 12 else 1.0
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


def _match_project_fps(rb, project, brand, takes=None):
  """Timelines run at the Resolve project's frame rate, so a project set to the camera's rate
  (23.976 for the a6400) keeps every timeline, offset and graphic on it. Warns when the face
  takes were shot at another rate."""
  from fractions import Fraction
  from . import graphics
  text = str(project.GetSetting('timelineFrameRate') or brand['formats']['landscape']['fps'])
  text = text.replace(' DF', '')
  fps = rb.fps_fraction(text)
  for key in ('landscape', 'vertical'):
    brand['formats'][key]['fps'] = text
  rb.TIMELINE_FPS = fps
  graphics.FPS = f'{fps.numerator}/{fps.denominator}'
  rates = set()
  segs = [seg for group in (takes or {}).values() for seg in group] if isinstance(takes, dict) else list(takes or [])
  for path in sorted({seg.get('file') for seg in segs if isinstance(seg, dict) and seg.get('file')}):
    if path and path.lower().endswith(('.mov', '.mp4')):
      try:
        out = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                              'stream=r_frame_rate', '-of', 'csv=p=0', path], capture_output=True, text=True).stdout.strip()
        if out:
          rates.add(Fraction(out).limit_denominator(1001))
      except (OSError, ValueError, ZeroDivisionError):
        pass
  other = [r for r in rates if abs(float(r) - float(fps)) > 0.01]
  if other:
    print(f'  WARNING: the Resolve project runs at {float(fps):.3f} fps but takes were shot at '
          f'{", ".join(f"{float(r):.3f}" for r in sorted(other))}. Set the project to the camera rate '
          '(Project Settings > Master Settings, possible only while it has no timelines).')
  return fps


def cmd_notes(args):
  """Your markers on a cut, to fix one by one; --done removes the ones that are fixed."""
  from . import notes, resolve_build as rb
  brand = load_brand()
  data = shotlist.load(args.shotlist)
  rb_, resolve, project = _open(args, data, brand)
  timeline = None
  for index in range(1, project.GetTimelineCount() + 1):
    t = project.GetTimelineByIndex(index)
    # the newest _vNN wins among matches, else the last one made
    if (args.timeline is None or args.timeline in t.GetName()) and \
       (timeline is None or rb.version_of(t.GetName()) >= rb.version_of(timeline.GetName())):
      timeline = t
  if timeline is None:
    raise SystemExit(f'no timeline matching "{args.timeline}"' if args.timeline else 'the project has no timelines')
  if args.done:
    gone = notes.done(timeline, [int(f) for f in args.done])
    resolve.GetProjectManager().SaveProject()
    print(f'  removed {gone} marker(s) from "{timeline.GetName()}"')
    return
  found = notes.read(timeline)
  if args.json:
    print(json.dumps(found, indent=1))
    return
  print(f'  {len(found)} note(s) on "{timeline.GetName()}"')
  for n in found:
    text = ' / '.join(x for x in (n['name'], n['note']) if x)
    print(f"  {n['timecode']}  frame {n['frame']:<6} {n['section'][:28]:<28} {text}")
    for track, item in n['under']:
      print(f'        {track}: {item}')


def cmd_assemble(args):
  from .assemble import apply_takes, placeholder_plan
  brand = load_brand()
  data = shotlist.load(args.shotlist)
  manifest = _manifest(data)
  takes, takes_file = _gather_takes(data, args)
  if not takes:
    raise SystemExit('No real takes: pass --takes-file, or --takes with files named by stem. '
                     '`dgvt status` shows the names it wants.')
  if takes_file:
    print(f'takes from {takes_file}')
  rb, resolve, project = _open(args, data, brand)
  fps = _match_project_fps(rb, project, brand, takes)
  plan = placeholder_plan(rb, project, data, manifest)
  report = apply_takes(rb, project, data, plan, takes, fps, trim=args.trim,
                       handle=brand['audio']['handle_seconds'])
  for beat_id, title, summary, detail in report:
    print(f'  {beat_id}  {title[:28]:<28}  {summary}')
    if detail:
      print(f'        {detail}')
  _long_video_only(data, plan)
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
  _check_jump_cuts(plan, args.graphics, float(brand['cuts']['cover_margin_seconds']))
  from .assemble import opening_issue
  plan['opening_issue'] = opening_issue(data, plan['beats'])
  if plan['opening_issue']:
    print(f'  WARNING (RULES 1d): {plan["opening_issue"]}')
  made, fps = rb.build_timelines(resolve, project, brand, data, plan, args.version, args.replace,
                                 full_vertical=args.full_vertical, bump=args.bump)
  for timeline, frames in made:
    print(f'  {timeline}: {float(frames / fps):.1f}s')
  _music_16x9(rb, project, brand, data, plan, fps, args.music)
  _level(plan['landscape'], DIALOG_LUFS)
  resolve.GetProjectManager().SaveProject()


def _check_jump_cuts(plan, graphics_placed, margin):
  """RULES 12: every jump cut sits under B-roll or a full-frame graphic. Warns and marks each
  uncovered one on the 16:9 timeline. B-roll is laid by hand, so dgvt only knows the graphics."""
  from .assemble import uncovered
  from .graphics import FULL_FRAME
  bare = []
  for beat in plan['beats']:
    covers = [(g['offset'], g['offset'] + g['seconds']) for g in beat.get('graphics', [])
              if g['template'].startswith(FULL_FRAME)]
    beat['uncovered'] = uncovered(beat.get('jump_cuts', []), covers, margin)
    if beat['uncovered']:
      bare.append(f'{beat["id"]} at {", ".join(f"{t:.1f}s" for t in beat["uncovered"])}')
  if not bare:
    return
  print(f'  WARNING (RULES 12): {sum(len(b["uncovered"]) for b in plan["beats"])} jump cuts with no cover, '
        'marked UNCOVERED JUMP CUT (dark brown) on the 16:9 timeline. Cover each with B-roll or a transition cue.')
  for line in bare:
    print(f'    {line}')
  if not graphics_placed:
    print('    (no --graphics this run, so transitions and cards were not counted as cover)')


# Dialog alone lands here, the music bed keeps its distance under it, and played clips match it.
# Not the delivery level: -16 leaves room for the music and clips, and `dgvt master` brings the
# finished mix to YouTube's -14 LUFS with a true-peak ceiling.
DIALOG_LUFS = -16.0


def _level(timeline, target, dialog_track=1, music_track=2, voices_track=3):
  """Clip volume so the dialog reads at `target` LUFS. The music bed moves by the same amount,
  keeping its mix under the voice, and each played clip is set to the dialog's level."""
  from .music import loudness
  measured = {}

  def lufs(path):
    if path not in measured:
      measured[path] = loudness(path)
    return measured[path]

  def items(track):
    return timeline.GetItemListInTrack('audio', track) or [] if timeline.GetTrackCount('audio') >= track else []

  dialog = items(dialog_track)
  sources = [i.GetMediaPoolItem().GetClipProperty('File Path') for i in dialog if i.GetMediaPoolItem()]
  if not sources:
    return
  # a freeze from tighten (ingest/holds/) is silent: left in, it would drag the average to -60
  # and push the real dialog up 45 dB
  heard = [v for v in (lufs(path) for path in sorted(set(sources))) if v is not None and v > -45]
  if not heard:
    return
  gain = round(target - sum(heard) / len(heard), 1)
  for item in dialog + items(music_track):
    item.SetProperty('AudioVolume', gain)
  for item in items(voices_track):
    path = item.GetMediaPoolItem().GetClipProperty('File Path')
    item.SetProperty('AudioVolume', round(target - 1.0 - lufs(path), 1))
  print(f'  levels: dialog {sum(heard) / len(heard):.1f} LUFS +{gain} dB to {target:.0f}, music the same, '
        f'{len(items(voices_track))} played clips matched')


def _short_graphics(rb, project, data, plan, short, transcripts, fps, name, project_dir):
  """The cue graphics, the follow nudge and played clips on a built short."""
  from . import short_graphics as sg
  from .shorts import resolve_piece
  from .tighten import plays_of
  timeline = _timeline_named(project, name)
  project.SetCurrentTimeline(timeline)
  spans, length = sg.piece_spans(short, plan, transcripts, fps, resolve_piece)
  out_dir = paths.Project(project_dir).graphics
  out_dir.mkdir(parents=True, exist_ok=True)
  cards, clips, skipped, notes = sg.add_to_short(rb, project, timeline, short, plan, spans, length, data['video'], fps,
                                          plays_of(data, project_dir), _source_at(rb, fps), out_dir,
                                          lambda path: _stereo(path, out_dir / 'voices'))
  print(f'    graphics: {cards} cue graphics, the follow nudge when set, {clips} played clips')
  for beat_id, text, why in skipped:
    print(f'      {beat_id} skipped "{text}": {why}')
  for beat_id, text, why in notes:
    print(f'      {beat_id} "{text}": {why}')


def _timeline_named(project, name):
  return next(project.GetTimelineByIndex(i) for i in range(1, project.GetTimelineCount() + 1)
              if project.GetTimelineByIndex(i).GetName() == name)


def _merge(base, over):
  for key, value in over.items():
    if isinstance(value, dict) and isinstance(base.get(key), dict):
      _merge(base[key], value)
    else:
      base[key] = value


def _project_shorts_overrides(brand, project_dir):
  """A project's own [shorts] table in project.toml, laid over brand.toml's: a show whose
  framing differs (a mic in front of the chest, a head high in frame) moves its headline and
  captions without changing every other project's. Example:
    [shorts.layouts.face_full]
    headline_y = 1010
    caption_y = 1180"""
  import tomllib
  path = pathlib.Path(project_dir) / 'project.toml'
  if not path.is_file():
    return
  over = tomllib.loads(path.read_text()).get('shorts')
  if over:
    _merge(brand['shorts'], over)
    print(f'  shorts: {path.name} overrides {", ".join(sorted(over))}')


def cmd_shorts(args):
  from . import shorts as sh
  from .assemble import build_plan
  brand = load_brand()
  data = shotlist.load(args.shotlist)
  # `where` is the project folder; `project` below is the Resolve project, a different thing
  where = paths.of(data)
  project_dir = where.root
  shorts_file = pathlib.Path(args.shorts_file or where.shorts_file)
  if not shorts_file.is_file():
    raise SystemExit(f'No {shorts_file}. Write one (see dgvt/shorts.py for the format).')
  wanted = sh.load(shorts_file)
  _project_shorts_overrides(brand, project_dir)
  sh.LEAD = float(brand['shorts'].get('lead_seconds', sh.LEAD))
  for index, short in enumerate(wanted):
    short['_index'] = index   # the texture rotation follows the file's order, even with --only
  if args.only:
    wanted = [s for s in wanted if s['id'] in args.only]
  takes, _ = _gather_takes(data, args)
  rb, resolve, project = _open(args, data, brand)
  # shorts run at the project's rate, like the 16x9 cut: a 23.976 project with 29.97 frame
  # math places every piece, caption and graphic at the wrong time
  fps = _match_project_fps(rb, project, brand, takes)
  plan, _ = build_plan(rb, project, data, _manifest(data), takes, fps, trim=True,
                       handle=brand['audio']['handle_seconds'])
  transcripts = sh.Transcripts(where.ingest, env_files=args.env or [],
                               keyterms=data['video'].get('keyterms', []))
  low, high = float(brand['shorts']['min_seconds']), float(brand['shorts']['hard_max_seconds'])
  first = None
  for short in wanted:
    name, seconds, count = sh.build_short(rb, project, brand, data, plan, short, transcripts, fps,
                                          where.shorts_build, args.replace)
    first = first or name
    if args.graphics:
      _short_graphics(rb, project, data, plan, short, transcripts, fps, name, project_dir)
    _level(_timeline_named(project, name), DIALOG_LUFS)   # with or without --no-graphics
    flag = '' if low <= seconds <= high else f'  outside {low:.0f}-{high:.0f}s'
    shape = short['shape'] or 'no shape yet (add shape = "problem/fix" or another)'
    print(f'  {name}: {seconds:.1f}s from {count} piece(s), {shape}{flag}')
  used = {piece['section'] for short in sh.load(shorts_file) for piece in short['piece']}
  unused = sorted(shotlist.short_only(data) - used)
  if unused:
    print(f'  short-only and in no short yet: {", ".join(unused)}. They never play in the long video.')
  for index in range(1, project.GetTimelineCount() + 1):
    if project.GetTimelineByIndex(index).GetName() == first:
      project.SetCurrentTimeline(project.GetTimelineByIndex(index))
  resolve.GetProjectManager().SaveProject()


def cmd_tighten(args):
  from .tighten import tighten
  data = shotlist.load(args.shotlist)
  path = pathlib.Path(args.takes_file or paths.of(data).takes_file)
  if not path.is_file():
    raise SystemExit(f'No {path}: run dgvt ingest first.')
  for beat, before, after in tighten(data, path, vertical=args.vertical):
    print(f'  {beat}  {before:6.1f}s -> {after:6.1f}s')
  print(f'wrote {path} (the original is {path.with_suffix(".untightened.toml").name})')


def cmd_voices(args):
  """Waveform data and a transcript beside each [PLAY] clip, for the waveform graphics."""
  import subprocess
  from .tighten import plays_of
  data = shotlist.load(args.shotlist)
  tools = pathlib.Path(__file__).resolve().parent.parent / 'motion' / 'waveform' / 'tools'
  for text, clip in plays_of(data, paths.of(data).root).items():
    if not clip.is_file():
      raise SystemExit(f'[plays] "{text}": no file {clip}')
    peaks, words = clip.with_suffix('.json'), clip.with_suffix('.transcript.json')
    if not peaks.is_file():
      subprocess.run([sys.executable, str(tools / 'waveform.py'), 'peaks', str(clip), '-o', str(peaks)], check=True,
                     capture_output=True)
    if not words.is_file():
      subprocess.run([sys.executable, str(tools / 'transcript.py'), str(clip), '-o', str(words)], check=True,
                     capture_output=True)
    print(f'  {clip.name}: {peaks.name}, {words.name}')


def cmd_guide(args):
  from . import guide
  print(guide.face_guide(load_brand(), args.output))


def cmd_collage(args):
  from . import collage
  brand = load_brand()
  data = shotlist.load(args.shotlist)
  project_dir = paths.of(data).root
  wanted = args.sections.split(',') if args.sections else None
  beats = [b for b in data['beat'] if (b['id'] in wanted if wanted else 'broll' in b['angles'])]
  if not beats:
    raise SystemExit('No sections to collage: none has a broll angle. Name some with --sections B05,B06.')
  for index, beat in enumerate(beats):
    out, variables, fresh = collage.render(data, beat, brand, index, project_dir)
    words = ' / '.join(variables['words'].split('\n'))
    print(f'  {beat["id"]}: {"wrote" if fresh else "have"} {out.name}  [{words}]')
  print(f'Put them on the broll angle: dgvt assemble {args.shotlist} --takes {paths.of(data).broll}')


def _capture_project(args):
  if args.project:
    root = paths.find_root(args.project)
    if not root:
      raise SystemExit(f'No project.toml at or above {args.project}')
  else:
    root = paths.find_root(pathlib.Path(args.plan).parent) or (None if args.output else paths.find_root('.'))
  return paths.Project(root) if root else None


def cmd_capture_tape(args):
  """A .tape plan: VHS replays the terminal demo, ffmpeg wraps it like every other capture."""
  from . import capture, tape
  brand = load_brand()
  if args.frames:
    raise SystemExit('--frames works on browser plans only; a .tape renders through VHS.')
  project = _capture_project(args)
  fps = capture.parse_fps(args.fps) if args.fps else tape.DEFAULT_FPS
  out = capture.output_path({'name': pathlib.Path(args.plan).stem}, args.output, project)
  land = brand['formats']['landscape']
  size = (land['width'], land['height'])
  print(f'capturing {args.plan} with vhs')
  print(f'  out at {size[0]}x{size[1]} ProRes 422, {float(fps):.3f} fps')
  seconds = tape.render(args.plan, out, fps, size)
  print(f'wrote {out}  ({seconds:.2f}s)')
  print('Add it to source/04-takes.toml as a terminal take (set beat to its section):\n')
  print(capture.takes_snippet(project, out, seconds, angle='terminal'))


def cmd_capture(args):
  from . import capture, tape
  if tape.is_tape(args.plan):
    return cmd_capture_tape(args)
  brand = load_brand()
  try:
    plan = capture.load_plan(args.plan)
  except (OSError, capture.PlanError) as error:
    raise SystemExit(f'capture plan: {error}')
  project = _capture_project(args)
  try:
    fps, source = capture.choose_fps(args.fps, plan, project, brand)
  except capture.PlanError as error:
    raise SystemExit(f'capture: {error}')
  out = capture.output_path(plan, args.output, project)
  land = brand['formats']['landscape']
  size = (land['width'], land['height'])
  color = plan['highlight']['color'] or brand['palette']['fuchsia']
  width, height = plan['viewport']
  print(f'capturing {plan["url"]}')
  print(f'  {width}x{height} CSS px at scale {plan["scale"]:g}, {float(fps):.3f} fps (from {source}), '
        f'out at {size[0]}x{size[1]} ProRes 422')
  frames, seconds = capture.render(plan, out, fps, size, color, frames_dir=args.frames)
  print(f'wrote {out}  ({frames} frames, {seconds:.2f}s)')
  print('Add it to source/04-takes.toml as a browser take (set beat to its section):\n')
  print(capture.takes_snippet(project, out, seconds))


def cmd_site(args):
  from . import site
  for path in site.fetch():
    print(f'wrote {path}')


def cmd_sheet(args):
  from . import sheet
  data = shotlist.load(args.shotlist)
  project = paths.of(data)
  out = pathlib.Path(args.output or project.sheet)
  notes = pathlib.Path(args.notes or project.sheet_notes)
  sheet.write(data, out, notes if notes.is_file() else None)
  print(f'wrote {out}' + ('' if notes.is_file() else f'  (no {notes.name}: add one for this video\'s own notes)'))


def _prompter_settings(root):
  """project.toml's [prompter] table (by, play_seconds), so a project keeps its own defaults."""
  if not root:
    return {}
  import tomllib
  try:
    with open(pathlib.Path(root) / 'project.toml', 'rb') as f:
      return tomllib.load(f).get('prompter', {})
  except (OSError, tomllib.TOMLDecodeError):
    return {}


def cmd_prompter(args):
  from . import prompter
  given = pathlib.Path(args.script).expanduser().resolve()
  root = paths.find_root(given if given.is_dir() else given.parent)
  script_path = paths.Project(given).script if given.is_dir() else given
  if not script_path.is_file():
    raise SystemExit(f'no script at {script_path}')
  settings = _prompter_settings(root)
  play = args.play_seconds if args.play_seconds is not None else float(settings.get('play_seconds', 4.0))
  chs, beats = prompter.build(script_path.read_text(), wpm=args.wpm, play_seconds=play,
                              by=args.by or settings.get('by', 'stretch'))
  if args.check:
    print(f'{script_path}\n')
    print(prompter.report(chs, beats, wpm=args.wpm))
    return
  text = prompter.render(chs, plain=args.plain)
  if args.output:
    out = pathlib.Path(args.output)
  elif root:
    out = paths.Project(root).prompter
  else:
    out = script_path.with_name(f'{script_path.stem}.prompter.md')
  if args.plain and not args.output:
    out = out.with_name(out.name.replace('.md', '.plain.md'))
  out.parent.mkdir(parents=True, exist_ok=True)
  out.write_text(text)
  print(f'wrote {out}  ({len(chs)} chapters)')
  for problem in prompter.problems(chs, beats):
    print(f'  !! {problem}')
  if args.copy:
    import subprocess
    try:
      subprocess.run(['pbcopy'], input=text.encode(), check=True)
      print('  on the clipboard: paste into Camera Hub, Text Mode, autoscroll off')
    except (OSError, subprocess.CalledProcessError) as error:
      print(f'  could not copy to the clipboard ({error}); paste from the file instead')


def cmd_transcribe(args):
  from .transcribe import transcribe
  out, count = transcribe(args.recording, args.output, keyterms=args.keyterm or [], env_files=args.env or [])
  print(f'wrote {out} ({count} words)')


def cmd_transcript(args):
  from . import transcript
  data = shotlist.load(args.shotlist)
  takes, _ = _gather_takes(data, args)
  if args.shorts:
    from . import shorts as sh
    print(transcript.shorts_text(data, takes, sh.load(args.shorts_file or paths.of(data).shorts_file)))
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
  from .ingest import bring_in_recordings, ingest
  data = shotlist.load(args.shotlist)
  project = paths.of(data)
  work = pathlib.Path(args.work or project.ingest)
  clips = pathlib.Path(args.clips).expanduser().resolve()
  if clips == project.takes.resolve():
    for source, dest in bring_in_recordings(clips):
      print(f'  copied {source} into the project as {project.rel(dest)} (the original stays where it was)')
  elif project.root not in clips.parents:
    print(f'  note: {clips} is outside the project. Link the recordings into {project.rel(project.takes)}/ '
          'and ingest that folder, so the project holds its own footage.')
  print(f'ingesting {args.clips}')
  ingest(args.clips, data, work, env_files=args.env or [])


def _reindex(root=None, quiet=False):
  from . import projects
  try:
    out = projects.build_index(root)
    if not quiet:
      print(f'index: {out}')
  except OSError as error:
    print(f'index not rebuilt: {error}', file=sys.stderr)


def cmd_clean(args):
  from . import projects
  root = projects.root_dir(args.root)
  if args.every:
    chosen = [paths.Project(p) for p in sorted(root.iterdir()) if (p / 'project.toml').is_file() and paths.Project(p).new]
  elif args.ids:
    chosen = [projects.find(i, root) for i in args.ids]
  else:
    raise SystemExit('Name a project (dgvt clean 2026-11-kit-sampler) or pass --every.')
  freed = sum(projects.clean(p, everything=args.all, ask=None if args.yes else input) for p in chosen)
  if len(chosen) > 1:
    print(f'freed {projects.gb(freed)} in all')
  _reindex(root)


def cmd_index(args):
  _reindex(args.root)


def cmd_publish(args):
  from . import projects
  projects.publish(projects.find(args.id, args.root), args.url)
  _reindex(args.root)


def cmd_archive(args):
  from . import projects
  projects.archive(projects.find(args.id, args.root), args.root, args.to)
  _reindex(args.root)


def cmd_migrate(args):
  from . import migrate
  from . import settings
  root = pathlib.Path(args.root or settings.projects_root()).expanduser()
  if args.rename_resolve:
    for old, new, what in migrate.rename_resolve(root):
      print(f'  "{old}" -> "{new}": {what}')
    return
  plans, unmatched, taken = migrate.plan_all(root)
  if not plans:
    print(f'Nothing to migrate in {root}: every project is in the new layout.')
    return
  print(migrate.report(plans, unmatched, taken))
  if not args.apply:
    print('Dry run: nothing moved. Run again with --apply to do it.')
    return
  if taken:
    raise SystemExit('Not applied: a target folder already exists (BLOCKED above).')
  for plan in plans:
    print(f'moved {migrate.apply(plan)}')
  _reindex(root)
  print('Next: open Resolve and run dgvt migrate --rename-resolve.')


def cmd_master(args):
  from .master import master, TARGET_LUFS, TRUE_PEAK
  for render in args.renders:
    out, before, after = master(render, args.out if len(args.renders) == 1 else None)
    print(f'{out}')
    print(f'  before: {before["input_i"]:.1f} LUFS, true peak {before["input_tp"]:+.1f} dBTP')
    print(f'  after:  {after["input_i"]:.1f} LUFS, true peak {after["input_tp"]:+.1f} dBTP '
          f'(target {TARGET_LUFS:.0f} LUFS, peaks at or under {TRUE_PEAK:.0f} dBTP)')
    if abs(after['input_i'] - TARGET_LUFS) > 1.0 or after['input_tp'] > TRUE_PEAK + 0.5:
      print('  WARNING: the master missed the target. Check the mix in Resolve for a clipped clip.')


def _render_targets(project, wanted):
  """The timelines to render: names containing `wanted`, else the newest 16x9 cut and every short."""
  timelines = [project.GetTimelineByIndex(i) for i in range(1, project.GetTimelineCount() + 1)]
  if wanted:
    return [t for t in timelines if wanted in t.GetName()]
  cut = newest_cut([t.GetName() for t in timelines])
  shorts = [t for t in timelines if ' short ' in t.GetName()]
  return [t for t in timelines if t.GetName() == cut] + shorts


def newest_cut(names):
  """The 16:9 cut render-out picks: any 16x9 timeline but the v1 placeholder, highest version
  number first (v3, v2-real), then the latest made. Says which it picked when there was a choice."""
  import re
  cuts = [(n, i) for i, n in enumerate(names) if ' 16x9 ' in n + ' ' and n.rsplit(' 16x9', 1)[1].strip() != 'v1']
  if not cuts:
    return None
  def rank(cut):
    suffix = cut[0].rsplit(' 16x9', 1)[1].strip()
    number = re.search(r'_v(\d+)$', suffix) or re.match(r'v(\d+)', suffix)
    return (int(number.group(1)) if number else 0, cut[1])
  name = max(cuts, key=rank)[0]
  if len(cuts) > 1:
    print(f'  picked "{name}" of {len(cuts)} cuts; pass --timeline to render another')
  return name


def cmd_render_out(args):
  """Render timelines to <project>/export (each short to export/shorts/<id>/) as H.264 MP4, then make each one's upload master."""
  import time
  from . import resolve_build as rb
  from .master import master
  data = shotlist.load(args.shotlist)
  slug = data['video']['slug']
  export = paths.of(data).export
  export.mkdir(parents=True, exist_ok=True)
  name = _project_name(data, args.project)
  project = rb.connect().GetProjectManager().LoadProject(name)
  if not project:
    raise SystemExit(f'No Resolve project "{name}": run dgvt assemble or dgvt shorts first.')
  targets = _render_targets(project, args.timeline)
  if not targets:
    raise SystemExit(f'No timeline to render in "{name}"' + (f' matching "{args.timeline}"' if args.timeline else ''))
  for timeline in targets:
    title = timeline.GetName()
    if ' short ' in title:
      short_id = title.rsplit(' short ', 1)[1]
      # one folder per short, named by its id, so a single render keeps the id in its name too
      out_name = f'{slug}-{short_id}-9x16'
      out_dir = export / 'shorts' / short_id
    else:
      number = rb.version_of(title)
      out_name = f'{slug}-16x9' + (f'_v{number:02d}' if number else '')
      out_dir = export
    out_dir.mkdir(parents=True, exist_ok=True)
    project.SetCurrentTimeline(timeline)
    project.DeleteAllRenderJobs()
    project.SetCurrentRenderFormatAndCodec('mp4', 'H264')
    width, height = (int(timeline.GetSetting(k)) for k in ('timelineResolutionWidth', 'timelineResolutionHeight'))
    if not project.SetRenderSettings({'SelectAllFrames': True, 'TargetDir': str(out_dir), 'CustomName': out_name,
                                      'FormatWidth': width, 'FormatHeight': height,
                                      'ExportVideo': True, 'ExportAudio': True}):
      raise SystemExit(f'Resolve refused the render settings for {title}')
    job = project.AddRenderJob()
    if not job or not project.StartRendering(job):
      raise SystemExit(f'Resolve would not start rendering {title}')
    print(f'rendering {title} -> {out_dir / out_name}.mp4')
    started = time.time()
    while project.IsRenderingInProgress():
      time.sleep(5)
    status = project.GetRenderJobStatus(job)
    if status.get('JobStatus') != 'Complete':
      raise SystemExit(f'  render of {title} ended {status.get("JobStatus")}: {status.get("Error", "")}')
    print(f'  done in {time.time() - started:.0f}s')
    if not args.no_master:
      out, before, after = master(out_dir / f'{out_name}.mp4')
      print(f'  master {out.name}: {before["input_i"]:.1f} -> {after["input_i"]:.1f} LUFS, '
            f'peak {before["input_tp"]:+.1f} -> {after["input_tp"]:+.1f} dBTP')
      if not args.no_subtitles:
        from .subtitles import sidecar
        srt, count = sidecar(out, data, paths.of(data).build / 'listen', vertical=height > width)
        print(f'  subtitles {srt.name}: {count} captions')


def cmd_brand(args):
  from . import brand_pack
  if args.action == 'status':
    have, manifest = brand_pack.status()
    for folder, ok in have.items():
      print(f'  {"ok  " if ok else "MISS"} brand/{folder}')
    print(f'  {"ok  " if brand_pack.motion_ready() else "MISS"} motion packages (gsap, hyperframes)')
    print(f'  {"ok  " if brand_pack.kit_ready() else "MISS"} brand kit (brand-kit/ submodule)')
    if manifest:
      print(f'  media {manifest["release"]}: {manifest["files"]} files, {manifest["bytes"] / 1e6:.0f} MB')
    if not all(have.values()) or not brand_pack.motion_ready() or not brand_pack.kit_ready():
      print('run: python3 -m dgvt setup')
  elif args.action == 'fetch':
    manifest = brand_pack.fetch(args.file)
    print(f'brand kit media {manifest.get("release", "")} linked into brand/ ({manifest.get("files", "?")} files)')
  elif args.action == 'publish':
    manifest = brand_pack.publish()
    print(f'published brand kit media {manifest["release"]}')


def cmd_setup(args):
  """What a fresh clone needs for the motion templates: the npm packages and the brand pack."""
  import subprocess
  from . import brand_pack
  motion = brand_pack.ROOT / 'motion'
  if sys.version_info < (3, 11):
    sys.exit(f'dgvt needs Python 3.11 or newer; this is {sys.version.split()[0]}')
  try:
    import PIL
    print(f'  ok   Pillow {PIL.__version__}')
  except ImportError:
    sys.exit('dgvt needs Pillow: python3 -m pip install pillow, then run dgvt setup again')
  if brand_pack.motion_ready():
    print('  ok   motion packages')
  else:
    if not shutil.which('npm'):
      sys.exit('needs Node.js for the motion templates: brew install node, then run dgvt setup again')
    print('installing the motion packages (npm ci in motion/)...', flush=True)
    subprocess.run(['npm', 'ci'], cwd=motion, check=True)
  brand_pack.init_kit()
  print('  ok   brand kit')
  have, manifest = brand_pack.status()
  if all(have.values()) and not args.refresh:
    print(f'  ok   brand pack {manifest.get("release", "(installed by hand)")}')
  else:
    manifest = brand_pack.fetch(args.file)
    print(f'  ok   brand pack {manifest.get("release", "")}')
  print('ready: python3 -m dgvt cues')


def cmd_cues(args):
  """The motion template gallery with the cue block builder and its live preview, on this machine."""
  import subprocess
  import time
  from . import brand_pack
  have, _ = brand_pack.status()
  missing = [f'brand/{f}' for f, ok in have.items() if not ok] + ([] if brand_pack.motion_ready() else ['motion packages'])
  if missing:
    print(f'the live preview needs {", ".join(missing)}: run python3 -m dgvt setup. The forms and blocks work without them.')
  tools = pathlib.Path(__file__).resolve().parent.parent / 'motion' / 'templates' / 'tools'
  renders = tools.parent.parent / 'renders' / 'templates'
  if not any(renders.glob('*/*.mp4')):
    print('no previews yet: each template opens in the builder from its preview, so render them once with '
          'python3 motion/templates/tools/render_all.py (about 15 minutes)')
  server = subprocess.Popen([sys.executable, str(tools / 'serve.py'), '--port', str(args.port)])
  # the gallery's tabs since the 2026-12-09 review; the old per-folder names still land on the right one
  tab = {'intro': 'bumpers', 'outro': 'bumpers', 'lower-third': 'popover'}.get(args.tab, args.tab)
  url = f'http://localhost:{args.port}/#{tab}'
  time.sleep(1.5)
  if server.poll() is not None:
    sys.exit(f'the gallery server stopped (is port {args.port} in use? try --port)')
  if not args.no_open:
    opened = subprocess.run(['open', '-a', 'Google Chrome', url], capture_output=True).returncode == 0
    if not opened:
      import webbrowser
      webbrowser.open(url)
  print(f'cue block builder: {url}   (Ctrl-C stops it)')
  try:
    server.wait()
  except KeyboardInterrupt:
    server.terminate()


def cmd_doctor(args):
  from . import doctor
  checks = doctor.run(args.env or [], resolve=not args.no_resolve)
  print(doctor.report(checks))
  sys.exit(0 if all(c['ok'] or c['optional'] for c in checks) else 1)


def cmd_init(args):
  from . import doctor
  given = {'presenter': {k: getattr(args, k) for k in ('name', 'title', 'company', 'handle', 'links', 'photo')},
           'folders': {k: getattr(args, k) for k in ('projects', 'archive', 'music')}}
  ask = not args.yes and sys.stdin.isatty()
  path = doctor.init(given, ask=ask, force=args.force)
  print(f'wrote {path}')
  print('next: python3 -m dgvt doctor')


def main(argv=None):
  parser = argparse.ArgumentParser(prog='dgvt', description=__doc__,
                                   formatter_class=argparse.RawDescriptionHelpFormatter)
  sub = parser.add_subparsers(dest='command', required=True)

  p = sub.add_parser('new', help='start a video project folder with project.toml and its own git repo')
  p.add_argument('id', help='short project id, like tts03')
  p.add_argument('--repo', help='lab repo the video demos (a demo-led project)')
  p.add_argument('--think', action='store_true', help='no code repo: a script you already have, or an idea (starts from brain-dump.md)')
  p.add_argument('--title')
  p.add_argument('--north-star', help='NS1 to NS4, default suggested by type')
  p.add_argument('--long', help='archetype for the long video, default Builder (demo) or Explorer (think)')
  p.add_argument('--shorts', help='archetype for the shorts, default Curious dev')
  p.add_argument('--asana', help='advocacy parent task URL, can be pasted into project.toml later')
  p.add_argument('--root', help='projects folder, default: the projects folder from dgvt init (or $DGVT_PROJECTS)')
  p.set_defaults(func=cmd_new)

  p = sub.add_parser('plan', help='draft a shot list from a script.md, or a project folder (uses its script)')
  p.add_argument('script')
  p.add_argument('-o', '--output')
  p.add_argument('--id', help='video id, default: the project folder name (else the NN prefix of the script folder)')
  p.add_argument('--out', help='where placeholders go, default: build/placeholders/ in a project, else placeholders/ next to the script')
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

  p = sub.add_parser('graphics', help='render the cue overlays from placeholder timing, no Resolve needed')
  p.add_argument('shotlist')
  p.add_argument('--sections', help='only these section ids, comma-separated')
  p.set_defaults(func=cmd_graphics)

  for command, func, default in (('build', cmd_build, 'v1'), ('assemble', cmd_assemble, 'v2'),
                                 ('conform', cmd_assemble, 'v2')):
    p = sub.add_parser(command, help='same as assemble' if command == 'conform' else None)
    p.add_argument('shotlist')
    p.add_argument('--project', help='Resolve project name, default: the project folder name ("dgvt <id> <slug>" in an older project)')
    p.add_argument('--version', default=default, help=f'timeline name suffix, default {default}')
    p.add_argument('--replace', action='store_true', help='replace timelines with the same name')
    p.add_argument('--bump', action='store_true',
                   help='keep every build: make "<name>_v01", "_v02" and so on, carrying markers from the newest')
    p.add_argument('--music', help='music track by use tag or file name (default: the shot list\'s '
                   'music, else "default"); "none" for no bed')
    p.add_argument('--full-vertical', action='store_true',
                   help='also build the whole video at 9:16 (to check the crop; shorts are the deliverable)')
    if command == 'build':
      p.add_argument('--fresh', action='store_true',
                     help='delete this video\'s dgvt project first and build it again from scratch')
    else:
      p.add_argument('--takes-file', help='default: source/04-takes.toml in the project')
      p.add_argument('--takes', help='folder of real takes named by stem, e.g. 01_B03_S.mov')
      p.add_argument('--no-trim', dest='trim', action='store_false', help='keep named takes whole')
      p.add_argument('--real-only', action='store_true',
                     help='leave out sections whose voice is not a real take: a cut of only what was recorded')
      p.add_argument('--sections', help='comma list of section ids to keep, in shot-list order')
      p.add_argument('--no-graphics', dest='graphics', action='store_false',
                     help='skip rendering and placing the cue graphics')
    p.set_defaults(func=func)

  p = sub.add_parser('shorts', help='build the 9:16 shorts listed in 03-shorts.toml')
  p.add_argument('shotlist')
  p.add_argument('--shorts-file', help='default: source/03-shorts.toml in the project')
  p.add_argument('--only', action='append', help='build just this short id (repeatable)')
  p.add_argument('--no-graphics', dest='graphics', action='store_false',
                 help='only the picture, headline and captions: no cue graphics or follow nudge')
  p.add_argument('--takes-file')
  p.add_argument('--takes')
  p.add_argument('--project')
  p.add_argument('--replace', action='store_true')
  p.add_argument('--env', action='append')
  p.set_defaults(func=cmd_shorts)

  root_help = 'projects folder, default: the projects folder from dgvt init (or $DGVT_PROJECTS)'
  p = sub.add_parser('clean', help='delete renders dgvt makes again (graphics, shorts, music beds)')
  p.add_argument('ids', nargs='*', help='project folder names; the date can be left off when unique')
  p.add_argument('--every', action='store_true', help='every project in the new layout')
  p.add_argument('--all', action='store_true', help='also transcripts, holds and scratch reads (costs Deepgram calls to make again)')
  p.add_argument('--yes', action='store_true', help='do not ask before deleting')
  p.add_argument('--root', help=root_help)
  p.set_defaults(func=cmd_clean)

  p = sub.add_parser('index', help='rebuild projects/index.html, the page that lists every project')
  p.add_argument('--root', help=root_help)
  p.set_defaults(func=cmd_index)

  p = sub.add_parser('publish', help='mark a project published, add its URL, save the .drp')
  p.add_argument('id')
  p.add_argument('url', nargs='?', default='')
  p.add_argument('--root', help=root_help)
  p.set_defaults(func=cmd_publish)

  p = sub.add_parser('archive', help='copy a project to the archive drive, check it, then ask to delete the Mac copy')
  p.add_argument('id')
  p.add_argument('--to', help='archive folder, default: the archive folder from dgvt init (or $DGVT_ARCHIVE)')
  p.add_argument('--root', help=root_help)
  p.set_defaults(func=cmd_archive)

  p = sub.add_parser('migrate', help='move older projects into the source/build/export layout (dry run first)')
  p.add_argument('--root', help='projects folder, default: the projects folder from dgvt init (or $DGVT_PROJECTS)')
  p.add_argument('--apply', action='store_true', help='do the moves; without it, only print them')
  p.add_argument('--rename-resolve', action='store_true', help='rename Resolve projects to their folder names')
  p.set_defaults(func=cmd_migrate)

  p = sub.add_parser('ingest', help='transcribe a folder of clips and draft 04-takes.toml')
  p.add_argument('shotlist')
  p.add_argument('--clips', required=True, help='folder of recordings')
  p.add_argument('--work', help='where clips.json and sheet.png go, default: build/ingest/ in the project')
  p.add_argument('--env', action='append')
  p.set_defaults(func=cmd_ingest)

  p = sub.add_parser('tighten', help='shorten the long pauses inside each section of 04-takes.toml')
  p.add_argument('shotlist')
  p.add_argument('--takes-file')
  p.add_argument('--vertical', action='store_true', help='a 9:16-first script: cards over the face get a quiet beat')
  p.set_defaults(func=cmd_tighten)

  p = sub.add_parser('voices', help='waveform data and transcripts for the [PLAY] clips in the shot list')
  p.add_argument('shotlist')
  p.set_defaults(func=cmd_voices)

  p = sub.add_parser('guide', help='face cam safe-area overlay PNG for OBS')
  p.add_argument('-o', '--output', default=str(pathlib.Path(__file__).parent.parent / 'brand' / 'obs' / 'face-safe-area.png'))
  p.set_defaults(func=cmd_guide)

  p = sub.add_parser('capture', help='record a web page (.toml plan) or a terminal demo (.tape, via VHS) to ProRes in source/screen/')
  p.add_argument('plan', help='capture plan: .toml (url, hide, [[step]] hold/scroll_to/...) or a VHS .tape with an mp4 Output')
  p.add_argument('--project', help='project folder to write into (default: the one holding the plan, or this folder)')
  p.add_argument('-o', '--output', help='write this .mov instead of <project>/source/screen/<plan>.mov')
  p.add_argument('--fps', help='frame rate, like 23.976 (default: the plan, then the Resolve project, then the takes)')
  p.add_argument('--frames', help='also keep every frame as a PNG in this folder')
  p.set_defaults(func=cmd_capture)

  p = sub.add_parser('collage', help='word-board B-roll for sections with no footage (HyperFrames)')
  p.add_argument('shotlist')
  p.add_argument('--sections', help='comma list of section ids, default: every section with a broll angle')
  p.set_defaults(func=cmd_collage)

  p = sub.add_parser('site', help='save deepgram.com\'s Perfektta font and paper shapes into brand/site')
  p.set_defaults(func=cmd_site)

  p = sub.add_parser('sheet', help='print-ready shoot sheet, pass by pass')
  p.add_argument('shotlist')
  p.add_argument('-o', '--output', help='default: build/shoot-sheet.html in the project')
  p.add_argument('--notes', help='markdown notes for this video, default: source/sheet-notes.md in the project')
  p.set_defaults(func=cmd_sheet)

  p = sub.add_parser('prompter', help='the Elgato Prompter paste from a script, one chapter per spoken stretch')
  p.add_argument('script', help='a script.md, or a project folder (uses its script)')
  p.add_argument('-o', '--output', help='default: <project>/build/prompter.md, or <script>.prompter.md '
                 'beside a script outside a project')
  p.add_argument('--plain', action='store_true', help='words only, no time and cue lines, no playback stops')
  p.add_argument('--copy', action='store_true', help='also put the paste on the clipboard (macOS)')
  p.add_argument('--check', action='store_true', help='print a chapter report and write nothing')
  p.add_argument('--wpm', type=int, default=200, help='pace for the chapter times, default 200 words a minute')
  p.add_argument('--play-seconds', type=float, help='seconds allowed per playback, default 4 '
                 '(project.toml [prompter] play_seconds)')
  p.add_argument('--by', choices=('stretch', 'section'), help='a chapter per spoken stretch (default) or per '
                 'section, split only at playbacks. project.toml [prompter] by sets the default')
  p.set_defaults(func=cmd_prompter)

  p = sub.add_parser('transcribe', help='transcribe one recording, like an unscripted ramble, to markdown')
  p.add_argument('recording')
  p.add_argument('-o', '--output', help='default: source/00-transcript.md in a project, else <recording>.transcript.md')
  p.add_argument('--keyterm', action='append', help='a name to spell right, like a product (repeatable)')
  p.add_argument('--env', action='append', help='extra .env file to look for DEEPGRAM_API_KEY in')
  p.set_defaults(func=cmd_transcribe)

  p = sub.add_parser('transcript', help='read the cut back as text, to check that it flows')
  p.add_argument('shotlist')
  p.add_argument('--shorts', action='store_true', help='the shorts instead of the long cut')
  p.add_argument('--shorts-file')
  p.add_argument('--takes-file')
  p.add_argument('--takes')
  p.set_defaults(func=cmd_transcript)

  p = sub.add_parser('notes', help="your Resolve markers on a cut, with what sits under each, to fix one by one")
  p.add_argument('shotlist')
  p.add_argument('--timeline', help='part of the timeline name; default the last one')
  p.add_argument('--project', help='Resolve project name, default the project folder name')
  p.add_argument('--json', action='store_true')
  p.add_argument('--done', nargs='+', metavar='FRAME', help='remove these markers once their fixes are in')
  p.set_defaults(func=cmd_notes)

  p = sub.add_parser('status', help='which sections have real takes')
  p.add_argument('shotlist')
  p.add_argument('--takes-file')
  p.add_argument('--takes')
  p.set_defaults(func=cmd_status)

  p = sub.add_parser('master', help='upload master of a render: the whole mix at -14 LUFS, peaks under -1 dBTP')
  p.add_argument('renders', nargs='+')
  p.add_argument('-o', '--out', help='output file (one render only); default <name>-master.mp4 beside it')
  p.set_defaults(func=cmd_master)

  p = sub.add_parser('render-out', help='render the cut and the shorts from Resolve to <project>/export, then master them')
  p.add_argument('shotlist')
  p.add_argument('--timeline', help='render timelines whose name contains this; default: the newest 16x9 cut and every short')
  p.add_argument('--project', help='Resolve project name, default: the project folder name ("dgvt <id> <slug>" in an older project)')
  p.add_argument('--no-master', action='store_true', help='skip the -14 LUFS upload master')
  p.add_argument('--no-subtitles', action='store_true', help='skip the .srt written beside each master')
  p.set_defaults(func=cmd_render_out)

  p = sub.add_parser('init', help='your settings: name and title for the graphics, and where the folders are')
  for key, words in (('name', 'your name, as it goes on the lower third'), ('title', 'your title'),
                     ('company', 'company, default Deepgram'), ('handle', 'social handle for the outro, like @you'),
                     ('links', 'link on the outro, default developers.deepgram.com'),
                     ('photo', 'headshot on the end card speaker card, a portrait PNG'),
                     ('projects', 'projects folder'), ('archive', 'archive folder'),
                     ('music', 'music folder with music.toml, default the brand pack\'s')):
    p.add_argument(f'--{key}', help=words)
  p.add_argument('--yes', action='store_true', help='do not ask: keep current values for anything not passed')
  p.add_argument('--force', action='store_true', help='rewrite the file even when nothing changes')
  p.set_defaults(func=cmd_init)

  p = sub.add_parser('setup', help='first run on a new machine: motion packages and the brand pack')
  p.add_argument('--file', help='a brand kit media zip (devrel-brand-media.zip) you downloaded yourself')
  p.add_argument('--refresh', action='store_true', help='fetch the brand pack again even if one is here')
  p.set_defaults(func=cmd_setup)

  p = sub.add_parser('brand', help='the brand pack (official textures and props): status, fetch, publish')
  p.add_argument('action', choices=('status', 'fetch', 'publish'))
  p.add_argument('--file', help='fetch: unpack this zip (devrel-brand-media.zip) instead of downloading')
  p.set_defaults(func=cmd_brand)

  p = sub.add_parser('cues', help='open the cue block builder: every motion template live, its settings, the block to paste')
  p.add_argument('--port', type=int, default=8770)
  p.add_argument('--tab', default='popover', help='tab to open: bumpers, fullscreen, popover, extra (flows), colors')
  p.add_argument('--no-open', action='store_true', help='serve only, do not open Chrome')
  p.set_defaults(func=cmd_cues)

  p = sub.add_parser('doctor', help='is this machine ready: every tool, setting and file dgvt needs, with the fix for each')
  p.add_argument('--env', action='append', help='another .env file to look in for DEEPGRAM_API_KEY')
  p.add_argument('--no-resolve', action='store_true', help='skip the Resolve check (it needs Resolve open)')
  p.set_defaults(func=cmd_doctor)

  args = parser.parse_args(argv)
  try:
    args.func(args)
  except RuntimeError as error:
    sys.exit(f'error: {error}')
  # a command that worked on a project refreshes the index page, so it never goes stale
  touched = getattr(args, 'shotlist', None) or getattr(args, 'script', None)
  if touched and args.command not in ('status', 'transcript'):
    root = paths.find_root(pathlib.Path(touched).expanduser().resolve().parent)
    if root:
      # a project kept in a content repo is linked from the projects folder; index that folder, not the repo
      from . import projects
      home = projects.root_dir()
      linked = (home / paths.Project(root).name).resolve() == root
      _reindex(home if linked else root.parent, quiet=True)
