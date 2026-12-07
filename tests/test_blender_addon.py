"""tools/blender/hst_mod_addon.py: headless Blender installs the add-on from the zip `makemod.py --addon-zip` builds,
and its File > Export > HST mod (.zip) operator turns a test rig from standard/hst_skeleton.json into a mod zip whose
costume check.py passes; a scene the game can't take is refused with plain words.

python3 -m pytest tests/test_blender_addon.py
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_makemod  # noqa: E402  (its test rig and check helpers)

BLENDER = test_makemod.BLENDER

# Blender's side: install and enable the add-on from its zip, load the scene, run the export operator
RUN = """
import sys, bpy
addon_zip, scene, out = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.preferences.addon_install(filepath=addon_zip)
bpy.ops.preferences.addon_enable(module="hst_mod_addon")
import hst_mod_addon
print("ADDON FROM", hst_mod_addon.__file__)
if scene.startswith("giant:"):  # the rig three times too tall: check.py FAILs its hip height
    bpy.ops.import_scene.gltf(filepath=scene[6:])
    for o in bpy.data.objects:
        if o.parent is None:
            o.scale = [3 * s for s in o.scale]
elif scene.startswith("nofaces:"):  # no shape keys: check.py WARNs (the face stays still), nothing FAILs
    bpy.ops.import_scene.gltf(filepath=scene[8:])
    for o in bpy.data.objects:
        if o.type == "MESH" and o.data.shape_keys:
            o.shape_key_clear()
elif scene.endswith(".glb"):
    bpy.ops.import_scene.gltf(filepath=scene)
else:  # no armature: a plain cube
    bpy.ops.mesh.primitive_cube_add()
assert hst_mod_addon.menu_export in bpy.types.TOPBAR_MT_file_export.draw._draw_funcs, "not in File > Export"
result = bpy.ops.export_scene.hst_mod(filepath=out)
print("RESULT", result)
if result == {"CANCELLED"}:  # refused with INFO reports (ERROR or WARNING ones would put Blender's box over the popup)
    print("REFUSED")
    # the popup (shown only with a window): draw its rows on a stand-in menu
    class Layout:
        def label(self, text, icon):
            assert icon in bpy.types.UILayout.bl_rna.functions["label"].parameters["icon"].enum_items.keys(), icon
            print("POPUP", icon, text)
    hst_mod_addon.draw_popup(type("Menu", (), {"layout": Layout()})(), bpy.context)
