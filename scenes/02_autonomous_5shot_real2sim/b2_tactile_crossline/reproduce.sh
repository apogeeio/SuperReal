#!/bin/zsh
# Build and render in this directory. Requires Blender 5.2+, NumPy and OpenCV.
set -eu
cd "${0:A:h}"
python3 quarry.py
python3 enamel.py
blender -b --factory-startup -t 6 --python-exit-code 2 -P build.py -- cycles 12 100 write
python3 camera.py cycles.png final.png
blender -b B2_crossline.blend -t 6 --python-exit-code 2 -P verify.py
python3 camera.py side_cycles.png side.png
python3 camera.py detail_cycles.png detail.png
