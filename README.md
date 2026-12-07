# OpenTennis Mods

Never made a mod? Start with [MAKE-A-MOD.md](MAKE-A-MOD.md).

Tools that pull the playable characters out of other Hot Shots games and turn them into character mods for the
Hot Shots Tennis (PS2) remaster, [OpenTennis](https://github.com/FIZL0/opentennis)
(HST below). They extract models, textures, animations,
faces and voices, then rerig each character onto HST's player skeleton.

HST loads these mods: put a mod folder in the game's `mods/`, or pick its `.zip` with Mods → Add mod (`--mod DIR` on the
command line); it also has a mod store. `standard/` defines what it loads.

| Game | Platform | Characters |
|---|---|---|
| Hot Shots Golf Fore! | PS2 | 24 × 8 costumes |
| Hot Shots Tennis: Get a Grip | PSP | 15 |
| Hot Shots Golf: Open Tee 2 | PSP | 21 |
| Hot Shots Golf: Out of Bounds | PS3 | 17 × 6 costumes; the PSN edition adds 6 DLC outfits each and 3 guests (20 characters) |

**No game data is in this repo.** You supply your own disc images. Everything taken from them goes in `iso/`,
`extracted/` and `out/`, which git ignores.

## Make your own mod

A skinned model whose joints use 3ds Max Biped names (`Bip01 L Thigh`; see `standard/TUTORIAL.md`) becomes a mod
folder plus a `.zip` for Add mod. No discs are needed.

```sh
python3 tools/makemod.py MODEL.blend                          # or a .glb exported from Blender
blender -b --python tools/makemod.py -- MODEL.blend           # with Blender's own Python
```

`python3 tools/makemod.py --help` lists the options (extra costumes, your own mod.json, name, height).

