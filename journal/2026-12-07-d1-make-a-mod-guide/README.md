# D1 — make-a-mod guide: a one-page first mod

Added MAKE-A-MOD.md, a one-page guide for someone who has never made a mod. They copy examples/starter, change the colours, shape or name, export a zip from Blender, and load it in Hot Shots Tennis Rust. No coding is needed.

- A link to it is at the top of README.md.
- standard/TUTORIAL.md links to it.
- README's Add mod path now reads Mods → Installed → Add mod. The stale line "The remaster has no mod loader yet" was already removed by D2.

## What was done and why

- The add-on zip is made with one terminal command, run by Blender's own Python (tools/makemod.py with --addon-zip). No download of the add-on is published, so a terminal can't be avoided. Windows, Mac and Linux each get a line.
- Blender 5 or newer. The example was saved with 5.3.
- The guide says to save the zip beside starter.blend, and not to name the work folder like the mod's id. This is because of the export bug filed below.
- The game menu wording ("Mods > Installed tab > Add mod", Reload, Remove) and the fact that the same id with a changed mod.json installs a second copy come from reading the opentennis source.

## Failed on the way

- The first draft swapped the texture with Image > Replace. Blender greys that out while the picture is packed in the .blend, as Starter's is. The guide now says Save As, edit the PNG, Reload, then Pack.
- The first headless run saved the zip one folder up. The export then deleted the copied example folder. This is the bug filed as B1 (critical): export removes a mod folder that holds the modder's own files. The guide warns about it in step 4 until B1 is fixed.

## Checks run

- A fresh clone of the branch.
- The guide's Linux command built hst_mod_addon.zip.
- In Blender 5.3.0 headless, with a throwaway user folder:
  - installed the add-on with Install from Disk's operator;
  - copied examples/starter, then Save As, repainted the shirt square, Reload, Pack;
  - resized Hair and Head in Edit Mode;
  - edited mod.json, saved, and ran the add-on's export. It gave no warnings. The zip holds mod.json and model/c00.glb, and the own files were kept.
- tools/makemod.py on the saved .blend: DONE, no WARN.
- `hst "Hot Shots Tennis (USA).iso" --inspect <mod folder> --shot` loaded it, with the magenta shirt and the bigger head.
- Every file name in the guide exists in the repo. Every menu name and message was found in the repo, in the game's source (Reload, Remove, Character Selection, Not installed) or in Blender's UI (File > Open, File > Save, Image > Save As..., Reload, Pack).

## Not verified

- Clicking through Blender's window by hand. Headless operators stood in.
- The Windows and Mac commands. There was no such machine.
- Add mod, Reload and Remove in the game's menus. There is no command-line way to run them; they were read from the source.
- The Code > Download ZIP step. A git clone stood in.

## Next

- Fix the export that deletes folders (B1). Then soften the warning in MAKE-A-MOD.md step 4.
- A person tries the guide once on their own computer.
