#!/bin/bash
# usage: hypr-run.sh good|giant  — on the person's Hyprland, on workspace 41 of the virtual monitor F5CHECK
S=/home/ryha/.cache/claude-tmp/claude-1000/s/345737147154/scratchpad
REPO=/home/ryha/runs/opentennis-mods/s1
mode=$1
marks=$S/hmarks-$mode
out=$S/hout-$mode
H=$S/hhome-$mode
rm -rf "$marks" "$out" "$H"
mkdir -p "$marks" "$out" "$S/hshots"
cp $REPO/examples/starter/starter.blend $REPO/examples/starter/mod.json "$out/"
BLENDER_USER_CONFIG=$H/config /usr/bin/blender -b --factory-startup --python-expr "import bpy; bpy.context.preferences.view.show_splash=False; bpy.ops.wm.save_userpref()" > $S/hprefs-$mode.log 2>&1
bash $S/hypr-launch.sh $mode &
bl_pid=$!
waitfor() { for i in $(seq 300); do [ -f "$marks/$1" ] && return 0; sleep 0.2; done; echo "timeout $1"; return 1; }
waitfor menu && sleep 1 && grim -o F5CHECK $S/hshots/$mode-1-export-menu.png
waitfor browser && sleep 2 && grim -o F5CHECK $S/hshots/$mode-2-browser.png && grim -o DP-1 $S/hshots/$mode-2-person-screen.png
touch "$marks/go"
waitfor exported
sleep 3
grim -o F5CHECK $S/hshots/$mode-3-after-export.png
hyprctl clients | grep -B2 -A12 "class: blender" | grep -E "pid|workspace|title"
kill $bl_pid  # the Blender this script started (exec keeps the pid), not any other
wait $bl_pid
sleep 2
ls -la "$out"
