"""examples/starter: make_blend.py rebuilds starter.blend, and makemod turns it (and the committed one) into a mod
whose costume passes every check.py line (all OK, no WARN), with its face channels, one packed texture and the
mod.json beside it.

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
import glb  # noqa: E402
import makemod  # noqa: E402

BLENDER = os.environ.get("BLENDER") or shutil.which("blender") or "/usr/bin/blender"
FACE = {"blink_eye", "joy_eye", "joy_mouth", "anger_eye", "anger_mouth", "sorrow_eye", "sorrow_mouth",
        "doki_eye", "doki_mouth"}
PARTS = {"Head", "Hair", "Neck", "Torso", "Shorts"} | {f"{p}.{s}" for s in "LR" for p in
                                                      ("UpperArm", "Forearm", "Hand", "Thigh", "Calf", "Sock", "Shoe")}


def need_blender():
    if not os.path.isfile(BLENDER) and not shutil.which(BLENDER):
        pytest.skip("no Blender on this machine")


@pytest.fixture(scope="module")
def rebuilt(tmp_path_factory):
    """make_blend.py's .blend, written beside a copy of mod.json."""
    need_blender()
    d = tmp_path_factory.mktemp("starter")
    out = d / "starter.blend"
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", os.path.join(EX, "make_blend.py"), "--",
                        str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0 and out.is_file(), r.stdout + r.stderr
    shutil.copy(os.path.join(EX, "mod.json"), d / "mod.json")
    return out


def build(blend, out_dir):
    assert makemod.main([str(blend), "--out", str(out_dir)]) == 0
    return out_dir / "starter"


def assert_clean(folder, zpath):
    lines = makemod.run_check(str(folder / "model" / "c00.glb"))
    assert lines and all(level == "OK" for level, _, _ in lines), lines
    mod = json.loads((folder / "mod.json").read_text())
    want = json.load(open(os.path.join(EX, "mod.json"), encoding="utf-8"))
    assert mod == want
    assert makemod.mod_problems(mod, str(folder)) == []
    with zipfile.ZipFile(zpath) as z:
        assert sorted(z.namelist()) == ["mod.json", "model/c00.glb"]
    g, _ = glb.read(str(folder / "model" / "c00.glb"))
    targets = set().union(*(m.get("extras", {}).get("targetNames", []) for m in g["meshes"]))
    assert FACE <= targets
    assert len(g.get("images", [])) == 1 and len(g.get("materials", [])) == 1
    assert PARTS <= {m.get("name") for m in g["meshes"]}, sorted(m.get("name") for m in g["meshes"])


def test_rebuilt_blend_makes_a_clean_mod(rebuilt, tmp_path):
    folder = build(rebuilt, tmp_path)
    assert_clean(folder, tmp_path / "starter.zip")


def test_committed_blend_makes_a_clean_mod(tmp_path):
    need_blender()
    folder = build(os.path.join(EX, "starter.blend"), tmp_path)
    assert_clean(folder, tmp_path / "starter.zip")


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
    """starter.blend has not drifted from make_blend.py, and the rebuild leaves no .blend1 backup."""
    assert scene(os.path.join(EX, "starter.blend"), tmp_path) == scene(rebuilt, tmp_path)
    assert not os.path.exists(str(rebuilt) + "1")


def test_blend_opens_upright_and_easy_to_change(tmp_path):
    """The committed .blend: Z up with the feet on the floor, 54 bones, the texture packed, the face's shape keys on
    the Head."""
    need_blender()
    s = scene(os.path.join(EX, "starter.blend"), tmp_path)
    assert s["bones"] == 54
    assert s["packed"] == ["starter_texture.png"]
    assert set(s["keys"]) == {"Head"} and FACE <= set(s["keys"]["Head"])
    assert abs(s["low"]) < 1e-4 and s["head_z"] > s["pelvis_z"] > 0.5 and 1.4 < s["high"] < 1.8
