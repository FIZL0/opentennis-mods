"""tools/makemod.py: a rig built from standard/hst_skeleton.json, round-tripped through headless Blender (as a .glb
exported with default settings, and as a .blend), becomes a mod folder whose costumes check.py passes and a zip of
only the file types the game takes.

python3 -m pytest tests/test_makemod.py
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools/rerig"))
sys.path.insert(0, os.path.join(ROOT, "tools/psp2gltf"))
import check  # noqa: E402
import glb  # noqa: E402
import makemod  # noqa: E402
import rerig  # noqa: E402

BLENDER = os.environ.get("BLENDER") or shutil.which("blender") or "/usr/bin/blender"
ALLOWED = {"json", "glb", "png", "webp", "tm2", "wav", "ogg"}

# Blender's side of the round trip: import the rig with default settings, export it with default settings (plus
# Custom Properties, as the guide says), and save it as a .blend
ROUND_TRIP = """
import sys, bpy
src, out_glb, out_blend = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
bpy.ops.export_scene.gltf(filepath=out_glb, export_format="GLB", export_extras=True)
bpy.ops.wm.save_as_mainfile(filepath=out_blend)
"""


def make_rig(path):
    """An HST-standard character: the 54 joints of standard/hst_skeleton.json at their bind pose under `game_space`,
    a small box on each joint weighted wholly to it, and every face channel as a morph target."""
    J, std = rerig.load_standard()
    out = glb.Builder()
    root = out.node(name="game_space", rotation=rerig.GAME_SPACE, children=[])
    idx = {}
    for j in std["joints"]:  # parents come first in the file
        n, p = j["name"], j["parent"]
        loc = np.linalg.inv(J[p][1]) @ J[n][1] if p else J[n][1]
        idx[n] = out.node(name=n, translation=[float(x) for x in loc[:3, 3]],
                          rotation=[float(x) for x in rerig.mat_quat(loc[:3, :3])], children=[])
        out.g["nodes"][idx[p] if p else root]["children"].append(idx[n])
    names = [j["name"] for j in std["joints"]]
    cube = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], dtype=np.float64) * 0.02
    faces = [[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1],
             [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]]
    pos, joints, idxs = [], [], []
    for k, n in enumerate(names):
        pos.append(cube + J[n][1][:3, 3])
        joints += [[k, 0, 0, 0]] * 8
        idxs += [[a + 8 * k for a in f] for f in faces]
    pos = np.concatenate(pos)
    pos[:, 1] = np.minimum(pos[:, 1], 0.0)  # nothing below the floor (y down)
    weights = np.tile([1.0, 0, 0, 0], (len(pos), 1))
    targets = []
    for c in std["face_channels"]:
        d = np.zeros_like(pos)
        d[8 * names.index("Bip01Head"):8 * names.index("Bip01Head") + 8, 2] = 0.005
        targets.append({"POSITION": out.accessor(d, glb.FLOAT, "VEC3", minmax=True)})
    prim = {"attributes": {"POSITION": out.accessor(pos, glb.FLOAT, "VEC3", minmax=True),
                           "JOINTS_0": out.accessor(np.array(joints), glb.USHORT, "VEC4"),
                           "WEIGHTS_0": out.accessor(weights, glb.FLOAT, "VEC4")},
            "indices": out.accessor(np.array(idxs).ravel(), glb.UINT, "SCALAR"), "targets": targets}
    mesh = out.add("meshes", {"name": "body", "primitives": [prim], "weights": [0.0] * len(targets),
                              "extras": {"targetNames": list(std["face_channels"])}})
    ibm = np.stack([np.linalg.inv(J[n][1]).T for n in names])
    skin = out.add("skins", {"joints": [idx[n] for n in names], "skeleton": idx["Bip01"],
                             "inverseBindMatrices": out.accessor(ibm, glb.FLOAT, "MAT4")})
    body = out.node(name="body", mesh=mesh, skin=skin)
    out.g["scenes"][0]["nodes"] = [root, body]
    for n in out.g["nodes"]:
        if not n.get("children"):
            n.pop("children", None)
    out.write(path)


def passes(path):
    """check.py on a costume -> its FAIL lines."""
    return [(lvl, text) for lvl, text, _ in makemod.run_check(path) if lvl == "FAIL"]


@pytest.fixture(scope="module")
def blender_files(tmp_path_factory):
    if not os.path.isfile(BLENDER) and not shutil.which(BLENDER):
        pytest.skip("no Blender on this machine")
    d = tmp_path_factory.mktemp("rig")
    rig = str(d / "rig.glb")
    make_rig(rig)
    assert passes(rig) == [], "the built rig itself must pass check.py"
    script = d / "round_trip.py"
    script.write_text(ROUND_TRIP)
    out_glb, out_blend = str(d / "blender_export" / "hero.glb"), str(d / "blend" / "hero.blend")
    os.makedirs(os.path.dirname(out_glb))
    os.makedirs(os.path.dirname(out_blend))
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", str(script), "--", rig, out_glb, out_blend],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and os.path.isfile(out_glb) and os.path.isfile(out_blend), r.stdout + r.stderr
    return rig, out_glb, out_blend


def test_blender_export_alone_fails_the_check(blender_files):
    """Why the rerig step is needed: Blender's export with default settings is in Y-up world space."""
    _, out_glb, _ = blender_files
    assert passes(out_glb), "a raw Blender export was expected to FAIL check.py (its root rotation)"


