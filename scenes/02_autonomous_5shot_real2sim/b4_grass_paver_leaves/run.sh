#!/bin/zsh
# ./run.sh [output stem] [resolution percentage] [Cycles samples] [save scene and offset camera]
set -eu
cd "${0:A:h}"
export LABEL="${1:-rebuild}" SIZE="${2:-100}" SPP="${3:-32}" SAVE="${4:-1}"
if [[ "$LABEL" != [A-Za-z0-9]* || "$LABEL" == */* ]]; then
    print -u2 "Supply a base file name without directory components."
    exit 2
fi
if ! blender -b -t 5 --factory-startup --python-exit-code 1 --python scene.py > "$LABEL.log" 2>&1; then
    tail -30 "$LABEL.log" >&2
    exit 1
fi
tail -15 "$LABEL.log"
