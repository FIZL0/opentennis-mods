#!/bin/bash
# F5's on-screen check in a headless sway desktop the size of the person's monitor (3840x2160 at scale 1.6).
# usage: bash run.sh good|giant|nofaces [scene.blend]   (default scene: examples/starter/starter.blend)
#   good: as it is; giant: scaled 3x (check.py FAILs it); nofaces: shape keys removed (check.py WARNs, no FAIL)
# Screenshots land in $F5_SCRATCH/shots/<mode>-*.png (default /tmp/f5-check). Needs sway, grim, /usr/bin/blender.
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(git -C "$HERE" rev-parse --show-toplevel)
S=${F5_SCRATCH:-/tmp/f5-check}
mode=$1
scene=${2:-$REPO/examples/starter/starter.blend}
marks=$S/marks-$mode
out=$S/out-$mode
H=$S/bhome-$mode
rm -rf "$marks" "$out" "$H"
mkdir -p "$marks" "$out" "$S/shots"
cp "$scene" "$out/"   # a copy: the export writes beside it
blend=$out/$(basename "$scene")
[ -f "$(dirname "$scene")/mod.json" ] && cp "$(dirname "$scene")/mod.json" "$out/"

unset WAYLAND_DISPLAY DISPLAY
export WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman
before=$(ls $XDG_RUNTIME_DIR | grep -E '^wayland-[0-9]+$' | sort)
sway -c "$HERE/sway.conf" > $S/sway-$mode.log 2>&1 &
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
# Blender's settings in $H only, not this machine's own; a Blender used before: no first-run splash
export BLENDER_USER_SCRIPTS=$H/scripts BLENDER_USER_CONFIG=$H/config BLENDER_USER_EXTENSIONS=$H/extensions BLENDER_USER_DATAFILES=$H/data
/usr/bin/blender -b --factory-startup --python-expr "import bpy; bpy.context.preferences.view.show_splash=False; bpy.ops.wm.save_userpref()" > $S/prefs-$mode.log 2>&1
# OpenGL: Vulkan draws black frames under the software compositor
/usr/bin/blender --gpu-backend opengl "$blend" --python "$HERE/drive.py" -- "$REPO/hst_mod_addon.zip" "$out/${mode^}.zip" $mode "$marks" > $S/blender-$mode.log 2>&1 &
bl_pid=$!

waitfor() { for i in $(seq 300); do [ -f "$marks/$1" ] && return 0; sleep 0.2; done; echo "timeout $1"; return 1; }
waitfor menu && sleep 1 && grim $S/shots/$mode-1-export-menu.png
waitfor browser && sleep 2 && grim $S/shots/$mode-2-file-browser.png
touch "$marks/go"
waitfor exported
sleep 3
grim $S/shots/$mode-3-after-export.png
kill $bl_pid
wait $bl_pid
kill $sway_pid
wait $sway_pid
ls -la "$out"
