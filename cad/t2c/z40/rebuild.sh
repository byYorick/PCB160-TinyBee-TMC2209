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
python y_maps.py | tee out/y_load.log
python y_sheet.py
"$CAD_PYTHON" -u y_check.py | tee out/y_check.log
"$CAD_PYTHON" -u drive_check.py | tee out/drive_check.log
python loads.py | tee out/loads.log
python clearance.py | tee out/clearance.log
python drawings.py | tee out/drawings.log
python blanks.py | tee out/blanks.log
python fasteners.py | tee out/fasteners.log
"$CAD_PYTHON" -u screw_audit.py | tee out/screw_audit.log
python screw_report.py | tee out/screw_report.log
for view in z drive exploded profiles rear full xdrive ydrive ybase ymount; do
    VIEW=$view RES=96 SAMPLES=24 blender --python-exit-code 1 -b -t 2 -P render.py
done
montage out/z.png out/drive.png -tile 2x1 -geometry +0+0 -quality 91 out/pair.jpg
python viewer.py
