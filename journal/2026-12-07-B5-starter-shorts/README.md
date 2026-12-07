# B5: no skin through the Starter's shorts

In the game's v2.2.0 `--inspect` view, Starter (Lola) showed a patch of bare thigh above its left shorts leg, at the hip, in the idle pose. The fix stops the skin from showing through the shorts.

![Starter (Lola) on main, with bare thigh above the left shorts leg](before_lola.png)

## Reproduced

- Downloaded the released OpenTennis v2.2.0 (`opentennis-linux-x86_64` from the GitHub release).
- Made a mod from `examples/starter_lola/starter_lola.blend` with `tools/makemod.py`.
- Ran the game with the HST ISO, `--inspect <mod folder> --shot X.png --shot-at 60`, under `gamescope --backend headless`. HOME and XDG_* pointed at a scratch folder.
- The picture shows the skin above the shorts.

## Cause

- In `examples/starter/make_blend.py`, the bare thigh tube (Thigh.L and Thigh.R) started at the hip joint. Its rounded top reached about 6 cm above the joint, inside the shorts' hips part.
- The hips follow the pelvis. The thigh follows the leg.
- In the idle pose the leg swings forward. The top of the thigh then pokes out through the hips.

## What changed

- `examples/starter/make_blend.py`: the bare thigh now starts 30% of the way down from hip to knee. That puts it inside the shorts leg, which reaches 45% down. Its rounded top is smaller.
- `examples/starter/make_blend.py`: the shorts legs now start 3 cm below the hip joint, not 6 cm. Their tops are rounder, so they reach up into the hips. No gap opens when the leg swings.
- Rebuilt all 11 Starter .blend files with `python3 examples/starter/make_blend.py --all`.
- `tests/test_example.py`: new test `test_bare_thigh_stays_inside_the_shorts_leg`, run for each Starter. The thigh's top must be above the shorts' hem. It must also be at least a quarter of the way down from the hip joint to the hem.
- On main the test failed for all 11. For Lola the thigh top was at 1.004 m and the hip joint at 0.946 m. After the fix it passes for all 11.

## Tried and failed

- The first version of the test wanted a fixed 8 cm below the hip joint. That is too much for small bodies. JJ's hip joint is at 0.46 m. The margin is now relative to the body.

## After

![Starter (Lola) after the fix, no skin above the shorts](after_lola.png)

![Starter (Ashley), after the fix](after_ashley.png)

![Starter (JJ), the smallest body, in a wide stance, after the fix](after_jj.png)

- The other 8 Starters (in order Cody, Kaito, Carol, Big Chief, Miranda, Will, Gloria, Suzuki), same command, `after_other8.png` (a cropped strip): no skin through the shorts in any of them. So all 11 were looked at in the game.

![The other 8 Starters after the fix, cropped strip](after_other8.png)

Each one was made with the same command as before. No skin shows through the shorts in any of them.

## Checks

- The whole test gate `python3 -m pytest -q tests` passed, 98 tests.

## Not verified

- Poses other than the inspect view were not looked at, such as the swings in a match.
- The Mods menu preview was not opened. Released builds ignore `HST_KEYS` and `HST_MENU`. The `--inspect` view uses the same model.

## Notes for next time

- Running the released binary, even with only `--help`, copies saved files from `~/.local/share/hst` into the folder beside the binary. One of them is a token file. Set HOME and XDG_DATA_HOME to a scratch folder first. The copies were deleted here. The originals were not touched.

## Next

Next: None needed. If a swing pose still shows skin, lower the thigh start further.
