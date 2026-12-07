# TODO — open tasks, in order

### Next

- [ ] **B1** (follow-up, critical) Export can delete a modder's own files, which breaks the first-mod guide (MAKE-A-MOD.md). The add-on (File > Export > HST mod (.zip)) writes the mod folder <dir of zip>/<id>. If that folder already exists and has a mod.json, it is removed with everything in it and replaced. Seen: a copy of examples/starter in work/my_hero, id my_hero, zip saved as work/my_hero.zip. The folder with starter.blend and the painted PNG was deleted, leaving only mod.json and model/c00.glb. tools/makemod.py make() does the same with --out: it rmtree's out/<id> with no check at all. Wanted: never remove a folder that holds anything makemod did not write (for example a .blend); say so, and keep the zip. Check: tests that export with such a folder beside the zip and assert every original file survives. Once fixed, the warning in MAKE-A-MOD.md step 4 can be softened. | files: tools/blender/hst_mod_addon.py, tools/makemod.py, tests/test_blender_addon.py, tests/test_makemod.py
### Follow-ups
