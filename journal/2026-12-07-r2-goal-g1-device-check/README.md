# R2: is goal G1 met?

Not yet. None of it is on GitHub: a modder who downloads the repo gets no guide, example or add-on (publishing is your choice).

Goal G1 (R2): "add an example mod that can be modified in blender. make it very easy for someone to make a mod. and have a simple guide."

## Verdict

Judged on Linux and Windows only, without the game's menus (see Not verified).

- Example mod that can be edited in Blender: met (locally).
- Simple guide: met, with small errors.
- Very easy: not yet. The guide has a terminal command. Export (B1) can delete the modder's own files, already queued. Nothing is published.

## Missing

- F4: the add-on zip is committed at the root, so no terminal command is needed. Step 1 becomes Blender's Install from Disk.
- D4: fix the guide's game name, the `hst` command and the bald-character step.
- T1: publish check. Blocks until a person chooses to publish.
- B1: export can delete a modder's own files. Already queued as critical before this check.

## Checked

Linux desktop (this machine, Blender 5.3.0):

- `git archive` of the branch stood in for Download ZIP.
- Ran the guide's add-on command.
- A headless script installed the add-on, copied examples/starter, repainted the shirt square magenta, scaled Head 1.3, set id my_hero, and exported.
- The zip held mod.json and model/c00.glb. The modder's own files were kept. This run followed the guide's safe path (folder `my_work`, id `my_hero`, zip saved beside `starter.blend`), so it does not exercise B1, where the folder is named like the id. B1 was not retried.
- Released HST v2.2.0 (Linux) with `--inspect --shot` showed the magenta shirt and the bigger head. No hair was visible: the head swallowed it.
- The thighs poke through the top of the shorts a little in that pose. This is cosmetic and not filed.

Windows (Server 2025 VM, portable Blender 5.3.0):

- Same steps, with the guide's PowerShell command and the path changed to the portable Blender.
- The add-on was built, installed, and the export gave the same zip.
- Released v2.2.0 Windows exe loaded the mod folder with `--inspect --shot`. Exit 0, no errors. The picture was black (software graphics).
- The VM was put back: files and scheduled task removed, VM stopped.

## What failed

- Clicking through the game's menus on a hidden sway screen. wtype, swaymsg cursor and xdotool input did not reach the game. The release did not act on its HST_KEYS scripted keys, so the title screen was never passed.
- Running the Windows exe from ssh crashed (no desktop for a window). A scheduled task in the signed-in session worked.
- Note for later sessions: the released game run from a new folder copies the player's saved settings (and, on first run, the mod store token file) from ~/.local/share/hst next to itself. Set HOME to a scratch folder. The originals were untouched.

## Not verified

- In-game Mods > Add mod, Reload and Remove, and the character on the Character Selection screen (menu input could not be driven).
- The Mac (ssh to mba timed out, tried again before finishing). The guide's Mac command is untried. "Apple Silicon only" in D4 comes from the release page.
- Steam Deck (ssh timed out, tried again before finishing).
- Playing a mod on iPhone, Android, web or handhelds. Mods are made on a computer; not driven.
- Seeing the mod rendered on Windows (black picture).
- Clicking through Blender's window by hand (operators were run directly instead).

Next: do the queued tasks, then publish.
