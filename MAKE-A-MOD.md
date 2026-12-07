# Make a mod: a step-by-step guide

For someone who has never made a mod. You copy an example character, change it a little, and load it into
Hot Shots Tennis Rust. No coding, Python or discs are needed for the mod-making itself.

Hot Shots Tennis Rust and OpenTennis (the name on the download page, the files and the title screen) are the same
game; its Mac download is for Apple Silicon only (M1 and later).

## What you need

- A Windows, Mac or Linux computer.
- [Hot Shots Tennis Rust](https://github.com/FIZL0/opentennis/releases/latest), with your own disc image.
- [Blender 5 or newer](https://www.blender.org) (the example was saved with 5.3).
- For changing moves (see [Moves](#moves)): your own Hot Shots Tennis (USA) disc image, and Blender 4.4 or newer.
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

**Moves.** To change one move, or switch all the moves to another Donor, see [Moves](#moves) below.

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

### Straight onto a court, no menus

To start a match with your character at once, skip the menus. In a terminal, in the folder where you unzipped the
game, with your own disc image's path and the mod folder's path. The mod folder is the one the export wrote (named
after the id, beside the zip), not the zip:

- Windows (PowerShell): `.\opentennis.exe "Hot Shots Tennis (USA).iso" --mod PATH\my_work\my_hero --play --court 4`
- Linux: `./opentennis "Hot Shots Tennis (USA).iso" --mod PATH/my_work/my_hero --play --court 4`
- Mac (from any folder, once OpenTennis is in Applications):
  `/Applications/OpenTennis.app/Contents/MacOS/opentennis "Hot Shots Tennis (USA).iso" --mod PATH/my_work/my_hero --play --court 4`

Your character plays as 1P, against the computer in doubles. `--court N` picks the court, 1 to 11. Add `--windowed`
to play in a window instead of full screen. Nothing needs installing. After a change, export again and run the
command again; no Remove is needed.

Also, if you have Python with numpy (and Blender installed), run this from the `opentennis-mods-main` folder.
It writes the same mod folder (`my_work/my_hero`) without opening Blender:

`python3 tools/makemod.py my_work/starter.blend --out my_work`

It takes the Donor from `mod.json`, not from the Donor menu saved in the .blend. If you picked a Donor in the
menu, use Blender's export instead, or set the numbers in `mod.json` as in [Moves](#moves).

## Moves

Each move (the serve, the strokes, the runs, the reactions) comes from the Donor. Pick another Donor to switch them
all, or change one move and keep the rest.

### Switch all the moves: pick another Donor

The Donor's faces, AI and stats come along with the moves.

**Easy way.** Use the Donor menu (3D view, press N, "HST mod" tab, or in the export window). It reshapes the rig to
that character's proportions, and the export writes `donor`, `params.base`, `ai_row` and `hand` into the mod's
`mod.json`. Export and play.

**By hand.** In `mod.json`, set `"donor"`, `"base"` (inside `"params"`) and `"ai_row"` to the character's number, and
`"hand"` to `"left"` for Carol and Will, `"right"` for the others. Edit the exported folder's `mod.json`
(`my_work/my_hero/mod.json`), then play that folder with the command in Step 5. Each export writes the folder again,
and Blender's export puts the Donor menu's pick over these lines. This does not reshape the body, so choose a Donor
with the same or nearly the same size as your Starter's.

| Number | Name | Hip height (m) | Starter folder |
|---|---|---|---|
| 0 | Ashley | 0.83 | `examples/starter` |
| 1 | Cody | 0.90 | `examples/starter_cody` |
| 2 | Jun | 0.83 | `examples/starter` |
| 3 | Kaito | 0.91 | `examples/starter_kaito` |
| 4 | Momoko | 0.83 | `examples/starter` |
| 5 | JJ | 0.46 | `examples/starter_jj` |
| 6 | Carol (left-handed) | 0.76 | `examples/starter_carol` |
| 7 | Big Chief | 0.81 | `examples/starter_big_chief` |
| 8 | Miranda | 0.86 | `examples/starter_miranda` |
| 9 | Kent | 0.90 | `examples/starter_cody` |
| 10 | Lola | 0.95 | `examples/starter_lola` |
| 11 | Will (left-handed) | 0.93 | `examples/starter_will` |
| 12 | Gloria | 0.86 | `examples/starter_gloria` |
| 13 | Suzuki | 0.64 | `examples/starter_suzuki` |

The size is the hip height. Jun and Momoko have Ashley's body, and Kent has Cody's.

**If you had loaded moves** (below), click Load donor's moves again after switching. Moves you changed are kept as
they were, made for the old Donor.

### Change one move

Needs your own Hot Shots Tennis (USA) disc image and Blender 4.4 or newer.

1. Open your `.blend`, pick the Donor first, then in the "HST mod" tab click Load donor's moves. The first time, pick
   your disc image; Blender's add-on preferences keep it. Nothing from the disc goes in the mod except the moves you
   change.
2. Pick the move under Move in the same tab. It shows on your character; press Space to play it.
3. In the list of names at the top right, click `Starter_Rig` (the HST skeleton). Move the mouse over the 3D view,
   press Ctrl+Tab for Pose Mode, then click a bone (the bones are drawn in front of the body).
4. **Important:** a loaded move has a key on every frame, so posing one frame changes only 1/60 s, which you won't
   see. In the Timeline at the bottom, drag a box around that bone's keys over the stretch you want to change (or all
   of them), and press X to delete. Then put the playhead on a frame in the middle of the gap, turn the bone (R), and
   press I to key it.
5. File > Save, then export (step 4), and play it. Only the moves you changed go into the mod, in a file
   `motions.glb`; the rest play as the Donor's.

These are some of the moves. The full list (48 in all) is under Move in the tab.

| Name | When it plays |
|---|---|
| `mo_ad00` | ready stance |
| `mo_run_f`, `mo_run_b`, `mo_run_l`, `mo_run_r` | running forward, back, left, right |
| `sh_f_t`, `sh_b_t` | forehand, backhand topspin |
| `sh_f_s`, `sh_b_s` | forehand, backhand slice |
| `sh_f_l`, `sh_b_l` | forehand, backhand lob |
| `sh_f_v`, `sh_b_v` | forehand, backhand volley |
| `sh_s_n` | smash |
| `sh_serve_ad00` | serve stance |
| `sh_serve_up00` | overhand serve toss |
| `sh_serve_t` | overhand serve swing |
| `re_gu`, `re_di` | won, lost the point |
| `re_gu_set`, `re_di_set` | won, lost a game |

- A move is a Blender action named after the move (the names above). Keep the name. The Load button sets the scene to
  60 frames a second, the game's speed: don't change it.
- Length: the game refuses a move shorter than the Donor's (the four reactions `re_gu`, `re_di`, `re_gu_set` and
  `re_di_set` excepted). Blender's export holds the last pose to fill a shorter one, so you don't have to make up the
  gap. A longer one is fine.
- Looks only: timing, when the ball is hit, the serve toss and how far you reach stay the Donor's. A match plays out
  exactly the same.
- Another take: copy a move (in the Action Editor, the copy button beside the action's name) and change the copy.
  Click the shield icon (Fake User) beside its name, or Blender drops it when you switch to another move and save.
  The copy `sh_f_t.001` goes in the mod as `sh_f_t.1`, and the game plays `sh_f_t` and its takes in turn.
- Extras (optional): custom properties on the action (Action Editor, press N, Action tab, Custom Properties).
  `racket` = `False` hides the racket while that move plays. `voice` = a number, on a reaction (`re_...`) only, makes
  it say that line of the reaction's voice lines; the number must be one that exists (see the
  [standard](standard/HST-CHARACTER-STANDARD.md), section 6, `motions`).
- Carol and Will look right-handed in Blender; the game mirrors them.
- Loading again keeps the moves you changed; delete an action to get the disc's version back.

To make `motions.glb` without the add-on, see
[standard/HST-CHARACTER-STANDARD.md](standard/HST-CHARACTER-STANDARD.md) (section 6, `motions`).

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
