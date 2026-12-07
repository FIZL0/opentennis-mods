# Make a mod: a step-by-step guide

For someone who has never made a mod. You copy an example character, change it a little, and load it into
Hot Shots Tennis Rust. No coding, Python or discs are needed for the mod-making itself.

Hot Shots Tennis Rust and OpenTennis (the name on the download page, the files and the title screen) are the same
game; its Mac download is for Apple Silicon only (M1 and later).

## What you need

- A Windows, Mac or Linux computer.
- [Hot Shots Tennis Rust](https://github.com/FIZL0/opentennis/releases/latest), with your own disc image.
- [Blender 5 or newer](https://www.blender.org) (the example was saved with 5.3).
- For changing moves (step 3): your own Hot Shots Tennis (USA) disc image, and Blender 4.4 or newer.
- This repo, [opentennis-mods](https://github.com/FIZL0/opentennis-mods): Code > Download ZIP, then unzip it.
  The folder is called `opentennis-mods-main`.

## Step 1: Install Blender and the HST add-on

In Blender: Edit > Preferences > Add-ons. Click the small down-arrow at the top right, choose Install from
Disk..., and pick `hst_mod_addon.zip` in the `opentennis-mods-main` folder. Tick "HST mod (.zip)" if it is not
ticked. This adds File > Export > HST mod (.zip).

## Step 2: Copy the example

Copy the folder for the character you play as to a new folder, for example `my_work`, so the original stays. Do not
give it the same name as your mod's id (step 3). Each character has a Starter with its own body, so pick yours:

| You play as | Copy this folder |
|---|---|
| Ashley | `examples/starter` |
| Jun or Momoko | `examples/starter`, then pick them in the Donor menu (below) |
| Cody | `examples/starter_cody` |
| Kent | `examples/starter_cody`, then pick Kent in the Donor menu (below) |
| Kaito | `examples/starter_kaito` |
| JJ | `examples/starter_jj` |
| Carol | `examples/starter_carol` |
| Big Chief | `examples/starter_big_chief` |
| Miranda | `examples/starter_miranda` |
| Lola | `examples/starter_lola` |
| Will | `examples/starter_will` |
| Gloria | `examples/starter_gloria` |
| Suzuki | `examples/starter_suzuki` |

The folder holds `starter.blend` (in `examples/starter`) or `starter_<name>.blend` (in `examples/starter_<name>`),
and `mod.json`.
Keep `mod.json` next to the .blend. In Blender, open the .blend from your copy with File > Open.

The copy's Donor is already set to its character, so you can skip the Donor menu for most characters. Jun, Momoko and
Kent have Ashley's or Cody's body, so for them, and any time you want to switch character, use the Donor menu. In
Blender, press N with the mouse over the 3D view and open the "HST mod" tab; the export window (File > Export >
HST mod (.zip)) has the same menu. Picking a character reshapes the rig to that character's proportions and sets its
donor, so its moves, faces, AI and stats come with it.

In the steps below, `starter.blend` and `examples/starter` mean the .blend and the folder you copied.

## Step 3: Change things (any or all)

**Colours.** Click the "Texture Paint" tab. The left half shows `starter_texture.png`.

1. In the Image menu above the picture: Image > Save As... and save it as a PNG in your copy's folder.
2. Change the colours in any paint program and save over that PNG. It is a 4 x 4 grid of squares. Top row: skin,
   hair (also eyebrows), shirt (with chest band), shorts. Second row: socks, shoes (with soles), eyes, mouth. The
   grey checker squares are unused.
3. In Blender: Image > Reload, then Image > Pack so the new picture is saved inside the `.blend`.

**Shape.** Click the "Layout" tab. In the list of names at the top right, click a part (Head, Hair, Torso,
Shorts, Shoe.L, Shoe.R, ...). Move the mouse over the 3D view, press Tab (Edit Mode), A (select all), then S to
resize or G to move. Click to confirm, then press Tab again. Do both the .L and .R part so they stay even.
Change the shape only in Edit Mode, not by moving the whole part outside it.
Hair sits on Head, so resize or move them together: click Head in the list, Ctrl+click Hair, then press Tab and
carry on as above. A bigger Head on its own swallows the Hair and your character comes out bald.
On the Head, leave "Basis" selected under Shape Keys (it already is). The others are the face expressions.

**Name.** Open `mod.json` in your copy with a text editor. Change:

- `"id"`: letters, digits, `_` or `-`, for example `"my_hero"`. This keeps it apart from the Starter you copied.
- `"name"`: what the game shows.
- `"source"`: the heading it appears under on the Character Selection screen.

Leave the rest.

**Change a move.** Pick the Donor first (the Donor menu in the "HST mod" tab of the 3D View sidebar). Then click
Load donor's moves in that tab. The first time, pick your Hot Shots Tennis (USA) disc image. It stays in Blender's
add-on preferences. Nothing from the disc goes in the mod except the moves you change. Choose a move under Move,
change it in Pose Mode and key it (I to insert keys). Then export (step 4). Only the moves you changed go into the
mod; the rest play as the donor's. A copy of a move, such as `sh_f_t.001`, is played as another take, in turn with
the move.

## Step 4: Export the zip

File > Save, then File > Export > HST mod (.zip). Save it **in the same folder as your .blend**, for
example as `my_hero.zip`. Blender says it was saved. A folder named after the id is also written beside the zip.
The export only replaces a folder of that name that holds nothing but what an earlier export wrote. If that folder
holds anything else, such as your `.blend`, a painted texture or notes, it is left as it is and Blender warns that
the mod's folder wasn't written; the zip is still saved and has everything.

## Step 5: Play it

In the game: Mods > Installed tab > Add mod, pick the zip, then Reload. Your character is on the Character
Selection screen.

Changed it again? Remove the old one first: on the Installed tab, select its tile and click Remove. Then Add mod
again. Otherwise a changed `mod.json` installs a second copy beside the old one.

## If something goes wrong

If the export fails, a popup "The HST mod wasn't made" lists problems from the check (`tools/rerig/check.py`), with
"what to do". Warnings do not stop the export; Blender lists them in a "Report: Warning" box, each with what to do, and the status bar then says where the mod was saved.

| Message starts with | What to do |
|---|---|
| "feet at y=0" (warning only) | Move the character so its soles touch the floor. |
| "Bip01 height" (a warning, unless far too big or small) | Too big or too small. Apply the scale (Ctrl+A > Scale), or set "Hip height" to 0.8 in the export window. |
| "54 core joints", "core parents", "bone axes", "rest pose" | The HST skeleton was changed. Start again from a fresh copy of `starter.blend` and copy your colours over. (Rest pose only: in Pose Mode clear it with Alt+R, Alt+G.) |
| "≤4 weights" | In Weight Paint mode: Weights > Limit Total (4), then Weights > Normalize All. |
| "face channels" or "blink_eye" (warnings) | A face channel was deleted from Head, so the face won't move for it. |
| "has no armature" | A mesh lost its link to the HST skeleton. Start from `starter.blend`. |
| "mod.json ... can't be read as JSON" | A missing quote or comma. Compare with the `mod.json` you copied. |
| In the game: "Not installed: ... can be in a mod" | You zipped it by hand. Use the zip that Export made. |
| No "HST mod (.zip)" in File > Export | Tick the add-on in Preferences. |

Optional, to look at a mod without the menus (folder, not zip). In a terminal, in the folder where you unzipped
the game, with your own disc image's path and the mod folder's path:

- Windows (PowerShell): `.\opentennis.exe "Hot Shots Tennis (USA).iso" --inspect PATH\my_work\my_hero`
- Linux: `./opentennis "Hot Shots Tennis (USA).iso" --inspect PATH/my_work/my_hero`
- Mac (from any folder, once OpenTennis is in Applications):
  `/Applications/OpenTennis.app/Contents/MacOS/opentennis "Hot Shots Tennis (USA).iso" --inspect PATH/my_work/my_hero`

## What not to do

- No game data in a mod you share: nothing copied from a disc (models, textures, sounds).
- No `.blend` or other extra files inside the zip. The game refuses it.
- Don't edit the HST skeleton (`Starter_Rig`): don't move, rename, add parents to, or delete its bones.

## Want more?

[standard/TUTORIAL.md](standard/TUTORIAL.md) and [standard/HST-CHARACTER-STANDARD.md](standard/HST-CHARACTER-STANDARD.md).
