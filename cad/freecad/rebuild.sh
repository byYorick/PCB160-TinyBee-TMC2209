#!/usr/bin/env bash
# Run in a separate config directory so FreeCAD preferences stay untouched.
set -euo pipefail
cd "$(dirname "$0")"

# Host Python can load Debian/FreeCAD 1.0 modules. Snap FreeCAD 1.1.x ships
# Python 3.12 inside the snap; its bin/python3 symlink points at a host
# interpreter that is often missing, and the snap cannot read /tmp or ~/.cache.
fc_mode=host
python="${FC_PYTHON:-}"
freecad_lib="${FREECAD_LIB:-}"
freecad_mod="${FREECAD_MOD:-}"
snap_python=""

host_python_candidates() {
    if [[ -n "${FC_PYTHON:-}" ]]; then
        printf '%s\n' "$FC_PYTHON"
        return
    fi
    printf '%s\n' /usr/bin/python3
    command -v python3 2>/dev/null || true
}

try_host() {
    local lib="$1" mod="$2" py
    [[ -e "$lib/FreeCAD.so" || -e "$lib/FreeCAD.pyd" ]] || return 1
    while IFS= read -r py; do
        [[ -n "$py" && -x "$py" ]] || continue
        if PYTHONPATH="$lib:$mod/Part${PYTHONPATH:+:$PYTHONPATH}" \
            "$py" -c 'import FreeCAD, Part, Spreadsheet, Import, Mesh, MeshPart' >/dev/null 2>&1; then
            python="$py"
            freecad_lib="$lib"
            freecad_mod="$mod"
            fc_mode=host
            return 0
        fi
    done < <(host_python_candidates)
    return 1
}

snap_root() {
    local root
    for root in /snap/freecad/current /var/lib/snapd/snap/freecad/current; do
        if [[ -e "$root/usr/lib/FreeCAD.so" ]]; then
            printf '%s\n' "$root"
            return 0
        fi
    done
    return 1
}

try_snap() {
    local root py
    command -v snap >/dev/null 2>&1 || return 1
    root=$(snap_root) || return 1
    for py in /usr/bin/python3.12 /usr/bin/python3; do
        if snap run --shell freecad.cmd -c "test -x $(printf %q "$py") && PYTHONPATH=$(printf %q "${root}/usr/lib:${root}/usr/Mod/Part") $(printf %q "$py") -c 'import FreeCAD, Part, Spreadsheet, Import, Mesh, MeshPart'" >/dev/null 2>&1; then
            snap_python="$py"
            freecad_lib="${FREECAD_LIB:-$root/usr/lib}"
            freecad_mod="${FREECAD_MOD:-$root/usr/Mod}"
            python="$py"
            fc_mode=snap
            return 0
        fi
    done
    return 1
}

if [[ -n "${FREECAD_LIB:-}" || -n "${FREECAD_MOD:-}" || -n "${FC_PYTHON:-}" ]]; then
    try_host "${FREECAD_LIB:-/usr/lib/freecad-python3/lib}" "${FREECAD_MOD:-/usr/share/freecad/Mod}" \
        || try_host "${FREECAD_LIB:-/usr/lib/freecad/lib}" "${FREECAD_MOD:-/usr/share/freecad/Mod}" \
        || try_snap \
        || { echo "FreeCAD Python modules are not importable with the given FREECAD_LIB/FREECAD_MOD/FC_PYTHON." >&2; exit 1; }
else
    try_host /usr/lib/freecad-python3/lib /usr/share/freecad/Mod \
        || try_host /usr/lib/freecad/lib /usr/share/freecad/Mod \
        || try_snap \
        || { echo "No usable FreeCAD Python found. Install FreeCAD 1.0 with system Python, or the FreeCAD 1.1 snap." >&2; exit 1; }
fi

if [[ "$fc_mode" == snap ]]; then
    work_root="${PCB160_FREECAD_TMP:-$HOME/snap/freecad/common}"
    mkdir -p "$work_root"
    work=$(mktemp -d "$work_root/pcb160-rebuild.XXXXXX")
else
    work=$(mktemp -d)
fi
export XDG_CACHE_HOME="$work/cache" XDG_CONFIG_HOME="$work/config" XDG_DATA_HOME="$work/data"
export PYTHONPATH="${freecad_lib}:${freecad_mod}/Part"
# Offscreen Qt can hang while opening this assembly in FreeCAD 1.1.
# Prefer the real display when one is available.
if [[ -z "${QT_QPA_PLATFORM:-}" ]]; then
    if [[ -n "${DISPLAY:-}" ]]; then
        QT_QPA_PLATFORM=xcb
    else
        QT_QPA_PLATFORM=offscreen
    fi
fi
export QT_QPA_PLATFORM
mkdir -p "$XDG_CACHE_HOME" "$XDG_CONFIG_HOME" "$XDG_DATA_HOME"

run_python() {
    if [[ "$fc_mode" == snap ]]; then
        local cmd arg
        cmd="export PYTHONPATH=$(printf %q "$PYTHONPATH")"
        cmd+=" XDG_CACHE_HOME=$(printf %q "$XDG_CACHE_HOME")"
        cmd+=" XDG_CONFIG_HOME=$(printf %q "$XDG_CONFIG_HOME")"
        cmd+=" XDG_DATA_HOME=$(printf %q "$XDG_DATA_HOME")"
        cmd+=" QT_QPA_PLATFORM=$(printf %q "$QT_QPA_PLATFORM")"
        cmd+="; cd $(printf %q "$PWD"); exec $(printf %q "$snap_python") -u"
        for arg in "$@"; do
            cmd+=" $(printf %q "$arg")"
        done
        snap run --shell freecad.cmd -c "$cmd"
    else
        "$python" -u "$@"
    fi
}

echo "Using FreeCAD Python ($fc_mode): $python"
run_python build.py "$work/native.FCStd"
run_python style.py "$work/native.FCStd" "$work/styled.FCStd" 2>"$work/qt.log" || { tail -30 "$work/qt.log"; exit 1; }
run_python verify.py "$work/styled.FCStd" | grep -v '^Adding snap-specific PYTHONPATH' | tee "$work/check.log"
cp "$work/styled.FCStd" PCB160_R01.FCStd
cp "$work/check.log" check.log
echo "Intermediate files and Qt log in $work"
