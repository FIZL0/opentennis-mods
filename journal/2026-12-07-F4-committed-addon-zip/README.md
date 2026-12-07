# F4 — Committed add-on zip: hst_mod_addon.zip at the repo root

Goal G1: make the first mod easy to start. The Blender add-on zip is now committed at the repo root as hst_mod_addon.zip. A modder who downloads the repo ZIP already has it, so MAKE-A-MOD.md step 1 is now only Blender's Install from Disk.

What changed:

- MAKE-A-MOD.md step 1: no terminal command. It says Edit > Preferences > Add-ons, Install from Disk, pick hst_mod_addon.zip in the opentennis-mods-main folder, and tick "HST mod (.zip)". It also says this adds File > Export > HST mod (.zip).
- tools/makemod.py: build_addon_zip now writes the same bytes every build. Entry dates are fixed at 1980-01-01, mode is 644, the order is fixed, deflate level is 9, and CRLF line ends are turned to LF. A new function, addon_entries, gives the entries (names and contents) that go in the zip, so a Windows checkout gives the same contents.
- tests/test_blender_addon.py:
  - test_committed_addon_zip_is_up_to_date compares the entry names and contents of the committed zip with addon_entries(). Its failure says the rebuild command: python3 tools/makemod.py --addon-zip hst_mod_addon.zip
  - test_addon_zip_is_the_same_bytes_every_build checks the byte-identical rebuild.
  - test_committed_addon_zip_installs_in_blender runs headless /usr/bin/blender. It does Install from Disk of the committed zip with a throwaway BLENDER_USER_RESOURCES, then checks the add-on is installed there and the export operator exists.

Decision: the up-to-date test compares contents, not raw zip bytes. Another zlib version may compress the same files to different bytes. The byte-identical rebuild is checked by its own test, on one machine.

## Checks run

- pytest tests/test_blender_addon.py: 11 passed, with Blender 5 on this machine.
- Appending a line to tools/rerig/check.py made the up-to-date test fail with the rebuild message. The line was reverted.

## Not verified

- Installing on Windows or Mac Blender by hand. There is no such machine here.
- The Windows CRLF path. It is reasoned, not run on a Windows checkout.

## Consequence for later work

Any change to these files must rebuild and commit hst_mod_addon.zip, or the up-to-date test fails:

- tools/makemod.py
- tools/blender/hst_mod_addon.py
- tools/rerig/rerig.py
- tools/rerig/check.py
- tools/psp2gltf/glb.py
- standard/hst_skeleton.json

Rebuild: python3 tools/makemod.py --addon-zip hst_mod_addon.zip

## Next

None.
