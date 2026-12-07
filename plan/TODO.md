# TODO — open tasks, in order

### Next

### Follow-ups

- [ ] **D1** (follow-up, normal) Goal G1: write MAKE-A-MOD.md, a simple one-page guide for someone who has never made a mod: install Blender and the HST add-on (F3), open examples/starter/starter.blend (F2), change the colours, shape or name, then File > Export > HST mod (.zip), then Add mod in the game. Include a short 'if something goes wrong' list (the check.py message and what to do) and a short 'what not to do' list (no game data in a mod, no .blend inside the zip, no edits to the skeleton). Link it at the top of README.md and fix README's stale line 'The remaster has no mod loader yet'; link it from standard/TUTORIAL.md. Why: a guide is what makes the example usable by someone who has not read the standard. Check: from a fresh clone, follow the guide's steps with headless equivalents: recolour and reshape the Starter with blender -b, export it with tools/makemod.py, run hst ISO --inspect on the result; and every file and menu name in the guide exists in the repo (grep for each one). | files: MAKE-A-MOD.md, README.md, standard/TUTORIAL.md | after: F2, F3
