# TODO — open tasks, in order

### Next

- [ ] **R3** Goal G1: check on the devices that the goal is met: "add an example mod that can be modified in blender. make it very easy for someone to make a mod. and have a simple guide.". Run the app on each device the project has, compare with the goal, and file what is still missing as tasks starting "Goal G1:"; result: fixed only when nothing is missing
### Follow-ups

- [ ] **D10** (follow-up, low) MAKE-A-MOD.md: call the game OpenTennis throughout (the intro, the line that said it is the same game as Hot Shots Tennis Rust, and What you need), as README, the download page and the title screen already do. Drop the sentence that says Hot Shots Tennis Rust and OpenTennis are the same game; keep the note that the Mac download is for Apple Silicon only (M1 and later). grep -n 'Tennis Rust' MAKE-A-MOD.md must find nothing. | files: MAKE-A-MOD.md — GLOSSARY.md's entry for the game still says its on-screen name is Hot Shots Tennis Rust and to avoid OpenTennis; update that entry too (agent-runner glossary), since the title screen and README now say OpenTennis.
- [ ] **B5** (follow-up, low) examples/starter: in the released game (v2.2.0, the --inspect view and the Mods preview, seen on starter_lola) a Starter's bare thigh pokes through the top of its shorts in the idle pose, so the example mod looks glitched. Fix the shorts in examples/starter/make_blend.py so no skin shows through them, then rebuild every Starter .blend (examples/starter and each examples/starter_<name>). Check: python3 -m pytest -q tests passes, and a screenshot of the released game's --inspect view of a rebuilt Starter shows no skin through the shorts. | files: examples/**, tests/test_example.py
### Parked

- [ ] **D9** (follow-up, later) MAKE-A-MOD.md step 5: once opentennis's mod test mode (--mod-test, opentennis F104) is in a released game, add --mod-test to the play command and name its two keys. D7 left it out because it had not landed. Check: run the command on a copy of examples/starter with the released game; screenshots in the journal. | files: MAKE-A-MOD.md