def zip_ok(zpath):
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
    assert "mod.json" in names
    assert all(n.rsplit(".", 1)[-1].lower() in ALLOWED for n in names), names
    assert not any(n.endswith("/") for n in names), names
    return names


def test_glb_from_blender_makes_a_mod(blender_files, tmp_path):
    _, out_glb, _ = blender_files
    assert makemod.main([out_glb, "--out", str(tmp_path)]) == 0
    folder = tmp_path / "hero"
    mod = json.loads((folder / "mod.json").read_text())
    assert mod["standard"] == 1 and mod["id"] == "hero" and mod["name"] == "Hero"
    assert 0 <= mod["donor"] <= 13 and mod["params"]["base"] == mod["donor"] == mod["ai_row"]
    assert mod["hand"] == "right" and mod["face"] == "morph" and mod["costumes"] == ["model/c00.glb"]
    assert makemod.mod_problems(mod, str(folder)) == []
    assert passes(str(folder / "model/c00.glb")) == []
    assert sorted(zip_ok(str(tmp_path / "hero.zip"))) == ["mod.json", "model/c00.glb"]


def test_blend_makes_a_mod_with_its_mod_json(blender_files, tmp_path):
    """A .blend with a mod.json and a voice folder beside it: the given fields are kept, voice wavs copied, other
    file types left out of the zip."""
    _, _, out_blend = blender_files
    src = tmp_path / "src"
    (src / "voice").mkdir(parents=True)
    shutil.copy(out_blend, src / "hero.blend")
    (src / "voice" / "P_0.wav").write_bytes(b"RIFF")
    (src / "voice" / "notes.txt").write_text("not for the game")
    (src / "mod.json").write_text(json.dumps({"standard": 1, "id": "my_hero", "name": "My Hero", "donor": 3,
                                              "hand": "left", "params": {"base": 3, "override": {}}, "ai_row": 5,
                                              "face": "morph", "voice": "voice/"}))
    assert makemod.main([str(src / "hero.blend"), "--out", str(tmp_path / "out")]) == 0
    folder = tmp_path / "out" / "my_hero"
    mod = json.loads((folder / "mod.json").read_text())
    assert (mod["donor"], mod["hand"], mod["ai_row"], mod["costumes"]) == (3, "left", 5, ["model/c00.glb"])
    assert passes(str(folder / "model/c00.glb")) == []
    assert sorted(zip_ok(str(tmp_path / "out" / "my_hero.zip"))) == ["mod.json", "model/c00.glb", "voice/P_0.wav"]


def snapshot(folder):
    """Every file under folder -> its bytes, by its path in the folder."""
    out = {}
    for base, _, files in os.walk(folder):
        for f in files:
            full = os.path.join(base, f)
            out[os.path.relpath(full, folder)] = open(full, "rb").read()
    return out