No model of your own? Copy the Starter with the body of the character you play as: `examples/starter` (Ashley's, also
Jun's and Momoko's) or `examples/starter_<name>/` (one for each other body; Kent shares Cody's). With the add-on below,
the Donor menu (press N over the 3D view and open the "HST mod" tab) reshapes the Starter to another character's body
and makes them the donor. [MAKE-A-MOD.md](MAKE-A-MOD.md) goes through it step by step.

Or export from Blender with the add-on:

1. Build the add-on zip with `python3 tools/makemod.py --addon-zip hst_mod_addon.zip` (a built one is already at the
   repo root). In Blender, open Edit > Preferences > Add-ons, click the down-arrow at the top right, choose Install from
   Disk..., and pick the zip. Tick "HST mod (.zip)" if it isn't ticked.
2. Choose File > Export > HST mod (.zip).

   ![Blender's Export menu, with HST mod (.zip) at the bottom](docs/images/blender-export-menu.png)

3. Pick the folder and file name, then press Export HST mod. The options at the side are mod.json, Name, Hip height and Donor.

   ![Blender's export window: the file name Starter.zip, the mod.json, Name, Hip height and Donor options, and the Export HST mod button](docs/images/blender-export-window.png)

4. Read the result. A good rig shows this line in the status bar:

   ![Status bar: "HST mod saved as Starter.zip. In the game: Mods > Add mod, pick this file. Its folder: starter, beside it."](docs/images/blender-export-saved.png)

   A failing rig shows a popup, "The HST mod wasn't made", that says what to fix. Fix it in Blender and export again.

   ![Popup: "The HST mod wasn't made", listing costume 0 with Bip01 height 2.483 m and what to do](docs/images/blender-export-failed.png)

5. Play it: in the game, go to Mods > Add mod and pick the zip. Here is the example mod `examples/starter` in the game's
   inspect view, posed with a racket (not a match):

   ![The starter character in the game's inspect view, in a blue shirt and white shorts with a red racket](docs/images/starter-in-game.png)

The add-on's HST mod tab can load the donor's moves from your Hot Shots Tennis disc image. The ones you change go into the mod (see [MAKE-A-MOD.md](MAKE-A-MOD.md)).

## Layout

```
standard/   the character mod standard, the court/umpire mod standard, the HST skeleton as JSON, and a step-by-step tutorial
notes/      format notes for each game: where things live, file layouts, rosters, known gaps
extras/     committed mods that hold no game data (Bigger Chief)
tests/      pytest tests for makemod and the Blender add-on
plan/       task list (TODO.md, DONE.md)
journal/    notes on each task
tools/
  unxb/       Rust: unpacks the `xe\0\x01` archives every game uses (little-endian on PS2/PSP, big-endian on PS3)
  fore2gltf/  Rust: Fore! (and HST's own) MDL/MTL/TM2/ANI/MOR to glTF, using OpenTennis's hst-data crate
  psp2gltf/   Python: GIM/I3R/I3M/TAT (Get a Grip, Open Tee 2) to glTF; render.py is a small software renderer
    hstskel/  Rust: prints an HST model's node tree
  oob2gltf/   Python: REM/MOT/MOR/DDS (Out of Bounds) to glTF
  audio.py    every sound bank to WAV (vgmstream; Fore!'s PS2 banks are decoded directly)
  voices.py   folders of each character's voice lines
  voice_lang.py  language of each packaged mod's voice lines (speech recognition; catches a Japanese bank)
  voice_candidates.py  golf voice lines the packager left out, transcribed and sorted
  makemod.py  a Blender .blend/.glb to a ready mod folder and zip
  blender/    the Blender add-on around makemod.py
  hst_disc.py  HST's own motions read straight from your disc image (the add-on's Load donor's moves)
  mod_motions.py  a mod's motions.glb from the moves changed in Blender, and its check
  texpack.py  a texture pack from your edited textures
  unpkg.py    unpacks Out of Bounds' PSN .pkg
  fresh.py    refuses to package from a branch behind main
  store_index/  builds the mod store's index.json (a GitHub workflow runs it every 5 minutes; the Hugging Face Space in space/ isn't deployed)
  rerig/      rerig onto the HST skeleton, conformance check, batch run, mod packaging
```

## Requirements

Making your own mod needs only Python with numpy (or just Blender): no Rust and no discs.

- Rust (cargo), and a checkout of [OpenTennis](https://github.com/FIZL0/opentennis) next to this
  one as `../opentennis`, since `fore2gltf` depends on its `hst-data` crate.
- Python 3 with numpy and Pillow; `scipy` only for Out of Bounds (`tools/oob2gltf/`) and the umpire select pictures
  (`export_getagrip_umpire_previews.py`); `cryptography` for Out of Bounds' PSN `.pkg`; `huggingface_hub` for
  `tools/store_index/`; `faster-whisper` for `voice_lang.py` and `voice_candidates.py`; `pytest` for `tests/`.
- `vgmstream-cli`, `ffmpeg` and `7z`.
- Blender, for `makemod.py` on a `.blend` and for the add-on (a `.glb` needs only Python with numpy).
- Optional: `npx` with the `gltf-validator` npm package, for checking output files.

## Building the mods

Put your discs anywhere under `iso/`: the `.iso` files for the PS2 and PSP games, and Out of Bounds as its
decrypted PS3 folder (the one containing `PS3_DISC.SFB`), or its PSN edition's `.pkg` (NPUA80765, the
complete edition with every DLC; it is unpacked for you and wins over the disc). Then:

```sh
./build.sh            # every supported disc it finds
./build.sh fore oob   # just these games
```

This builds the character mods listed under Status (courts and umpires are separate steps under Pipeline), with their
stats, voices and reactions from `tools/rerig/*_data.py`, into `out/mods/<game>_pcNN_<name>/`. Discs are recognised by
disc ID (US releases: SCUS-97401, UCUS-98701, UCUS-98693, BCUS-98115 or NPUA80765, and HST's SCUS-97610), so the filenames don't matter. Each game builds
on its own, except:

- the golf games use Get a Grip's rackets. If that disc is there it's built too; if not, golf mods hold HST rackets from your disc only (`disc_racket`).
- stat overrides and reaction timing come from Hot Shots Tennis itself (SCUS-97610): put its `.iso` in `iso/` too (or have `../opentennis/context/xb`). Without it the mods keep their donor character's stats.

## Pipeline

The steps `build.sh` runs, by hand. The last lines of step 4 (umpires, Bigger Chief, courts) are extra; build.sh
doesn't run them. It skips the HST reference rigs and `make_skeleton.py`, because `standard/hst_skeleton.json` is committed.

```sh
# 1. Unpack each disc image into extracted/<game>/
#    (7z x on the ISO; Out of Bounds is a decrypted PS3 folder, linked as extracted/oob)
#    Game names: fore getagrip opentee2 oob
cargo build --release --manifest-path tools/unxb/Cargo.toml
for g in fore getagrip opentee2 oob; do
  tools/unxb/target/release/unxb extracted/$g/ out/files/$g
done

# 2. Models, textures, animations, faces -> out/models, out/anims, out/textures
cargo build --release --manifest-path tools/fore2gltf/Cargo.toml
tools/fore2gltf/target/release/fore2gltf fore out/files/fore out
tools/fore2gltf/target/release/fore2gltf hst ../opentennis/context/xb out/models/hst   # HST reference rigs
python3 tools/psp2gltf/export_getagrip.py && python3 tools/psp2gltf/export_getagrip_faces.py
python3 tools/psp2gltf/export_opentee2.py
python3 tools/oob2gltf/export.py

# 3. Audio -> out/audio, plus per-character voice folders in out/voices
for g in fore getagrip opentee2 oob; do python3 tools/audio.py $g 8; done
python3 tools/voices.py

# 4. Rerig to the HST standard and package -> out/rerig, out/mods
python3 tools/rerig/make_skeleton.py   # standard/hst_skeleton.json, from the HST reference rigs
python3 tools/rerig/batch.py           # every character; writes out/rerig/<game>/check.txt
python3 tools/rerig/package.py         # out/mods/<game>_pcNN_<name>/
python3 tools/rerig/hst_umpires.py     # HST's own four chair umpires, stood up -> out/mods/hst_umpire_NN_<name>/ (needs ../opentennis: ISO, context/xb, hst-gltf + bankwav built)
python3 tools/rerig/hst_bigger_chief.py   # Big Chief at 1.5x size, 3x shot power, 1/4 run (only a mod.json: disc_body, standard §6) -> extras/hst_bigger_chief/ (committed) and out/mods/hst_bigger_chief/
python3 tools/rerig/gag_umpires.py && python3 tools/psp2gltf/export_getagrip_umpires.py && python3 tools/psp2gltf/export_getagrip_umpire_previews.py   # Get a Grip's eight chair umpires + their select pictures
python3 tools/psp2gltf/export_getagrip_courts.py && python3 tools/psp2gltf/export_getagrip_court_loading.py   # Get a Grip's sixteen courts + their loading pictures
```

One model, with HST's forehand to look at:

```sh
python3 tools/rerig/rerig.py SRC.glb out.glb --preview out/models/hst/pc00_c00.glb --motions sh_pc00_f_t
python3 tools/rerig/check.py out.glb --face-sheet face.png
python3 tools/psp2gltf/render.py out.glb pose.png --anim sh_pc00_f_t --times 0,0.4
```

## The standard in short

All the detail is in `standard/HST-CHARACTER-STANDARD.md`. For how to rerig a character, see `standard/TUTORIAL.md`.
Courts and umpires are `standard/HST-COURT-UMPIRE-STANDARD.md`; texture packs (replacement images for the disc's
textures, stacked in an order) are `standard/HST-TEXTURE-PACK-STANDARD.md`; `tools/texpack.py` builds one
(`mod.json` with its store `covers`/`look` tags) from your edited `--dump-textures` files.

- **Model:** a `.glb` in HST game space (metres, Y down, facing +Z, under a `game_space` root).
- **Skeleton:** HST's 54 Biped joints with exact names, parents and bone axes. Proportions are free, and extra
  joints such as hair or skirts are allowed. HST motions store absolute local rotations, so the axes matter as
  much as the names.
- **Face:** morph targets named after HST's channels (`joy`, `anger`, `sorrow` and `doki`, each with `_eye` and
  `_mouth`, plus `blink_eye`). The PSP games swap face textures instead, so their mods carry a `face.json`.
- **Voice:** `voice/<program>_<key>.wav`, using HST's voice programs (serve/smash, stroke, mis-hit, dive, whiff,
  calls, post-point reactions).
- **Swinging hair (optional):** bone chains tagged `extras.spring` (see *Making hair swing* below).
- **`mod.json`:** the costumes, plus a donor HST character whose motions, faces, AI and stat sheet the mod uses,
  stat overrides, handedness and a `todo` list.

## Making hair swing

Any mod can have hair, ponytails, earrings or ribbons that swing; it doesn't have to come from Out of Bounds.

1. Give the strand its own bones: a chain of joints, each the child of the one before, hung under the head (or
   whatever it hangs from). Skin the strand to them. Three to ten bones is plenty.
2. Tag every bone in the chain, the first one included, with a `spring` extra on its node (in Blender: a custom
   property on the bone, exported with *Include → Custom Properties*):

   ```json
   "extras": { "spring": { "limit": 20, "stiffness": 0.5, "gravity": 9.8, "damping": 0.83 } }
   ```

3. Load the mod. The bones' rest pose is the shape the strand keeps; motions don't key them.

How each setting acts:

- **`limit`** is the most a bone may turn from its rest direction, in degrees. Keep it small (0–5) on the chain's
  first bone so the strand stays rooted, then 15–40 down it. Use 0 for a part that should stay rigid. Small limits
  all the way down (5–10) make a stiff, upswept ponytail; big ones make loose hair that hangs.
- **`stiffness`** is how much of the head's motion drags the bone along, from 0 to 1. Use 1 near the root and drop
  it toward the tip (0.1–0.3) so the end trails and swings out on a quick move.
- **`gravity`** is in m/s². Leave it at 9.8.
- **`damping`** is the share of speed kept each 1/60 s. 0.7 settles fast; 0.9 keeps swaying.

The first bone stays pinned where the parent puts it. HST adds a free tip one bone-length past the last bone.
To keep a strand out of a hat or the face, add collision ellipsoids (`extras.colliders`, standard §3c) on the head.
`standard/HST-CHARACTER-STANDARD.md` §3b has the full solver; Out of Bounds mods carry the game's own 16 words per
bone as `spring.oob`.

## Status

- **Rerigged:** 461 models from four games (Fore! 192, Get a Grip 30, Open Tee 2 22 with Gloria's second, Out of Bounds 217), all passing
  `check.py`, packaged as 80 character mods. Also 16 Get a Grip courts, 12 chair umpires (8 Get a Grip, 4 HST) and
  Bigger Chief.
- **Spot-checked by eye:** HST motions on one character from each game and on edge cases (a very small
  character, one with no neck bone).
- **Every game's mods** now carry stats ranked onto `TParam` (`params.override`, with `params_why`), an
  `ai_row` where the game names a play style, voices sorted into HST's programs (the golf mods' `voice_why` says which are
  heuristic), each game's own point/set reactions as `motions.glb`, a racket per mod (no two of a game alike: Get a Grip's, else one of HST's by `disc_racket`), and HST-size
  scaling with a head shrink. Per-game data modules: `tools/rerig/{gag_stats,fore_data,oob_data,opentee_data}.py`.
- **Expert band** (opentennis B182): every mod but Anya and Wendy then has its power, spin, control, speed,
  stamina and reach moved to the same place within HST's expert rows (Miranda, Kent, Lola, Will) and an expert `ai_row`
  (`params_band_why`; `python3 tools/rerig/gag_stats.py` applies it to packed mods in place, once).
- **Edge clamp** (opentennis B584): textures a model samples right at their edge clamp there instead of repeating
  (`tools/rerig/edge_clamp.py`, run by `package.py` and the umpire builders; by hand on packed mods it bumps
  `version`), so no seam shows down the middle of a mirrored face.
- **Still open** (also listed per character in each `mod.json` `todo`):
  - confirming handedness (golf mods with a left glove are already left-handed and pre-mirrored, `tools/rerig/mirror.py`);
Known gaps for each game are in `notes/<game>.md`.
