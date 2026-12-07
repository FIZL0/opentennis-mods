# R1: goal G1 (example mod) planned

Goal G1: "add an example mod that can be modified in blender. make it very easy for someone to make a mod. and have a simple guide."

## Tasks filed (plan add, priority normal)

- F1: tools/makemod.py, one command from a .blend or Blender-exported .glb plus mod.json to a mod folder and zip. Drops the scipy need in rerig.py.
- F2: examples/starter, the original "Starter" character on HST's skeleton, as a .blend plus make_blend.py. After F1.
- F3: tools/blender/hst_mod_addon.py, File > Export > HST mod (.zip). Uses F1's code. After F1.
- D1: MAKE-A-MOD.md guide, README link and stale-line fix, TUTORIAL.md link. After F2 and F3.

## Measured in R1 (Blender 5.3.0, /usr/bin/blender)

- Default glTF import and export keeps all 54 joints' local transforms (<0.0002 deg) and the game_space root.
- It writes vertices and inverse bind matrices in Y-up world space, and the root rotation as [0,0,-1,0]. check.py FAILs the root and warns on the feet.
- rerig.py on that export gives a file that passes check.py. So no export settings beyond defaults (Custom Properties on for spring hair).
- rerig.py's only scipy use is mat_quat (about line 128). Blender's Python has numpy, so the tools can run inside Blender.

## What failed

- A scratch script named inspect.py shadowed Python's inspect module. Renamed.

## Decisions

- Original character, because no game data may be committed.
- No Blender export settings and no hand fix-up: rerig repairs the export.
- Add-on included, because "very easy" means no terminal for the modder.

## Not verified

- Nothing was loaded in the game.
- Blender was tried only on 5.3.0 on Linux, with a synthetic one-triangle-per-joint rig (no textures, shape keys or edited bones).
