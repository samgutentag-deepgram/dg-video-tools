#!/bin/sh
# Make template folders with the shared assets link:  sh motion/templates/tools/new.sh outro/my-style ...
# To start a new style from an old one, copy its index.html into the new folder afterwards.
cd "$(dirname "$0")/.." || exit 1
for t in "$@"; do
  mkdir -p "$t"
  [ -e "$t/assets" ] || ln -s ../../assets "$t/assets"
done
