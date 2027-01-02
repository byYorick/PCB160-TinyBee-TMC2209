#!/usr/bin/env bash
# Run in a separate config directory so FreeCAD preferences stay untouched.
set -euo pipefail
cd "$(dirname "$0")"
work=$(mktemp -d)
export XDG_CACHE_HOME="$work/cache" XDG_CONFIG_HOME="$work/config" XDG_DATA_HOME="$work/data"
export PYTHONPATH="${FREECAD_LIB:-/usr/lib/freecad-python3/lib}:${FREECAD_MOD:-/usr/share/freecad/Mod}/Part"
export QT_QPA_PLATFORM="${QT_QPA_PLATFORM:-offscreen}"
python="${FC_PYTHON:-/usr/bin/python3}"
"$python" -u build.py "$work/native.FCStd"
"$python" -u style.py "$work/native.FCStd" "$work/styled.FCStd" 2>"$work/qt.log" || { tail -30 "$work/qt.log"; exit 1; }
"$python" -u verify.py "$work/styled.FCStd" | tee "$work/check.log"
cp "$work/styled.FCStd" PCB160_R01.FCStd
cp "$work/check.log" check.log
echo "Intermediate files and Qt log in $work"
