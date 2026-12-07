# F5: on-screen check of the Blender add-on's export (report line and error popup)

F3 skipped the check of the add-on's report line and error popup in a Blender window. This run did it, and fixed what the screen showed.

## What I did

- Task: run F3's skipped on-screen check. Blender with a window, install the add-on from the repo-root hst_mod_addon.zip, run File > Export > HST mod (.zip) on a good rig and on a rig Check fails, screenshot the report line and the error popup. Fix tools/blender/hst_mod_addon.py if the popup isn't plain words or doesn't fit.
- Where: not on the person's live Hyprland screen (grim only captures what is visible, and opening Blender there would cover their work). It ran in a headless sway desktop on this machine, sized like the person's monitor: 3840x2160 at scale 1.6 (2400x1350 points). Real Blender 5.3.0 window, OpenGL backend (the default Vulkan drew black frames under the software compositor). The add-on was installed with Install-from-Disk's operator from the repo-root zip, into a throwaway Blender settings folder; the person's own Blender settings were not touched.
- Scripts are in this folder: run.sh (sway), hypr-run.sh (Hyprland), hypr-launch.sh, drive.py, sway.conf. They find the repo with git and keep their files in $F5_SCRATCH (default /tmp/f5-check). Run with `bash run.sh good|giant|nofaces` (sway) and `bash hypr-run.sh good|giant|nofaces` (Hyprland; the steps to add and remove the virtual monitor and the window rule are in its header).
- Good rig: examples/starter/starter.blend. Failing rig: the same file scaled 3x. Check FAILs it (Bip01 height 2.483 m, HST 0.58–0.95).
- No-faces rig (`nofaces`): the starter rig with its shape keys removed. Check WARNs (face channels, blink_eye), nothing FAILs.
- Steps driven inside Blender: File > Export menu opened (it shows "HST mod (.zip)"); the export's file browser opened; its Export button pressed (file.execute in the browser). grim took a screenshot at each step.

## What the screen showed, and the fixes

All fixes are in tools/blender/hst_mod_addon.py.

1. Good rig: Starter.zip and its folder were written, but the status bar cut the middle out of the long success line ("HST mod saved: /home/……/out-good/starter"), so "in the game: Mods > Add mod, pick this file" was lost. Fix: the full paths go in an earlier report (Info editor, console). The last report, the one the status bar shows, is short: "HST mod saved as Starter.zip. In the game: Mods > Add mod, pick this file. Its folder: starter, beside it."
2. Failing rig: Blender opened its own "Report: Error" box right over the add-on's popup "The HST mod wasn't made", hiding half of it. WARNING-level reports did not help: Blender still opened its box ("Report: Warning"), because it does so for a cancelled operator with any warning or error. Fix: the failure lines are reported at INFO level, so the add-on's popup is the only one. The status bar shows "The HST mod wasn't made: <headline>".
3. The popup's "what to do" told a Blender user to "give --height 0.8", a makemod.py command-line option. Fix: for_blender() rewrites makemod's command-line wording into Blender's:
   - "set Hip height to 0.8 m in the export's options"
   - "run this again" becomes "export again"
   - "run this again with --mod" becomes "export again with it picked as mod.json in the export's options"
   - "give another --out" becomes "pick another folder"
   - "the FAIL lines above" becomes "the problems above"

After the fixes there is one popup, opened at the pointer (placed where the Export button is), about 870 of 2400 points wide, inside the screen, all in plain words. Screenshots: 1-export-menu-and-browser.jpg, 2-good-rig-report-line.png, 3-failing-rig-popup.jpg, 4-failing-rig-popup-closeup.png.

## Warnings: Blender's own report box

Run `bash run.sh nofaces` on the sway desktop: the mod was made, and Blender opened its own "Report: Warning" box listing the warnings. Before the fix the box had no "what to do". Fix in tools/blender/hst_mod_addon.py: _with_todo() takes each FAIL or WARN line with the "what to do" lines under it, and each warning's "what to do" is now reported as the next row. The failure popup also used to take every "what to do" line, also those under warnings, as if it belonged to a FAIL. Screenshot: 7-warnings-report-box.jpg. The status bar's last line is still "HST mod saved as …".

- hst_mod_addon.zip at the repo root was rebuilt with `python3 tools/makemod.py --addon-zip hst_mod_addon.zip`.
- tests/test_blender_addon.py was updated: the operator now returns CANCELLED with INFO reports instead of raising on an ERROR report. New asserts check the Blender wording and that no "--" appears in popup rows.
- New test test_warnings_come_with_what_to_do in tests/test_blender_addon.py; `python3 -m pytest tests/test_blender_addon.py`: 12 passed. hst_mod_addon.zip rebuilt again.

## Tried and failed

- Vulkan backend: black screenshots. Switched to OpenGL.
- wtype Return to press Export in the browser: nothing happened (headless desktop, no keyboard focus). Export was pressed from inside Blender instead.
- `swaymsg seat - cursor set`: no effect (no pointer device). Blender's window.cursor_warp was used instead.

## Then on the person's own Hyprland desktop

With the fixed add-on, both runs were repeated in the person's running Hyprland session (0.57.2), on a virtual monitor added for the check (`hyprctl output create headless F5CHECK`: 1920x1080 at scale 1.6, so only 1200x675 points, a harder fit than their real screen). A temporary window rule, the same kind as the partyboard test rule in their local.lua, kept Blender on workspace 41 there and stopped it taking focus (`hyprctl eval 'hl.window_rule({ name = "f5check", match = { class = "^blender$" }, workspace = "41 silent", no_initial_focus = true, ... })'`). Scripts: hypr-run.sh, hypr-launch.sh.
- Failing rig: one popup, inside the window, plain words; status bar "The HST mod wasn't made: The game would refuse this mod (the problems above)." (5-hyprland-failing-rig-popup.jpg)
- Good rig: Starter.zip and its folder written; status bar "HST mod saved as Starter.zip. In the game: Mods > Add mod, pick this file. Its folder: starter, beside it." shown whole. (6-hyprland-good-rig-report-line.jpg)
- The person's visible screen kept its windows and focus throughout (checked with a grim of DP-1 during the run; that picture showed their own windows, so it was deleted, not kept).
- Put back afterwards: the rule turned off (`enabled = false`), the virtual monitor removed (`hyprctl output remove F5CHECK`), no Blender left running.
- The window rule was turned off with `enabled = false`: a runtime rule, so it does not survive a Hyprland config reload and is in no config file.

## Not verified

- **Real mouse clicks** on the menus and the Export button: Blender's own operators drove them instead (file.execute in the browser, cursor_warp for the pointer), as the virtual monitors have no input devices.
- **The person's real 2400x1350-point monitor** itself: covered by the sway desktop of that size and the smaller Hyprland virtual monitor, not by opening Blender on their visible screen.

## Next

Next: none; the check is done. A real mouse click was not tried (see Not verified).
