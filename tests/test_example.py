"""examples/starter*: make_blend.py rebuilds each Starter .blend (Ashley's in examples/starter, and one per other HST
body: --character N), and makemod turns it (and the committed one) into a mod whose costume passes every check.py
line (all OK, no WARN), with its face channels, one packed texture and the mod.json beside it, whose donor, params.base,
ai_row and hand are that character's. The add-on's Donor menu reshapes Starter_Rig onto a character's joints and
its export writes that character into mod.json.

python3 -m pytest tests/test_example.py
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = os.path.join(ROOT, "examples", "starter")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools/rerig"))
sys.path.insert(0, os.path.join(ROOT, "tools/psp2gltf"))
sys.path.insert(0, os.path.join(ROOT, "tools/blender"))
import glb  # noqa: E402
import hst_bodies  # noqa: E402
import makemod  # noqa: E402

BLENDER = os.environ.get("BLENDER") or shutil.which("blender") or "/usr/bin/blender"
FACE = {"blink_eye", "joy_eye", "joy_mouth", "anger_eye", "anger_mouth", "sorrow_eye", "sorrow_mouth",
        "doki_eye", "doki_mouth"}
PARTS = {"Head", "Hair", "Neck", "Torso", "Shorts"} | {f"{p}.{s}" for s in "LR" for p in
                                                      ("UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Sock", "Shoe")}
# one Starter per HST body: (its character, the folder under examples/, the .blend's name)
VARIANTS = [(0, "starter", "starter.blend")] + [
    (n, f"starter_{hst_bodies.slug(n)}", f"starter_{hst_bodies.slug(n)}.blend") for n, _ in hst_bodies.bodies() if n]
IDS = [v[1] for v in VARIANTS]


def need_blender():
    if not os.path.isfile(BLENDER) and not shutil.which(BLENDER):
        pytest.skip("no Blender on this machine")


def committed(v):
    return os.path.join(ROOT, "examples", v[1], v[2])


@pytest.fixture(scope="module", params=VARIANTS, ids=IDS)
def rebuilt(request, tmp_path_factory):
    """(variant, make_blend.py's .blend for it, with the mod.json make_blend writes beside it)."""
    need_blender()
    n, folder, name = request.param
    d = tmp_path_factory.mktemp(folder)
    out = d / name
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(EX, "make_blend.py"), "--",
                        str(out), "--character", str(n)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and out.is_file() and (d / "mod.json").is_file(), r.stdout + r.stderr
    return request.param, out


def build(blend, out_dir, capsys):
    capsys.readouterr()
    assert makemod.main([str(blend), "--out", str(out_dir)]) == 0
    said = capsys.readouterr().out
    assert "WARN" not in said and "FAIL" not in said, said
    mod = json.load(open(os.path.join(os.path.dirname(str(blend)), "mod.json"), encoding="utf-8"))
    return out_dir / mod["id"]


def assert_clean(v, folder, zpath):
    n = v[0]
    lines = makemod.run_check(str(folder / "model" / "c00.glb"))
    assert lines and all(level == "OK" for level, _, _ in lines), lines
    mod = json.loads((folder / "mod.json").read_text())
    want = json.load(open(os.path.join(ROOT, "examples", v[1], "mod.json"), encoding="utf-8"))
    assert mod == want
    assert (mod["donor"], mod["params"]["base"], mod["ai_row"], mod["hand"]) == (n, n, n, hst_bodies.hand(n))
    assert mod["params"]["override"] == {}
    assert makemod.mod_problems(mod, str(folder)) == []
    with zipfile.ZipFile(zpath) as z:
        assert sorted(z.namelist()) == ["mod.json", "model/c00.glb"]
    g, b = glb.read(str(folder / "model" / "c00.glb"))
    targets = set().union(*(m.get("extras", {}).get("targetNames", []) for m in g["meshes"]))
    assert FACE <= targets
    assert len(g.get("images", [])) == 1 and len(g.get("materials", [])) == 1
    assert PARTS <= {m.get("name") for m in g["meshes"]}, sorted(m.get("name") for m in g["meshes"])
    # the mod is at the character's own size: its hips as high as theirs
    want_hip = hst_bodies.load()["characters"][n]["bip01_height"]
    assert abs(makemod.bip01_height(str(folder / "model" / "c00.glb")) - want_hip) < 2e-3


def test_rebuilt_blend_makes_a_clean_mod(rebuilt, tmp_path, capsys):
    v, blend = rebuilt
    folder = build(blend, tmp_path, capsys)
    assert_clean(v, folder, tmp_path / f"{folder.name}.zip")


@pytest.mark.parametrize("v", VARIANTS, ids=IDS)
def test_committed_blend_makes_a_clean_mod(v, tmp_path, capsys):
    need_blender()
    folder = build(committed(v), tmp_path, capsys)
    assert_clean(v, folder, tmp_path / f"{folder.name}.zip")


SCENE = """
import sys, bpy
out = sys.argv[sys.argv.index("--") + 1]
heads = [o for o in bpy.data.objects if o.type == "MESH" and o.data.shape_keys]
rig = bpy.data.objects["Starter_Rig"]
low = min((o.matrix_world @ v.co).z for o in bpy.data.objects if o.type == "MESH" for v in o.data.vertices)
high = max((o.matrix_world @ v.co).z for o in bpy.data.objects if o.type == "MESH" for v in o.data.vertices)
open(out, "w").write(repr({
    "packed": [i.name for i in bpy.data.images if i.packed_file],
    "keys": {o.name: [k.name for k in o.data.shape_keys.key_blocks] for o in heads},
    "bones": len(rig.data.bones), "low": low,
    "meshes": sorted((o.name, len(o.data.vertices), round(sum((o.matrix_world @ v.co).z for v in o.data.vertices), 4))
                     for o in bpy.data.objects if o.type == "MESH"), "high": high,
    "joints": {b.name: tuple(round(x, 4) for x in b.head_local) for b in rig.data.bones},
    "base": bpy.context.scene.get("hst_donor"),
    "head_z": rig.data.bones["Bip01Head"].head_local.z, "pelvis_z": rig.data.bones["Bip01Pelvis"].head_local.z}))
"""


def scene(blend, tmp_path):
    script, out = tmp_path / "scene.py", tmp_path / "scene.txt"
    script.write_text(SCENE)
    r = subprocess.run([BLENDER, "-b", str(blend), "--python", str(script), "--", str(out)],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and out.is_file(), r.stdout + r.stderr
    return eval(out.read_text())  # noqa: S307 (our own script's repr)


def test_committed_blend_is_what_make_blend_makes(rebuilt, tmp_path):
    """Each committed .blend has not drifted from make_blend.py, and the rebuild leaves no .blend1 backup."""
    v, blend = rebuilt
    assert scene(committed(v), tmp_path) == scene(blend, tmp_path)
    assert not os.path.exists(str(blend) + "1")


def joints_of(n):
    """Character n's joints in Blender space, rounded as SCENE rounds them."""
    return {k: (round(-p[0], 4), round(-p[2], 4), round(-p[1], 4))
            for k, p in hst_bodies.load()["characters"][n]["bind_positions"].items()}


def same_joints(got, want):
    return set(got) == set(want) and all(max(abs(a - b) for a, b in zip(got[k], want[k])) < 2e-4 for k in want)


@pytest.mark.parametrize("v", VARIANTS, ids=IDS)
def test_blend_opens_upright_and_easy_to_change(v, tmp_path):
    """The committed .blend: Z up with the feet on the floor, 54 bones at its character's joints, the texture packed,
    the face's shape keys on the Head."""
    need_blender()
    n = v[0]
    s = scene(committed(v), tmp_path)
    assert s["bones"] == 54
    assert s["packed"] == ["starter_texture.png"]
    assert set(s["keys"]) == {"Head"} and FACE <= set(s["keys"]["Head"])
    assert abs(s["low"]) < 1e-4 and s["head_z"] > s["pelvis_z"] > 0.3
    top = hst_bodies.load()["characters"][n]["bind_positions"]["Bip01Head"]
    assert s["high"] - -top[1] > 0.3  # the head (and hair) above the head joint, not sunk into the neck
    assert 1.1 < s["high"] < 1.9
    assert same_joints(s["joints"], joints_of(n))
    assert s["base"] == (n or None)


LEGS = """
import sys, bpy
out = sys.argv[sys.argv.index("--") + 1]
rig = bpy.data.objects["Starter_Rig"]
def zs(name, side=None):
    o = bpy.data.objects[name]
    return [(o.matrix_world @ v.co) for v in o.data.vertices]
got = {}
for s, side in (("L", 1), ("R", -1)):
    thigh = [p.z for p in zs(f"Thigh.{s}")]
    hem = min(p.z for p in zs("Shorts") if p.x * side > 0.02)
    got[s] = {"thigh_top": max(thigh), "hem": hem, "joint": rig.data.bones[f"Bip01{s}Thigh"].head_local.z}
open(out, "w").write(repr(got))
"""


@pytest.mark.parametrize("v", VARIANTS, ids=IDS)
def test_bare_thigh_stays_inside_the_shorts_leg(v, tmp_path):
    """The bare thigh starts inside the shorts leg, below the hip joint: no skin up in the hips, where the shorts
    follow the pelvis and the thigh pokes out of them when the leg swings (the idle pose)."""
    need_blender()
    script, out = tmp_path / "legs.py", tmp_path / "legs.txt"
    script.write_text(LEGS)
    r = subprocess.run([BLENDER, "-b", committed(v), "--python", str(script), "--", str(out)],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and out.is_file(), r.stdout + r.stderr
    for s, g in eval(out.read_text()).items():  # noqa: S307 (our own script's repr)
        # a quarter of the way down from the hip joint to the shorts' hem, at least (bodies differ in size)
        assert g["hem"] < g["thigh_top"] < g["joint"] - 0.25 * (g["joint"] - g["hem"]), (s, g)


def test_every_body_has_a_starter_and_every_character_a_body():
    """One committed Starter per HST body, and each of the 14 characters belongs to one of them."""
    assert len(VARIANTS) == len({c["body"] for c in hst_bodies.load()["characters"]})
    assert sorted(c for _, cs in hst_bodies.bodies() for c in cs) == list(range(14))
    for v in VARIANTS:
        assert os.path.isfile(committed(v)) and os.path.isfile(os.path.join(ROOT, "examples", v[1], "mod.json"))
    assert hst_bodies.character("Big Chief") == hst_bodies.character("big_chief") == hst_bodies.character("7") == 7
    with pytest.raises(ValueError):
        hst_bodies.character("14")


# the add-on's Donor menu: picked on the committed Starter (Ashley), the rig and its meshes take Cody's joints,
# and the export's mod.json plays as Cody
ADDON = """
import sys, bpy
addon_zip, out, report = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.preferences.addon_install(filepath=addon_zip)
bpy.ops.preferences.addon_enable(module="hst_mod_addon")
sc = bpy.context.scene
assert sc.get("hst_donor") is None
sc.hst_donor = "1"
assert sc.hst_donor == "1" and sc["hst_donor"] == 1  # the menu shows the scene's own setting
rig = bpy.data.objects["Starter_Rig"]
low = min((o.matrix_world @ v.co).z for o in bpy.data.objects if o.type == "MESH" for v in o.data.vertices)
result = bpy.ops.export_scene.hst_mod(filepath=out)
open(report, "w").write(repr({"result": sorted(result), "low": low,
                              "joints": {b.name: tuple(round(x, 4) for x in b.head_local) for b in rig.data.bones}}))
"""


def test_addon_donor_menu_reshapes_and_sets_mod_json(tmp_path):
    need_blender()
    addon_zip = tmp_path / "hst_mod_addon.zip"
    makemod.build_addon_zip(str(addon_zip))
    work = tmp_path / "work"  # a copy, so the committed .blend and mod.json are never touched
    shutil.copytree(EX, work, ignore=shutil.ignore_patterns("make_blend.py"))
    script, report, out = tmp_path / "addon.py", tmp_path / "report.txt", tmp_path / "exported" / "starter.zip"
    out.parent.mkdir()
    script.write_text(ADDON)
    home = tmp_path / "home"
    env = dict(os.environ, BLENDER_USER_SCRIPTS=str(home / "scripts"), BLENDER_USER_CONFIG=str(home / "config"))
    r = subprocess.run([BLENDER, "-b", str(work / "starter.blend"), "--python", str(script), "--", str(addon_zip),
                        str(out), str(report)], capture_output=True, text=True, timeout=300, env=env)
    assert r.returncode == 0 and report.is_file(), r.stdout + r.stderr
    got = eval(report.read_text())  # noqa: S307 (our own script's repr)
    assert got["result"] == ["FINISHED"], r.stdout
    assert same_joints(got["joints"], joints_of(1))
    assert abs(got["low"]) < 1e-4
    with zipfile.ZipFile(out) as z:
        mod = json.loads(z.read("mod.json"))
        z.extract("model/c00.glb", tmp_path / "x")
    assert (mod["donor"], mod["params"]["base"], mod["ai_row"], mod["hand"]) == (1, 1, 1, "right")
    assert mod["id"] == "starter" and "Cody" in mod["donor_why"]
    assert json.loads((out.parent / "starter" / "mod.json").read_text()) == mod
    assert abs(makemod.bip01_height(str(tmp_path / "x" / "model" / "c00.glb")) - 0.9048) < 2e-3
    assert json.load(open(os.path.join(EX, "mod.json"), encoding="utf-8"))["donor"] == 0
