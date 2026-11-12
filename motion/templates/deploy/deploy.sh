#!/bin/sh
# Stage the gallery (page, MP4 previews, PNG stills; no MOV masters) and deploy it to Fly.
# The templates themselves go to live/, for the cue block builder's live preview.
# LIVE=<templates folder> picks which checkout's templates ship (default: this one).
# Run from anywhere: motion/templates/deploy/deploy.sh [extra fly deploy flags]
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
SRC="$HERE/../../renders/templates"
LIVE="${LIVE:-$HERE/..}"
[ -f "$SRC/index.html" ] || { echo "no gallery at $SRC; run tools/render_all.py first" >&2; exit 1; }
BUILD=$(mktemp -d)
trap 'rm -rf "$BUILD"' EXIT
cp "$HERE/Dockerfile" "$HERE/Caddyfile" "$HERE/fly.toml" "$BUILD/"
mkdir "$BUILD/site"
(cd "$SRC" && find -L . -type f \( -name '*.html' -o -name '*.mp4' -o -name '*.png' \) -print0 \
  | xargs -0 -I{} rsync -R {} "$BUILD/site/")
# the templates, without masters, render state or tooling. Links inside the folder stay links;
# links out of it (brand textures, props, fonts) are copied in. Media links other than the
# bundled samples point at someone's own files, so they stay home.
rsync -a --copy-unsafe-links --exclude retired --exclude tools --exclude deploy --exclude .hyperframes \
  --exclude '*.md' --exclude 'assets/music' --exclude '*.mov' --include '*/media/sample*' --exclude '*/media/*' \
  "$LIVE/" "$BUILD/site/live/"
du -sh "$BUILD/site" "$BUILD/site/live"
cd "$BUILD" && fly deploy --remote-only --ha=false "$@"
