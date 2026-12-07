# F2 — Starter, the example mod (examples/starter)

Added a small example mod called Starter. It is a Blender scene with a rig, body parts, one texture and face shapes. Anyone can copy it to make their own mod.

Build the scene again with:

    blender -b --factory-startup --python examples/starter/make_blend.py [-- OUT.blend]
    python3 examples/starter/make_blend.py [OUT.blend]

The second form finds Blender and runs the first.

![Starter in a doubles match](match.png)

## What is in it

- `examples/starter/make_blend.py`: the Blender script. It builds:
  - An armature, Starter_Rig, with the 54 bones from standard/hst_skeleton.json at bind pose. Z is up, the feet are at Z=0, the Front view faces the character, and the left side is at +X.
  - 19 separate body parts: Head, Hair, Neck, Torso, Shorts, and UpperArm, Forearm, Hand, Thigh, Calf, Sock, Shoe for both .L and .R.
  - Each part is skinned to nearby bones. The two closest bone segments are blended.
  - One material, Starter, with one 256 px texture, starter_texture.png. It is a 4x4 grid of colour tiles: skin, hair, shirt with a white band, shorts, sock, shoe with a white sole, eye, mouth. The spare tiles are grey checker. The texture is packed into the .blend.
  - The Head holds the eyes, brows and mouth. It has shape keys for the 9 face channels in standard §4a: blink_eye, and joy, anger, sorrow and doki for _eye and _mouth. Each moves its features in its own frame on the face surface.
- `examples/starter/starter.blend`: the output, about 230 KB, committed.
- `examples/starter/mod.json`: id `starter`, name `Starter`, donor 0 (Ashley, pc00). params.base and ai_row are 0, the hand is right, and face morph is on.
- `tests/test_example.py`: 3 tests.
  - Rebuilds the .blend with make_blend.py and runs makemod on it.
  - Runs makemod on the committed .blend.
  - For both, every check.py line is OK with no WARN. mod.json is kept. The zip holds mod.json and model/c00.glb, all 9 face channels, one image, one material and all 19 parts.
  - Opens the committed .blend in Blender and checks 54 bones, the packed texture, shape keys on the Head only, the lowest point at Z 0, and a top between 1.4 and 1.8 m.

## Decisions

- Donor 0. The skeleton has pc00's proportions.
- The head and hair are rigid. The limbs are blended. A modder can reshape a part and it follows its bone.
- The hand is a mitten: palm, a block for the fingers, and a thumb. It is weighted to the finger bones, so it curls around the grip.

## What failed on the way

- The first hair cap hid the eyebrows. It was cut lower.
- The first shoes floated under the ankles in the game's inspect view. They were made taller so they meet the socks.

## Checks run

- make_blend.py rebuilds starter.blend with Blender 5.3.0.
- `tools/makemod.py examples/starter/starter.blend --out DIR`: DONE, no WARN. check.py gives 12 OK lines. Bip01 height 0.828, lowest point of the feet 0.000, worst bone axis 0.0°.
- `check.py --face-sheet`: faces.png shows the neutral face, then each channel.

![The nine face channels](faces.png)

- opentennis `target/release/hst` with "Hot Shots Tennis (USA).iso" and `--inspect DIR --shot --shot-at 60`: loads, poses with the racket, and the log has no mod error.
- `hst` with the ISO and `--mod DIR --play --shot play.png --shot-at 8`: Starter is shown as 1P, upright, with the racket in hand, in a doubles match. Exit 0, no panic or error.
- `python3 -m pytest tests/test_example.py`: 3 passed, about 3 s.

## Not verified

- The zip through the game's Add mod menu. There is no command-line way to do it, same as F1. The folder loads with `--mod` and `--inspect`.
- Opening the .blend in the Blender window by a person. It was checked headless only: the test reads the scene, and a Workbench render of the saved file from the front (blender.png) shows it upright, textured, in its T pose. The interactive viewport itself was not opened.
- Blender versions before 5. make_blend.py turns on material nodes only when the material has none, which covers older Blender. This was not run.
- The court is plain grey in the match screenshot. The court is not part of this task.

## Next

- D1 (the guide) can point at examples/starter as the starting point to copy.