"""


@pytest.fixture(scope="module")
def setup(tmp_path_factory):
    if not os.path.isfile(BLENDER) and not shutil.which(BLENDER):
        pytest.skip("no Blender on this machine")
    d = tmp_path_factory.mktemp("addon")
    addon_zip = str(d / "hst_mod_addon.zip")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools/makemod.py"), "--addon-zip", addon_zip],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout + r.stderr
    rig = str(d / "rig.glb")
    test_makemod.make_rig(rig)
    script = d / "run.py"
    script.write_text(RUN)
    return d, addon_zip, rig, script


def blender(setup, scene, out):
    d, addon_zip, _, script = setup
    home = d / "home"  # the add-on is installed here, not in this machine's own Blender settings
    env = dict(os.environ, BLENDER_USER_SCRIPTS=str(home / "scripts"), BLENDER_USER_CONFIG=str(home / "config"),
               BLENDER_USER_EXTENSIONS=str(home / "extensions"), BLENDER_USER_DATAFILES=str(home / "data"))
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script),
                        "--", addon_zip, scene, out], capture_output=True, text=True, timeout=300, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"ADDON FROM {home / 'scripts'}" in r.stdout, "the add-on must run from the installed zip"
    return r.stdout + r.stderr


def test_addon_zip_holds_makemod_itself(setup):
    _, addon_zip, _, _ = setup
    with zipfile.ZipFile(addon_zip) as z:
        names = set(z.namelist())
        assert z.read("hst_mod_addon/tools/makemod.py") == open(os.path.join(ROOT, "tools/makemod.py"), "rb").read()
    assert {"hst_mod_addon/__init__.py", "hst_mod_addon/tools/rerig/rerig.py", "hst_mod_addon/tools/rerig/check.py",
            "hst_mod_addon/tools/psp2gltf/glb.py", "hst_mod_addon/standard/hst_skeleton.json"} <= names


def test_export_operator_makes_a_mod_check_passes(setup, tmp_path):
    out = tmp_path / "Hero.zip"
    said = blender(setup, setup[2], str(out))
    assert "RESULT {'FINISHED'}" in said, said
    assert "HST mod saved" in said
    with zipfile.ZipFile(out) as z:
        names = sorted(z.namelist())
        assert names == ["mod.json", "model/c00.glb"], names
        mod = json.loads(z.read("mod.json"))
        (tmp_path / "c00.glb").write_bytes(z.read("model/c00.glb"))
    assert mod["id"] == "hero" and mod["name"] == "Hero" and mod["costumes"] == ["model/c00.glb"]
    assert test_makemod.passes(str(tmp_path / "c00.glb")) == []
    assert (tmp_path / "hero" / "mod.json").is_file(), "the mod's folder is written beside the zip"


def test_no_armature_is_refused_in_plain_words(setup, tmp_path):
    out = tmp_path / "cube.zip"
    said = blender(setup, "cube", str(out))
    assert "RESULT {'CANCELLED'}" in said, said
    assert "Info: The HST mod wasn't made: cube.glb has no armature" in said, said  # the report line (status bar)
    assert "POPUP ERROR cube.glb has no armature" in said, said
    assert "POPUP BLANK1 what to do: Parent the mesh to an armature" in said, said
    assert "Traceback" not in said
    assert not out.exists()


def test_check_fail_is_shown_with_what_to_do(setup, tmp_path):
    out = tmp_path / "giant.zip"
    said = blender(setup, "giant:" + setup[2], str(out))
    assert "REFUSED" in said, said
    assert "POPUP CANCEL costume 0 (giant.glb): Bip01 height" in said, said
    assert "POPUP BLANK1 what to do: Scale the character in Blender" in said, said
    assert "POPUP ERROR The game would refuse this mod (the problems above)." in said, said
    # in Blender's words, not makemod's command line (seen on screen, F5)
    assert "set Hip height to 0.8 m in the export's options" in said, said
    assert "POPUP BLANK1 what to do: Fix those in Blender and export again." in said, said
    assert not [line for line in said.splitlines() if line.startswith("POPUP") and "--" in line], said
    assert not out.exists()


def test_warnings_come_with_what_to_do(setup, tmp_path):
    """A mod made with check warnings: each warning is a WARNING report (Blender's Report box lists them, seen on
    screen, F5) with its "what to do" as the next one; the status bar's last line is still the saved one."""
    out = tmp_path / "plain.zip"
    said = blender(setup, "nofaces:" + setup[2], str(out))
    assert "RESULT {'FINISHED'}" in said, said
    reports = [line for line in said.splitlines() if line.startswith(("Warning: ", "Info: "))]
    blink = next(i for i, line in enumerate(reports) if line.startswith("Warning: ") and "blink_eye" in line)
    assert reports[blink + 1].startswith("Warning: what to do: The character won't blink"), reports
    assert reports[-1].startswith("Info: HST mod saved as plain.zip."), reports
    assert out.is_file()


def test_a_folder_that_isnt_a_mod_is_left_alone(setup, tmp_path):
    """A folder of the mod's name beside the picked zip that isn't a mod is kept as it is; the zip is still made."""
    (tmp_path / "hero").mkdir()
    (tmp_path / "hero" / "mine.txt").write_text("the modder's own file")
    said = blender(setup, setup[2], str(tmp_path / "Hero.zip"))
    assert "RESULT {'FINISHED'}" in said, said
    assert "The mod's folder wasn't written" in said
    assert sorted(os.listdir(tmp_path / "hero")) == ["mine.txt"]
    assert (tmp_path / "Hero.zip").is_file()


