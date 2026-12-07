# D8: the guide starts from the Starter for your body

The guide told a new modder to copy `examples/starter`, which is Ashley's body. Now it says to copy the folder for the character you play as, and it points at the add-on's Donor menu.

## What changed

- `MAKE-A-MOD.md`, Step 2: a table of each character to its folder (`examples/starter` or `examples/starter_<name>`). It says to open that .blend, and how to use the Donor menu (N over the 3D view, "HST mod" tab; also the export window). It says that later `starter.blend` and `examples/starter` mean the copy. The Name bullet now reads "the Starter you copied", and Step 4 says "your .blend". The troubleshooting row for "mod.json ... can't be read as JSON" now says "the `mod.json` you copied".
- `README.md`, "Make your own mod": a paragraph pointing at `examples/starter` and `examples/starter_<name>/` (one per body, 11 in all), the Donor menu, and a link to MAKE-A-MOD.md. The export-window line now says "mod.json, Name, Hip height and Donor".

## On-screen check

- Blender 5.3 in a headless sway desktop. Opened a copy of `examples/starter_lola/starter_lola.blend` with the add-on installed from `hst_mod_addon.zip`. The sidebar's HST mod tab showed "Donor: Lola". The sidebar was opened by script, not by pressing N.
- Export window, on screen: Blender 5.3 headless sway, a copy of `examples/starter` with the add-on installed. The export window was opened by script and cropped to the same area as before. It shows Donor: Ashley. `docs/images/blender-export-window.png` was retaken from it, and its alt text in README is updated. MAKE-A-MOD.md's Donor table has separate rows for Jun, Momoko and Kent, telling them to pick themselves in the Donor menu.
- Noticed: the line under the Donor menu is cut off at the default sidebar width ("Reshapes Starter_...and sets mod.json"). It is filed as a follow-up.

## Not verified

- Pressing N and clicking the Donor menu by hand (script-driven only).

## Next

Next: fix the cut-off line under the Donor menu ("Reshapes Starter_...and sets mod.json") so it reads whole at the default sidebar width, then rebuild `hst_mod_addon.zip`.
