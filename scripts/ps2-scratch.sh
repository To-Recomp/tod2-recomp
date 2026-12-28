#!/usr/bin/env bash
# Scratch test build of a PS2 release from the player's disc image, through ps2recomp's scripts/scratch-build.sh.
#
#   scripts/ps2-scratch.sh RELEASE ISO [--work DIR] [--jobs N] [--no-build]
#   RELEASE: ps2-jp   (config/RELEASE.cfg)
#
# DIR defaults to /var/tmp/tod2-RELEASE. Then run it:  DIR/build/gen/game_run DIR/gen/EXE --iso ISO --headless --timeout 60 ...
# Nothing game-derived is written inside the repositories. Delete DIR when finished.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ps2recomp="${PS2RECOMP:-$here/../ps2recomp}"
[ $# -ge 2 ] || { sed -n '2,9p' "${BASH_SOURCE[0]}" >&2; exit 2; }
release="$1" iso="$2"; shift 2
work="/var/tmp/tod2-$release"
rest=()
while [ $# -gt 0 ]; do
  case "$1" in
    --work) work="$2"; shift 2 ;;
    *) rest+=("$1"); shift ;;
  esac
done
[ -f "$here/config/$release.cfg" ] || { echo "no config/$release.cfg" >&2; exit 2; }
exec "$ps2recomp/scripts/scratch-build.sh" --work "$work" --iso "$iso" --config "$here/config/$release.cfg" "${rest[@]}"