def test_a_modders_own_folder_with_a_mod_json_is_left_alone(setup, tmp_path):
    """B1, as seen following MAKE-A-MOD.md: the starter's folder (a .blend, a painted PNG, its mod.json) is named after
    the id and the zip is saved beside that folder. Every file survives as it was; the zip is still made."""
    src = tmp_path / "hero"
    src.mkdir()
    (src / "starter.blend").write_bytes(b"BLENDER the modder's work")
    (src / "paint.png").write_bytes(b"\x89PNG painted")
    (src / "mod.json").write_text('{"id": "hero"}')
    before = test_makemod.snapshot(src)
    said = blender(setup, setup[2], str(tmp_path / "Hero.zip"))
    assert "RESULT {'FINISHED'}" in said, said
    assert test_makemod.snapshot(src) == before, "the modder's own files must survive as they were"
    assert "The mod's folder wasn't written" in said, said
    assert (tmp_path / "Hero.zip").is_file()


def test_an_earlier_export_is_replaced(setup, tmp_path):
    """A folder holding only what an export writes is replaced by the new export."""
    old = tmp_path / "hero"
    (old / "model").mkdir(parents=True)
    (old / "model" / "c01.glb").write_bytes(b"old costume")
    (old / "mod.json").write_text("{}")
    said = blender(setup, setup[2], str(tmp_path / "Hero.zip"))
    assert "RESULT {'FINISHED'}" in said, said
    assert sorted(test_makemod.snapshot(old)) == [".makemod", "mod.json", os.path.join("model", "c00.glb")]


def test_a_texture_painted_into_an_earlier_export_is_kept(setup, tmp_path):
    """A file the modder added to an earlier export's folder survives the next export; the zip is still made."""
    out = str(tmp_path / "Hero.zip")
    assert "RESULT {'FINISHED'}" in blender(setup, setup[2], out)
    (tmp_path / "hero" / "textures").mkdir()
    (tmp_path / "hero" / "textures" / "skin.png").write_bytes(b"\x89PNG painted")
    before = test_makemod.snapshot(tmp_path / "hero")
    said = blender(setup, setup[2], out)
    assert "RESULT {'FINISHED'}" in said, said
    assert "The mod's folder wasn't written" in said and "textures/skin.png" in said, said
    assert test_makemod.snapshot(tmp_path / "hero") == before


# F4: the add-on zip committed at the repo root, so a modder who downloads the repo ZIP installs it with no terminal
COMMITTED = os.path.join(ROOT, "hst_mod_addon.zip")
REBUILD = "the committed hst_mod_addon.zip is out of date: run python3 tools/makemod.py --addon-zip hst_mod_addon.zip"


def test_committed_addon_zip_is_up_to_date():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import makemod
    assert os.path.isfile(COMMITTED), REBUILD
    with zipfile.ZipFile(COMMITTED) as z:
        held = [(i.filename, z.read(i)) for i in z.infolist()]
    assert [n for n, _ in held] == [n for n, _ in makemod.addon_entries()], REBUILD
    for (name, data), (_, want) in zip(held, makemod.addon_entries()):
        assert data == want, f"{name} differs from its source; {REBUILD}"


def test_addon_zip_is_the_same_bytes_every_build(tmp_path):
    for out in ("a.zip", "b.zip"):
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools/makemod.py"), "--addon-zip", str(tmp_path / out)],
                           capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stdout + r.stderr
    assert (tmp_path / "a.zip").read_bytes() == (tmp_path / "b.zip").read_bytes()


INSTALL = """
import sys, bpy
bpy.ops.preferences.addon_install(filepath=sys.argv[sys.argv.index("--") + 1])
bpy.ops.preferences.addon_enable(module="hst_mod_addon")
import hst_mod_addon
print("ADDON FROM", hst_mod_addon.__file__)
print("OPERATOR", hasattr(bpy.types, "EXPORT_SCENE_OT_hst_mod") or "hst_mod" in dir(bpy.ops.export_scene))
"""