def test_a_modders_own_folder_is_never_removed(blender_files, tmp_path, capsys):
    """The first-mod guide's slip (B1): the .blend's own folder is named after the id and --out is its parent, so the
    mod's folder is that very folder. Every file in it survives as it was; the zip is still made, and it says why."""
    _, _, out_blend = blender_files
    src = tmp_path / "my_hero"
    src.mkdir()
    shutil.copy(out_blend, src / "starter.blend")
    (src / "paint.png").write_bytes(b"\x89PNG painted")
    (src / "mod.json").write_text(json.dumps({"standard": 1, "id": "my_hero", "name": "My Hero", "donor": 3,
                                              "hand": "left", "params": {"base": 3, "override": {}}, "ai_row": 5,
                                              "face": "morph"}))
    before = snapshot(src)
    assert makemod.main([str(src / "starter.blend"), "--out", str(tmp_path)]) == 0
    said = capsys.readouterr().out
    assert snapshot(src) == before, "the modder's own files must survive as they were"
    assert "wasn't written" in said and str(src) in said, said
    assert sorted(zip_ok(str(tmp_path / "my_hero.zip"))) == ["mod.json", "model/c00.glb"]


def test_an_earlier_export_is_replaced(blender_files, tmp_path):
    """A folder holding only what makemod writes (an earlier export) is still replaced: a stale costume goes."""
    _, out_glb, _ = blender_files
    old = tmp_path / "hero"
    (old / "model").mkdir(parents=True)
    (old / "model" / "c01.glb").write_bytes(b"old costume")
    (old / "mod.json").write_text("{}")
    assert makemod.main([out_glb, "--out", str(tmp_path)]) == 0
    assert sorted(snapshot(old)) == [".makemod", "mod.json", os.path.join("model", "c00.glb")]
    assert json.loads((old / "mod.json").read_text())["id"] == "hero"
    assert makemod.main([out_glb, "--out", str(tmp_path)]) == 0, "its own earlier export is replaced again"
    assert ".makemod" not in zip_ok(str(tmp_path / "hero.zip"))


@pytest.mark.parametrize("added", ["textures/skin.png", "voice/P_0.wav", "notes.txt"])
def test_a_file_added_to_an_earlier_export_keeps_it(blender_files, tmp_path, capsys, added):
    """A file the modder put in an earlier export's folder, even one of a kind makemod writes, is never removed."""
    _, out_glb, _ = blender_files
    assert makemod.main([out_glb, "--out", str(tmp_path)]) == 0
    mine = tmp_path / "hero" / added
    mine.parent.mkdir(exist_ok=True)
    mine.write_bytes(b"the modder's own")
    before = snapshot(tmp_path / "hero")
    assert makemod.main([out_glb, "--out", str(tmp_path)]) == 0
    assert snapshot(tmp_path / "hero") == before
    assert added in capsys.readouterr().out
    assert (tmp_path / "hero.zip").is_file()


def test_a_folder_from_before_the_list_keeps_all_but_mod_json_and_costumes(tmp_path):
    """No list of what makemod wrote: only mod.json and model/cNN.glb are surely its own."""
    (tmp_path / "voice").mkdir()
    (tmp_path / "voice" / "P_0.wav").write_bytes(b"RIFF")
    (tmp_path / "model").mkdir()
    (tmp_path / "model" / "c00.glb").write_bytes(b"glTF")
    (tmp_path / "mod.json").write_text("{}")
    assert makemod.own_files(str(tmp_path)) == ["voice/P_0.wav"]


def test_runs_under_blenders_python(blender_files, tmp_path):
    """`blender -b --python tools/makemod.py -- MODEL.blend`: Blender's own Python, scipy kept out, makes the mod."""
    _, _, out_blend = blender_files
    guard = tmp_path / "no_scipy.py"
    guard.write_text("import sys\nsys.modules['scipy'] = None\n")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", str(guard), "--python",
                        os.path.join(ROOT, "tools/makemod.py"), "--", out_blend, "--out", str(tmp_path)],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "DONE" in r.stdout
    assert passes(str(tmp_path / "hero" / "model/c00.glb")) == []
    zip_ok(str(tmp_path / "hero.zip"))


