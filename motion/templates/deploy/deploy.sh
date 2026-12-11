#!/bin/sh
# Stage the gallery (page, MP4 previews, PNG stills; no MOV masters) and deploy it to Fly.
# The hosted page has no cue block builder: its live preview needs the official brand files,
# which stay off the web. The builder runs locally with `dgvt cues`.
# Run from anywhere: motion/templates/deploy/deploy.sh [extra fly deploy flags]
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
SRC="$HERE/../../renders/templates"
[ -f "$SRC/index.html" ] || { echo "no gallery at $SRC; run tools/render_all.py first" >&2; exit 1; }
BUILD=$(mktemp -d)
trap 'rm -rf "$BUILD"' EXIT
cp "$HERE/Dockerfile" "$HERE/Caddyfile" "$HERE/fly.toml" "$BUILD/"
mkdir "$BUILD/site"
(cd "$SRC" && find -L . -type f \( -name '*.html' -o -name '*.mp4' -o -name '*.png' \) -print0 \
  | xargs -0 -I{} rsync -R {} "$BUILD/site/")
python3 "$HERE/../tools/gallery.py" --public --out "$BUILD/site/index.html"
du -sh "$BUILD/site"
cd "$BUILD" && fly deploy --remote-only --ha=false "$@"
