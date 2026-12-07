# F1 — makemod: a Blender model to a ready mod folder and zip

Added tools/makemod.py. One command takes a .blend or a Blender-exported .glb, plus optional more costumes and a mod.json, and makes a mod folder and a zip:

    python3 tools/makemod.py MODEL.blend|MODEL.glb [more costumes] [--mod mod.json] [--out DIR] [--name NAME] [--height M]

The same runs under Blender's own Python: `blender -b --python tools/makemod.py -- …`

What it does:

- Exports a .blend headless with Blender, using the default glTF settings plus Custom Properties.
- Runs rerig.rerig and then check.check on each costume.
- Writes a default mod.json when none is given or found next to the first model.
- Copies face.json, racket.glb, motions.glb, voice*, and textures/ from beside the mod.json. Only json, glb, png, webp, tm2, wav and ogg files are copied.
- Writes DIR/<id>/ and DIR/<id>.zip. mod.json is at the top of the zip, and the zip has no folder entries.
- Prints problems as PROBLEM, FAIL or WARN lines. Each has a "what to do" line.

rerig.py's mat_quat no longer imports scipy. It uses numpy's Markley method, after an SVD to the nearest rotation, with the same signs as scipy.

## What was done and why

- Default donor: the HST character nearest in Bip01 height (from the characters in standard/hst_skeleton.json). params.base and ai_row are set to that donor. Hand is right, face morph is on. The id and name come from the file stem, with a trailing _cNN dropped. The brief left the default open. Picking the nearest height matches how package.py picks donors by body.
- An existing mod.json's costumes are replaced by the models made (model/c00.glb, model/c01, and so on). A NOTE is printed when they differed.
- Blender is found from the running Blender, then $BLENDER, then PATH, then the usual macOS and Windows install paths.
- The problem advice repeats the lines check.py prints. check.py was not among this task's files, so it was not changed to return structured results.

## Checks run

- tests/test_makemod.py: 6 tests pass (`python3 -m pytest tests/test_makemod.py`, about 1.3 s). The test builds a rig from standard/hst_skeleton.json (54 joints, one box per joint, all face channels as morph targets). It round-trips the rig through /usr/bin/blender 5.3.0 headless: import, export with defaults, save .blend.
  - The raw export FAILs check.py's root check and WARNs on feet (lowest point 1.244). This matches the brief.
  - makemod on the exported .glb and on the .blend gives costumes with no FAIL.
  - The zips hold only the allowed file types.
  - A bad mod.json and a model with no armature each give a plain message.
- mat_quat equals scipy's Rotation.from_matrix().as_quat() to 4.4e-16 over 20000 random rotations, including sign flips, scaled matrices (x1.3) and noisy matrices.
- makemod ran with scipy blocked (sys.modules['scipy'] = None), and also under `blender -b --python tools/makemod.py -- x.blend`. Both made the mod.
- In the game: opentennis target/release/hst with the HST ISO and `--inspect <built mod folder> --shot … --shot-at 60`. It loaded the mod and drew the test rig's boxes in the inspect pose, with the racket in hand. The log had no mod error.

## Not verified

- The zip through the game's Add mod (modfs::install_file). There is no command-line way to run it without a Rust harness built against hst-base, which is a full Bevy build. The zip rules it checks (allowed extensions, mod.json at top, no directory entries) are asserted by the test instead.
- Blender's bundled Python on Windows and macOS. This machine's Blender is the Arch package and uses the system Python, so "Blender's Python alone" was approximated by blocking scipy.
- Spring hair custom properties through the round trip. The test rig has no spring joints.

## Next

Next: run a built zip through the game's Add mod once someone is at the game (the folder already loads in `--inspect`).

- F2 (the Starter example .blend) builds on this command.
- D1 documents it.
