#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
: "${CAD_PYTHON:?Set CAD_PYTHON to the build123d environment Python executable}"
mkdir -p out
"$CAD_PYTHON" -u axis.py | tee out/build.log
"$CAD_PYTHON" -u portal.py | tee out/portal.log
"$CAD_PYTHON" -u check.py | tee out/check.log
"$CAD_PYTHON" -u access.py | tee out/access.log
python portal_load.py | tee out/portal_load.log
python portal_draw.py
python loads.py | tee out/loads.log
python clearance.py | tee out/clearance.log
python drawings.py | tee out/drawings.log
python blanks.py | tee out/blanks.log
python fasteners.py | tee out/fasteners.log
for view in z drive exploded profiles rear full; do
    VIEW=$view RES=96 SAMPLES=24 blender -b -t 2 -P render.py
done
python viewer.py
