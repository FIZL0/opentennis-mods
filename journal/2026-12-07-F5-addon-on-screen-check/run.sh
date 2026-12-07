#!/bin/bash
# usage: run.sh <mode good|giant> <scene .blend> ; screenshots land in $S/shots/<mode>-*.png
S=/home/ryha/.cache/claude-tmp/claude-1000/s/345737147154/scratchpad
REPO=/home/ryha/runs/opentennis-mods/s1
mode=$1
scene=$2
marks=$S/marks-$mode
out=$S/out-$mode
rm -rf "$marks" "$out" "$S/bhome-$mode"
mkdir -p "$marks" "$out" "$S/shots"
cp "$scene" "$out/"   # a copy: the export may write beside the .blend's folder
blend=$out/$(basename "$scene")
[ -f "$(dirname "$scene")/mod.json" ] && cp "$(dirname "$scene")/mod.json" "$out/"

unset WAYLAND_DISPLAY DISPLAY
export WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman
before=$(ls $XDG_RUNTIME_DIR | grep -E '^wayland-[0-9]+$' | sort)
sway -c $S/sway.conf > $S/sway-$mode.log 2>&1 &
sway_pid=$!
sock=
for i in $(seq 50); do
  sock=$(comm -13 <(echo "$before") <(ls $XDG_RUNTIME_DIR | grep -E '^wayland-[0-9]+$' | sort) | head -1)
  [ -n "$sock" ] && break
  sleep 0.2
done
sleep 0.5
echo "sway on $sock"
export WAYLAND_DISPLAY=$sock
H=$S/bhome-$mode
export BLENDER_USER_SCRIPTS=$H/scripts BLENDER_USER_CONFIG=$H/config BLENDER_USER_EXTENSIONS=$H/extensions BLENDER_USER_DATAFILES=$H/data
# a Blender that has been used before: no first-run splash (settings in $H only, not this machine's own)
/usr/bin/blender -b --factory-startup --python-expr "import bpy; bpy.context.preferences.view.show_splash=False; bpy.ops.wm.save_userpref()" > $S/prefs-$mode.log 2>&1
# the pointer on the browser's Export button, where a person's click leaves it (the popup opens at the pointer)
SWAYSOCK=$(ls $XDG_RUNTIME_DIR/sway-ipc.*.$sway_pid.sock) swaymsg seat - cursor set 1655 951
/usr/bin/blender --gpu-backend opengl "$blend" --python $S/drive.py -- "$REPO/hst_mod_addon.zip" "$out/$( [ $mode = good ] && echo Starter || echo Giant ).zip" $mode "$marks" > $S/blender-$mode.log 2>&1 &
bl_pid=$!

waitfor() { for i in $(seq 300); do [ -f "$marks/$1" ] && return 0; sleep 0.2; done; echo "timeout $1"; return 1; }
waitfor menu && sleep 1 && grim $S/shots/$mode-1-export-menu.png
waitfor browser && sleep 2 && grim $S/shots/$mode-2-file-browser.png
touch "$marks/go"
waitfor exported
sleep 3
grim $S/shots/$mode-3-after-export.png
sleep 5
grim $S/shots/$mode-4-later.png
sleep 1
kill $bl_pid
sleep 1
kill $sway_pid
wait
ls -la "$out"
