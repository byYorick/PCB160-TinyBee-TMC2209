#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
export XDG_CACHE_HOME="$work/cache" XDG_CONFIG_HOME="$work/config" XDG_DATA_HOME="$work/data"
export PYTHONPATH="${FREECAD_LIB:-/usr/lib/freecad-python3/lib}:${FREECAD_MOD:-/usr/share/freecad/Mod}/Part"
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-offscreen}"
python="${FC_PYTHON:-/usr/bin/python3}"
"$python" -u build.py
"$python" -u style.py out/native.FCStd out/PCB160_TinyBee.FCStd 2>"$work/qt.log" || { tail -30 "$work/qt.log"; exit 1; }
"$python" -u install.py 2>"$work/install.log" || { tail -30 "$work/install.log"; exit 1; }
