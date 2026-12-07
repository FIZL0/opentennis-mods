#!/bin/bash
# started by Hyprland (dispatch exec): Blender with the add-on test's own settings folder; exec keeps the pid
S=/home/ryha/.cache/claude-tmp/claude-1000/s/345737147154/scratchpad
REPO=/home/ryha/runs/opentennis-mods/s1
mode=$1
out=$S/hout-$mode
H=$S/hhome-$mode
export BLENDER_USER_SCRIPTS=$H/scripts BLENDER_USER_CONFIG=$H/config BLENDER_USER_EXTENSIONS=$H/extensions BLENDER_USER_DATAFILES=$H/data
name=$( [ $mode = good ] && echo Starter || echo Giant )
echo $$ > $S/hpid-$mode
exec /usr/bin/blender --gpu-backend opengl "$out/starter.blend" --python $S/drive.py -- "$REPO/hst_mod_addon.zip" "$out/$name.zip" $mode "$S/hmarks-$mode" > $S/hblender-$mode.log 2>&1
