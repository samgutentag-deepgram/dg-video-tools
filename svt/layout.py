"""Put a rectangle of a source clip into a rectangle of a vertical timeline.

Resolve's transform units, measured on 21.1 with a 1080x1920 scaleToCrop timeline,
1080p and 4K sources (docs: none):
  - the clip is first fit-scaled to cover the frame: the "fit image", fw x fh
  - Crop*  masks the fit image, in fit-image pixels, before zoom. It does not move it
  - Zoom   scales about the fit image's center
  - Pan    moves right, 1 unit = fw / timeline width pixels, whatever the zoom
  - Tilt   moves up,    1 unit = fh / timeline height pixels, whatever the zoom
"""


def fit_scale(src_w, src_h, fmt):
  return max(fmt['width'] / src_w, fmt['height'] / src_h)


def choose_rect(src_w, src_h, aspect, focus=(0.5, 0.5), tight=1.0, content=(0.0, 0.0, 1.0, 1.0)):
  """The source rectangle with `aspect` (w/h), as large as fits inside `content`
  (fractions of the frame, for recordings inset on a desktop), shrunk by `tight`,
  centered on `focus` as far as the content box allows."""
  cx0, cy0, cx1, cy1 = (content[0] * src_w, content[1] * src_h, content[2] * src_w, content[3] * src_h)
  cw, ch = cx1 - cx0, cy1 - cy0
  w = min(cw, ch * aspect) / tight
  h = w / aspect
  x = min(max(focus[0] * src_w - w / 2, cx0), cx1 - w)
  y = min(max(focus[1] * src_h - h / 2, cy0), cy1 - h)
  return x, y, w, h


def place_rect(item, src_w, src_h, rect, target, fmt):
  """Transform `item` so source `rect` (x, y, w, h in source pixels) fills `target`
  (x, y, w, h in timeline pixels), masked to it."""
  tlw, tlh = fmt['width'], fmt['height']
  s = fit_scale(src_w, src_h, fmt)
  fw, fh = src_w * s, src_h * s
  x, y, w, h = rect
  tx, ty, tw, th = target
  zoom = tw / (w * s)
  cu = (x + w / 2) * s - fw / 2
  cv = (y + h / 2) * s - fh / 2
  pan = (tx + tw / 2 - tlw / 2 - zoom * cu) * tlw / fw
  tilt = (tlh / 2 + zoom * cv - (ty + th / 2)) * tlh / fh
  props = {
    'ZoomX': zoom, 'ZoomY': zoom, 'Pan': pan, 'Tilt': tilt,
    'CropLeft': max(0.0, x * s), 'CropRight': max(0.0, fw - (x + w) * s),
    'CropTop': max(0.0, y * s), 'CropBottom': max(0.0, fh - (y + h) * s),
  }
  for key, value in props.items():
    item.SetProperty(key, value)
  return props


def clip_size(clip):
  try:
    width, height = (int(v) for v in clip.GetClipProperty('Resolution').split('x'))
    return width, height
  except (ValueError, AttributeError):
    return None


def frame_item(item, target, fmt, framing):
  """Fill `target` with the part of the clip `framing` points at."""
  size = clip_size(item.GetMediaPoolItem())
  if not size:
    return None
  aspect = target[2] / target[3]
  rect = choose_rect(*size, aspect, focus=(framing.get('focus_x', 0.5), framing.get('focus_y', 0.5)),
                     tight=framing.get('zoom', 1.0), content=framing.get('content', (0, 0, 1, 1)))
  return place_rect(item, *size, rect, target, fmt)