# the Donor menu, as the add-on does it: the scene's hst_donor set and Starter_Rig reshaped to that character
PICK_DONOR = """
import os, sys, bpy
src, n, out = sys.argv[sys.argv.index("--") + 1:]
sys.path.insert(0, os.path.join({root!r}, "tools", "blender"))
import hst_bodies
bpy.ops.wm.open_mainfile(filepath=src)
scene = bpy.context.scene
scene["hst_donor"] = int(n)
hst_bodies.reshape(scene.objects["Starter_Rig"], int(n))
bpy.ops.wm.save_as_mainfile(filepath=out)
"""


def test_blend_takes_the_donor_picked_in_the_donor_menu(tmp_path):
    """The Starter .blend with Carol picked in the Donor menu, its mod.json (Ashley's) beside it: makemod writes
    Carol as donor, params.base and ai_row, with her hand, as the add-on's export does."""
    if not os.path.isfile(BLENDER) and not shutil.which(BLENDER):
        pytest.skip("no Blender on this machine")
    src = tmp_path / "my_work"
    src.mkdir()
    shutil.copy(os.path.join(ROOT, "examples/starter/mod.json"), src / "mod.json")
    script = tmp_path / "pick_donor.py"
    script.write_text(PICK_DONOR.replace("{root!r}", repr(ROOT)))
    carol = 6
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", str(script), "--",
                        os.path.join(ROOT, "examples/starter/starter.blend"), str(carol), str(src / "starter.blend")],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and (src / "starter.blend").is_file(), r.stdout + r.stderr
    assert makemod.main([str(src / "starter.blend"), "--out", str(tmp_path / "out")]) == 0
    mod = json.loads((tmp_path / "out" / "starter" / "mod.json").read_text())
    assert (mod["donor"], mod["params"]["base"], mod["ai_row"], mod["hand"]) == (carol, carol, carol, "left")
    with zipfile.ZipFile(tmp_path / "out" / "starter.zip") as z:
        zmod = json.loads(z.read("mod.json"))
    assert (zmod["donor"], zmod["params"]["base"], zmod["ai_row"], zmod["hand"]) == (carol, carol, carol, "left")


def test_plain_words_for_a_bad_mod_json(blender_files, tmp_path, capsys):
    _, out_glb, _ = blender_files
    bad = tmp_path / "mod.json"
    bad.write_text(json.dumps({"standard": 1, "id": "x", "name": "X", "donor": 20, "hand": "right",
                               "params": {"base": 0}, "ai_row": 0, "face": "smile"}))
    assert makemod.main([out_glb, "--mod", str(bad), "--out", str(tmp_path)]) == 1
    said = capsys.readouterr().out
    assert "`donor` must be an HST character number 0–13" in said and "`face` must be one of" in said
    assert not (tmp_path / "x.zip").exists()


def test_no_armature_is_said_plainly(tmp_path, capsys):
    out = glb.Builder()
    pos = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], dtype=np.float64)
    m = out.add("meshes", {"primitives": [{"attributes": {"POSITION": out.accessor(pos, glb.FLOAT, "VEC3", minmax=True)}}]})
    out.g["scenes"][0]["nodes"] = [out.node(name="tri", mesh=m)]
    out.write(str(tmp_path / "tri.glb"))
    assert makemod.main([str(tmp_path / "tri.glb"), "--out", str(tmp_path)]) == 1
    assert "has no armature" in capsys.readouterr().out


def test_mat_quat_needs_no_scipy():
    """rerig.mat_quat in numpy alone: a rotation back to its own matrix, a scaled one to the nearest rotation."""
    rng = np.random.default_rng(0)
    for _ in range(200):
        q = rng.normal(size=4)
        q /= np.linalg.norm(q)
        R = rerig.quat_mat(q)
        assert np.allclose(rerig.quat_mat(rerig.mat_quat(R)), R, atol=1e-9)
        assert np.allclose(rerig.quat_mat(rerig.mat_quat(R * 1.7)), R, atol=1e-9)
    src = open(os.path.join(ROOT, "tools/rerig/rerig.py")).read()
    assert "import scipy" not in src and "from scipy" not in src