def test_committed_addon_zip_installs_in_blender(tmp_path):
    """Blender's Install from Disk on the committed zip, in a throwaway Blender home, gives File > Export > HST mod."""
    if not os.path.isfile(BLENDER) and not shutil.which(BLENDER):
        pytest.skip("no Blender on this machine")
    script = tmp_path / "install.py"
    script.write_text(INSTALL)
    home = tmp_path / "home"
    env = {k: v for k, v in os.environ.items() if not k.startswith("BLENDER_USER_")}
    env["BLENDER_USER_RESOURCES"] = str(home)
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script),
                        "--", COMMITTED], capture_output=True, text=True, timeout=300, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    assert f"ADDON FROM {home}" in r.stdout, r.stdout + r.stderr
    assert "OPERATOR True" in r.stdout, r.stdout + r.stderr


# B2: the help line under the Donor menu reads whole in the sidebar's HST mod tab and the export window at their
# default widths (about 34 characters fit beside the INFO icon there)
DONOR_LABELS = """
import sys, bpy
bpy.ops.preferences.addon_install(filepath=sys.argv[sys.argv.index("--") + 1])
bpy.ops.preferences.addon_enable(module="hst_mod_addon")
import hst_mod_addon
class Layout:
    def prop(self, *a, **k):
        pass
    def label(self, text, icon="NONE"):
        print("LABEL", repr(text))
scene = bpy.context.scene
for ob in list(scene.objects):
    bpy.data.objects.remove(ob)
hst_mod_addon.draw_donor(Layout(), scene)  # no Starter_Rig
bpy.ops.object.armature_add()
bpy.context.object.name = hst_mod_addon.RIG
hst_mod_addon.draw_donor(Layout(), scene)  # the Starter's rig
"""
LABEL_WIDTH = 34


def test_donor_menu_labels_read_whole(tmp_path):
    if not os.path.isfile(BLENDER) and not shutil.which(BLENDER):
        pytest.skip("no Blender on this machine")
    script = tmp_path / "labels.py"
    script.write_text(DONOR_LABELS)
    env = {k: v for k, v in os.environ.items() if not k.startswith("BLENDER_USER_")}
    env["BLENDER_USER_RESOURCES"] = str(tmp_path / "home")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script),
                        "--", COMMITTED], capture_output=True, text=True, timeout=300, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    import ast
    labels = [ast.literal_eval(line[6:]) for line in r.stdout.splitlines() if line.startswith("LABEL ")]
    assert len(labels) >= 2, r.stdout + r.stderr
    long = [t for t in labels if len(t) > LABEL_WIDTH]
    assert not long, f"cut off beside the Donor menu (over {LABEL_WIDTH} characters): {long}"


# B3: the help line under Load donor's moves reads whole in the sidebar's HST mod tab at its default width
MOTIONS_LABELS = """
import sys, bpy
bpy.ops.preferences.addon_install(filepath=sys.argv[sys.argv.index("--") + 1])
bpy.ops.preferences.addon_enable(module="hst_mod_addon")
import hst_mod_addon, hst_motions
class Layout:
    def operator(self, *a, **k):
        pass
    def prop(self, *a, **k):
        pass
    def label(self, text, icon="NONE"):
        print("LABEL", repr(text))
scene = bpy.context.scene
bpy.data.actions.new(sorted(hst_motions.hst_disc.NAMES)[0])  # one donor's move loaded
hst_mod_addon.draw_motions(Layout(), scene)
"""


def test_motions_labels_read_whole(tmp_path):
    if not os.path.isfile(BLENDER) and not shutil.which(BLENDER):
        pytest.skip("no Blender on this machine")
    script = tmp_path / "labels.py"
    script.write_text(MOTIONS_LABELS)
    env = {k: v for k, v in os.environ.items() if not k.startswith("BLENDER_USER_")}
    env["BLENDER_USER_RESOURCES"] = str(tmp_path / "home")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script),
                        "--", COMMITTED], capture_output=True, text=True, timeout=300, env=env)
    assert r.returncode == 0, r.stdout + r.stderr
    import ast
    labels = [ast.literal_eval(line[6:]) for line in r.stdout.splitlines() if line.startswith("LABEL ")]
    assert labels, r.stdout + r.stderr
    long = [t for t in labels if len(t) > LABEL_WIDTH]
    assert not long, f"cut off under Load donor's moves (over {LABEL_WIDTH} characters): {long}"
