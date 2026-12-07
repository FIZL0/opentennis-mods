# F3 — Blender add-on: File > Export > HST mod (.zip)

Added tools/blender/hst_mod_addon.py, a Blender add-on. It adds File > Export > HST mod (.zip). It exports the open scene and makes a mod from it.

Export dialog options:

- mod.json: empty means the one next to the .blend, else a default one.
- Name.
- Hip height: 0 keeps the size.

What it does:

- Exports the open scene with makemod.export_open_blend, using the default glTF settings plus Custom Properties (for spring hair).
- Calls makemod.make, the same code as the makemod command.
- Errors: makemod's printed lines are captured.
  - FAIL lines (from check.py) and the PROBLEM line (from rerig or makemod's own checks) go to Blender's report line as errors.
  - WARN lines go to Blender's report line as warnings.
  - A popup, "The HST mod wasn't made", lists them with their "what to do" lines.
  - In background mode there is no popup. The rows are still built and kept in hst_mod_addon.last_popup.

Build the zip:

    python3 tools/makemod.py --addon-zip hst_mod_addon.zip

This makes one installable zip:

- hst_mod_addon/__init__.py is the add-on file.
- Beside it: tools/makemod.py, tools/rerig/rerig.py, tools/rerig/check.py, tools/psp2gltf/glb.py and standard/hst_skeleton.json, in the repo's own layout. rerig.py and check.py find their files unchanged.

The add-on also runs straight from the repo. It then finds tools/makemod.py one folder up.

## Decisions the brief left open, and why

- Output paths. makemod.make runs into a scratch folder; then only the picked zip is written, and the mod's folder beside it, so its mod.json can be edited. That folder replaces an earlier one only when that one is a mod (has a mod.json); a folder of that name that isn't a mod is left alone, with a warning. The spec review pointed out that writing straight into the picked folder could overwrite a zip of the mod's id or delete a folder of that name.
- Dialog options mod.json, Name and Hip height: they are the makemod command's own --mod, --name and --height. A mod.json next to the .blend is used, since that is how a modder sets donor, hand and voice without a terminal.
- Default ids. The temporary .glb is named after the picked zip. A default mod.json takes its id and name from the zip's name. Hero.zip gives id hero and name Hero.
- Legacy add-on zip, not an extension. It is a legacy add-on zip (Install from Disk), not a Blender extension with blender_manifest.toml. Blender 5.3 installs it with preferences.addon_install, and it needs no extension repository.
- One copy of makemod.py. Bundling copies makemod.py into the zip at build time. The source keeps one copy only. A test asserts the zipped makemod.py is byte-identical to tools/makemod.py.

## Checks run

- tests/test_blender_addon.py: 5 tests pass with /usr/bin/blender 5.3.0 headless (about 2 s). tests/test_makemod.py also still passes, 12 in all.
- A folder named like the mod beside the zip that isn't a mod is left as it is, and the zip is still made.
  - The test builds the zip with makemod.py --addon-zip.
  - It installs and enables the add-on in a throwaway Blender user folder. BLENDER_USER_SCRIPTS and the other user paths are set to a temp dir, so this machine's Blender settings are untouched.
  - It checks the menu entry is in File > Export.
  - It imports the test rig built from standard/hst_skeleton.json and runs the operator.
  - The zip holds mod.json and model/c00.glb. The costume passes check.py with no FAIL.
- A plain cube (no armature) is refused. The report line says "cube.glb has no armature". The popup rows hold the problem and its what-to-do line, with no traceback.
- The rig scaled x3 is refused with check.py's FAIL "Bip01 height" and the advice "Scale the character in Blender", in the popup rows.
- The add-on file run straight from the repo (`blender -b --python tools/blender/hst_mod_addon.py`) also exported the rig to a mod.

## Not verified

- The popup on screen. Blender in background mode shows no popups. A Blender window would open on the user's desktop, and there is no Xvfb here. The popup's draw function ran on a stand-in layout in the test, and its icons were checked as valid Blender icon names.
- The menu and dialog by hand in Blender's window, for the same reason.
- Blender on Windows or macOS.
- Blender versions other than 5.3.0. bl_info says 4.2 or newer, but that is untested.
- Spring hair custom properties through the add-on. The test rig has no spring joints.
- Module name clashes. glb, check and rerig go on Blender's sys.path under generic names. Another add-on with a module of the same name could clash. This is not changed, since rerig.py and check.py were outside this task's files.

## Next

Next: try the add-on by hand once in Blender's window (Install from Disk, then File > Export > HST mod (.zip)). Look at the popup on a bad scene.

- D1 (the guide) will walk modders through it.
