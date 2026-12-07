#!/bin/bash
# F5's on-screen check on the running Hyprland (0.57, Lua config), on a virtual monitor, without taking focus.
# usage: bash hypr-run.sh good|giant|nofaces   — screenshots in $F5_SCRATCH/hshots (default /tmp/f5-check)
# Before: hyprctl output create headless F5CHECK
#         hyprctl eval 'hl.window_rule({ name = "f5check", match = { class = "^blender$" }, workspace = "41 silent", no_initial_focus = true, focus_on_activate = false, suppress_event = "activate activatefocus fullscreen maximize" })'
# After:  hyprctl eval 'hl.window_rule({ name = "f5check", enabled = false })' ; hyprctl output remove F5CHECK
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(git -C "$HERE" rev-parse --show-toplevel)
S=${F5_SCRATCH:-/tmp/f5-check}
mode=$1
marks=$S/hmarks-$mode
out=$S/hout-$mode
H=$S/hhome-$mode
rm -rf "$marks" "$out" "$H"
mkdir -p "$marks" "$out" "$S/hshots"
cp $REPO/examples/starter/starter.blend $REPO/examples/starter/mod.json "$out/"
BLENDER_USER_CONFIG=$H/config /usr/bin/blender -b --factory-startup --python-expr "import bpy; bpy.context.preferences.view.show_splash=False; bpy.ops.wm.save_userpref()" > $S/hprefs-$mode.log 2>&1
bash "$HERE/hypr-launch.sh" $mode &
bl_pid=$!
waitfor() { for i in $(seq 300); do [ -f "$marks/$1" ] && return 0; sleep 0.2; done; echo "timeout $1"; return 1; }
waitfor menu && sleep 1 && grim -o F5CHECK $S/hshots/$mode-1-export-menu.png
waitfor browser && sleep 2 && grim -o F5CHECK $S/hshots/$mode-2-browser.png
touch "$marks/go"
waitfor exported
sleep 3
grim -o F5CHECK $S/hshots/$mode-3-after-export.png
kill $bl_pid  # the Blender this script started (exec keeps the pid), not any other
wait $bl_pid
ls -la "$out"
