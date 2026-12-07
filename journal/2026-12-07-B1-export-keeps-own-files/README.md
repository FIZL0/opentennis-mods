# B1 Export can delete a modder's own files

The add-on (File > Export > HST mod (.zip)) wrote `<dir of zip>/<id>`, and removed an existing folder of that name if it had a mod.json. tools/makemod.py make() removed `out/<id>` with no check. Following MAKE-A-MOD.md with the zip saved beside the starter's folder (work/my_hero.zip, id my_hero) deleted starter.blend and the painted PNG.

- Reproduced: yes. New tests test_makemod.py::test_a_modders_own_folder_is_never_removed and test_blender_addon.py::test_a_modders_own_folder_with_a_mod_json_is_left_alone failed on main's code (before.txt: the .blend and PNG gone, folder rewritten). After the fix all 16 tests of both files pass (after.txt).
- Fix: new makemod.own_files(folder, keep) lists files in an existing mod folder that makemod doesn't write (anything but mod.json, model/cNN.glb, face.json/racket.glb/motions.glb, allowed-type files under textures/ or voice*/). A folder that is the .blend's, a model's or the mod.json's own folder counts as wholly the modder's. Any such file: the folder is left untouched, a WARN says so and names up to 3 of the files, and the zip is still written (makemod writes it from its scratch copy; make() returns folder None). The add-on uses the same check instead of "has a mod.json". An earlier export (only makemod's files) is still replaced; tests test_an_earlier_export_is_replaced in both files show that.
- Decisions: own files decided by file path rather than a marker file, so exports made before this fix are still recognised and replaced; nothing is merged into a folder that holds own files (no partial writes).
- Tried that failed: none.
- **Not verified**: the add-on in Blender's window (the popup/status bar look). Tests run Blender headless (-b) only; the add-on's warning is checked through its report text.
- Next: none.
