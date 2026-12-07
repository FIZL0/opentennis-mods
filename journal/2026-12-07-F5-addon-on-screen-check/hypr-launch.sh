#!/bin/bash
# Blender for hypr-run.sh, with its own settings folder (not this machine's own)
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(git -C "$HERE" rev-parse --show-toplevel)
S=${F5_SCRATCH:-/tmp/f5-check}
mode=$1
out=$S/hout-$mode
H=$S/hhome-$mode
export BLENDER_USER_SCRIPTS=$H/scripts BLENDER_USER_CONFIG=$H/config BLENDER_USER_EXTENSIONS=$H/extensions BLENDER_USER_DATAFILES=$H/data
exec /usr/bin/blender --gpu-backend opengl "$out/starter.blend" --python "$HERE/drive.py" -- "$REPO/hst_mod_addon.zip" "$out/${mode^}.zip" $mode "$S/hmarks-$mode" > $S/hblender-$mode.log 2>&1
