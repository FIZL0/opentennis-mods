# opentennis-mods glossary

The words for each thing in opentennis-mods: what the person says, what the app shows and what the code calls it, with
a plain definition and the words to avoid. Kept by `agent-runner glossary` (add, show, forget); no implementation
detail. (Format after mattpocock/skills domain-modeling, MIT.)

## Language

**HST**:
Hot Shots Tennis (PS2) and its remaster, the game these mods are for.
_Said_: the game, the remaster
_On screen_: Hot Shots Tennis Rust
_In code_: ../opentennis, hst-data crate
_Avoid_: OpenTennis (the repo name only)

**Mod**:
A folder (or its zip) the game loads to add a character, umpire, court or texture pack.
_Said_: character mod
_On screen_: Add mod
_In code_: out/mods/<game>_pcNN_<name>/, package.py, makemod.py
_Avoid_: pack, plugin

**Donor**:
The HST character whose motions, faces, AI and stat sheet a mod borrows.
_Said_: donor character
_In code_: mod.json donor
_Avoid_: base character

**Costume**:
One look of a character; each is its own model in the mod.
_Said_: outfit
_In code_: mod.json costumes, c00, c01
_Avoid_: skin

**Rerig**:
Moving a character's model onto HST's player skeleton so HST motions play on it.
_Said_: rerigging
_In code_: tools/rerig/rerig.py, batch.py
_Avoid_: retarget

**HST skeleton**:
HST's 54 named player joints every character mod must have.
_Said_: the rig
_In code_: standard/hst_skeleton.json, make_skeleton.py
_Avoid_: armature

**Standard**:
The written rules for what a mod holds and how the game loads it.
_Said_: the spec
_In code_: standard/HST-CHARACTER-STANDARD.md
_Avoid_: spec, format

**Check**:
The test that says whether a mod's model meets the standard.
_Said_: conformance check
_On screen_: OK / WARN / FAIL
_In code_: tools/rerig/check.py
_Avoid_: validate, lint

**Face channel**:
A named facial expression a mod's face must provide.
_Said_: face morphs, expressions
_In code_: joy, anger, sorrow, doki, blink_eye; face.json
_Avoid_: emotion, shape key

**Voice program**:
One kind of moment a character speaks at (serve, smash, mis-hit, calls, reactions).
_Said_: voice lines
_In code_: voice/<program>_<key>.wav, voices.py
_Avoid_: voice bank

**Spring hair**:
Bones that swing freely, such as hair, ponytails or ribbons.
_Said_: swinging hair
_In code_: extras.spring
_Avoid_: physics bones, jiggle

**Texture pack**:
A mod of replacement images for the game's own textures.
_Said_: retexture
_In code_: tools/texpack.py, HST-TEXTURE-PACK-STANDARD.md
_Avoid_: skin pack

**Mod store**:
The online list of shared mods the game browses and downloads from.
_Said_: the store
_In code_: tools/store_index/, index.json
_Avoid_: repository, marketplace

**Stat overrides**:
A mod's own power, spin, speed and other ratings, replacing its donor's.
_Said_: stats
_In code_: mod.json params.override, gag_stats.py
_Avoid_: params

**Source game**:
One of the other Hot Shots games characters are taken from.
_Said_: donor game, other games
_In code_: fore, getagrip, opentee, opentee2, oob
_Avoid_: donor (that is the HST character)

**Body**:
One HST character's skeleton at its own proportions; Jun and Momoko share Ashley's, Kent shares Cody's, so HST has 11.
_Said_: body size, proportions
_On screen_: Donor (the add-on's menu reshapes Starter to its donor's body)
_In code_: tools/blender/hst_bodies.py, hst_bodies.json body, examples/starter_<name>/
_Avoid_: build, body type

**Motion**:
One of a character's animated moves (a stroke, the serve, a run, a reaction), known by its name in the standard (sh_f_t, re_gu); a mod may bring its own in motions.glb, played in place of the donor's
_Said_: move, the donor's moves, original moves
_On screen_: Load donor's moves; Move
_In code_: hst_disc.MOTIONS, NAMES; motions.glb; tools/blender/hst_motions.py; tools/mod_motions.py
_Avoid_: animation, clip (for the whole move)
