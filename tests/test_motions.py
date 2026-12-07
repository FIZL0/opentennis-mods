"""The donor's own moves in Blender (F8): tools/hst_disc.py reads them from the person's Hot Shots Tennis disc image,
the add-on's Load donor's moves puts them on Starter_Rig as actions, and the export (add-on and makemod) puts only the
changed ones in the mod's motions.glb (tools/mod_motions.py), which the game's rules accept.

The disc is never in the repo: these tests find it as $HST_ISO, else an .iso under iso/ of this checkout or of the
repo's main checkout (git's common folder), and skip without one. The motions.glb check needs no disc.

python3 -m pytest tests/test_motions.py
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import zipfile

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "tools/psp2gltf"), os.path.join(ROOT, "tools/rerig"),
                os.path.join(ROOT, "tools/blender")]
import check  # noqa: E402
import glb  # noqa: E402
import hst_bodies  # noqa: E402
import hst_disc  # noqa: E402
import makemod  # noqa: E402
import mod_motions  # noqa: E402
from rerig import norm, worlds  # noqa: E402

BLENDER = os.environ.get("BLENDER") or shutil.which("blender") or "/usr/bin/blender"


def find_iso():
    """The person's Hot Shots Tennis (USA) disc image, or None."""
    if os.environ.get("HST_ISO"):
        return os.environ["HST_ISO"]
    roots = [ROOT]
    try:
        common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=ROOT,
                                capture_output=True, text=True, timeout=10).stdout.strip()
        if common:
            roots.append(os.path.dirname(common))
    except OSError:
        pass
    for r in roots:
        for p in sorted(glob.glob(os.path.join(r, "iso", "**", "*.iso"), recursive=True)):
            try:
                hst_disc.open_disc(p).close()
                return p
            except (hst_disc.DiscError, OSError):
                continue
    return None


@pytest.fixture(scope="module")
def iso():
    p = find_iso()
    if not p:
        pytest.skip("no Hot Shots Tennis disc image (set HST_ISO, or put the .iso in iso/)")
    return p


def need_blender():
    if not os.path.isfile(BLENDER) and not shutil.which(BLENDER):
        pytest.skip("no Blender on this machine")


# --- the disc -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("n", [0, 1])
def test_disc_gives_each_characters_motions_on_its_own_body(iso, n):
    sk, mos = hst_disc.motions(iso, n)
    assert {"sh_f_t", "sh_b_t", "re_gu", "re_di", "mo_run_f", "sh_serve_t"} <= set(mos)
    assert set(mos) <= set(hst_disc.NAMES)
    assert all(mo.frames > 10 for mo in mos.values())
    assert {"joy_eye", "joy_mouth"} <= set(mos["re_gu"].face)  # a won point's face (Ashley's has no blink)
    # the body the moves are drawn on is the one the Donor menu reshapes Starter to (hst_bodies.json)
    G0 = sk.rest_worlds()
    want = hst_bodies.load()["characters"][n]["bind_positions"]
    far = max(np.linalg.norm(G0[sk.index[k]][0][3, :3] - np.array(p)) for k, p in want.items())
    assert far < 1e-3, far


def test_not_the_game_is_refused_in_plain_words(tmp_path):
    p = tmp_path / "x.iso"
    p.write_bytes(b"\0" * 40000)
    with pytest.raises(hst_disc.DiscError, match="isn't a disc image"):
        hst_disc.motions(str(p), 0)


# --- motions.glb's check (no disc) --------------------------------------------------------------------------------

def tiny_motions(path, clips):
    """A motions.glb of clips [(name, frames, weights or None)] on one joint."""
    o = glb.Builder()
    j = o.node(name="Bip01")
    o.g["scenes"][0]["nodes"] = [j]
    face = None
    for name, frames, w in clips:
        t = o.accessor(np.arange(frames + 1, dtype=np.float32) / 60, glb.FLOAT, "SCALAR", minmax=True)
        q = np.tile(np.array([0, 0, 0, 1], np.float32), (frames + 1, 1))
        sm = [{"input": t, "output": o.accessor(q, glb.FLOAT, "VEC4")}]
        ch = [{"sampler": 0, "target": {"node": j, "path": "rotation"}}]
        if w is not None:
            face = face if face is not None else o.node(name="face", extras={"targetNames": ["joy_eye"]})
            sm.append({"input": t, "output": o.accessor(np.full(frames + 1, w, np.float32), glb.FLOAT, "SCALAR")})
            ch.append({"sampler": 1, "target": {"node": face, "path": "weights"}})
        o.add("animations", {"name": name, "samplers": sm, "channels": ch})
    o.write(str(path))


def test_check_passes_good_clips_and_takes(tmp_path):
    p = tmp_path / "motions.glb"
    tiny_motions(p, [("sh_f_t", 60, 0.5), ("sh_f_t.1", 70, None), ("re_gu", 20, None)])
    got = mod_motions.check(str(p), {"sh_f_t": 60, "re_gu": 47})
    assert [lvl for lvl, _ in got] == ["OK"] * 3, got


@pytest.mark.parametrize("clips, frames, says", [
    ([("sh_f_t", 40, None)], {"sh_f_t": 60}, "shorter than the donor's sh_f_t"),
    ([("sh_f_t.1", 60, None)], {}, "which motions.glb lacks"),
    ([("sh_f_t", 60, None), ("sh_f_t.x", 60, None)], {}, "whole number"),
    ([("forehand", 60, None)], {}, "no HST motion is named forehand"),
    ([("re_gu", 20, 3.0)], {}, "outside -2..2"),
    ([("re_gu", 20, None), ("re_gu", 30, None)], {}, "two clips are named re_gu"),
])
def test_check_refuses_what_the_game_refuses(tmp_path, clips, frames, says):
    p = tmp_path / "motions.glb"
    tiny_motions(p, clips)
    got = mod_motions.check(str(p), frames)
    assert any(lvl == "FAIL" and says in text for lvl, text in got), got


def test_takes_and_copies_are_named_as_the_game_takes_them():
    import hst_motions
    assert hst_motions.export_name("sh_f_t") == ("sh_f_t", "sh_f_t")
    assert hst_motions.export_name("sh_f_t.001") == ("sh_f_t.1", "sh_f_t")
    assert hst_motions.export_name("re_gu.2") == ("re_gu.2", "re_gu")
    assert hst_motions.export_name("sh_f_t.000") is None
    assert hst_motions.export_name("Action") is None


# --- Blender: load, change, export --------------------------------------------------------------------------------

# Blender's side: install the add-on from its zip, open a Starter, pick its donor, Load donor's moves, change what
# `edit` says, export through File > Export > HST mod (.zip), save the .blend for makemod; report as JSON
RUN = r"""
import json, sys, bpy
addon_zip, blend, n, iso, out, saved, edit, report = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.preferences.addon_install(filepath=addon_zip)
bpy.ops.preferences.addon_enable(module="hst_mod_addon")
import hst_mod_addon
bpy.ops.wm.open_mainfile(filepath=blend)
scene = bpy.context.scene
scene.hst_donor = n
got = {"load": list(bpy.ops.hst.load_donor_motions(filepath=iso))}
got["iso_kept"] = hst_mod_addon.saved_iso(scene) == iso
hm = hst_mod_addon._motions()
got["actions"] = sorted(e for _a, e, _m in hm.motion_actions())
got["changed_before"] = [e for _a, e, _m in hm.changed()]
rig = scene.objects["Starter_Rig"]


def turn_head(act, by):
    for bag in hm._bags(act):
        for fc in bag.fcurves:
            if fc.data_path == 'pose.bones["Bip01Head"].rotation_quaternion' and fc.array_index == 1:
                for k in fc.keyframe_points:
                    k.co.y += by
                    k.handle_left.y += by
                    k.handle_right.y += by
                fc.update()


if edit != "none":
    turn_head(bpy.data.actions[edit], 0.4)
if edit == "sh_f_t":  # and a take of it: Blender's copy, its head turned the other way, no racket
    take = bpy.data.actions["sh_f_t"].copy()
    turn_head(take, -0.8)
    take["racket"] = False
    got["take"] = take.name
    again = bpy.data.actions["sh_f_t"].copy()  # named take 1 too: exported as the next free take
    again.name = "sh_f_t.1"
    turn_head(again, 0.3)
    got["again"] = again.name
got["changed"] = sorted(e for _a, e, _m in hm.changed())
got["export"] = list(bpy.ops.export_scene.hst_mod(filepath=out))
bpy.ops.wm.save_as_mainfile(filepath=saved)
open(report, "w").write(json.dumps(got))
"""


@pytest.fixture(scope="module")
def addon_zip(tmp_path_factory):
    need_blender()
    p = tmp_path_factory.mktemp("addon") / "hst_mod_addon.zip"
    makemod.build_addon_zip(str(p))
    return str(p)


def run_blender(tmp_path, addon_zip, example, n, iso, edit):
    work = tmp_path / "work"
    shutil.copytree(os.path.join(ROOT, "examples", example), work, ignore=shutil.ignore_patterns("make_blend.py"))
    script, report, out = tmp_path / "run.py", tmp_path / "report.json", tmp_path / "exported" / "mod.zip"
    out.parent.mkdir()
    script.write_text(RUN)
    home = tmp_path / "home"
    env = dict(os.environ, BLENDER_USER_SCRIPTS=str(home / "scripts"), BLENDER_USER_CONFIG=str(home / "config"),
               BLENDER_USER_EXTENSIONS=str(home / "extensions"))
    saved = tmp_path / "edited" / f"{example}.blend"
    saved.parent.mkdir()
    shutil.copyfile(work / "mod.json", saved.parent / "mod.json")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", str(script), "--",
                        addon_zip, str(work / f"{example}.blend"), str(n), iso, str(out), str(saved), edit,
                        str(report)], capture_output=True, text=True, timeout=600, env=env)
    assert r.returncode == 0 and report.is_file(), r.stdout[-3000:] + r.stderr[-3000:]
    return json.loads(report.read_text()), out, saved, r.stdout


def clip_worlds(path, name):
    """motions.glb's clip `name` -> (frames, {joint: [frames, 4, 4] glTF world}) over the costume's node tree."""
    g, b = glb.read(path)
    a = next(x for x in g["animations"] if x["name"] == name)
    ch = {(c["target"]["node"], c["target"]["path"]): glb.get_accessor(g, b, a["samplers"][c["sampler"]]["output"])
          for c in a["channels"]}
    n = len(next(iter(ch.values())))
    out = {}
    for f in range(n):
        gg = {"nodes": [dict(x) for x in g["nodes"]]}
        for (i, p), v in ch.items():
            if p in ("rotation", "translation"):
                gg["nodes"][i][p] = [float(x) for x in v[f]]
        W, _ = worlds(gg)
        for i, nd in enumerate(gg["nodes"]):
            out.setdefault(norm(nd.get("name", "")), []).append(W[i])
    return n, {k: np.array(v) for k, v in out.items()}, a


def assert_costume_passes_check(folder):
    buf = []
    import contextlib
    import io
    s = io.StringIO()
    with contextlib.redirect_stdout(s):
        check.check(os.path.join(folder, "model", "c00.glb"))
    buf = [line for line in s.getvalue().splitlines() if line.startswith(("FAIL", "WARN"))]
    assert not buf, buf


def test_cody_moves_one_changed_only_it_goes_in_the_mod(tmp_path, addon_zip, iso):
    got, out, saved, said = run_blender(tmp_path, addon_zip, "starter_cody", 1, iso, "re_gu")
    assert got["load"] == ["FINISHED"] and got["iso_kept"]
    assert {"sh_f_t", "re_gu", "re_di", "mo_run_f"} <= set(got["actions"])
    assert got["changed_before"] == [] and got["changed"] == ["re_gu"]
    assert got["export"] == ["FINISHED"], said[-3000:]
    with zipfile.ZipFile(out) as z:
        assert "motions.glb" in z.namelist()
        mod = json.loads(z.read("mod.json"))
    folder = out.parent / "starter_cody"
    assert mod["motions"] == "motions.glb" and mod["donor"] == 1
    path = str(folder / "motions.glb")
    g, _ = glb.read(path)
    assert [a["name"] for a in g["animations"]] == ["re_gu"]  # just the changed clip
    sk, mos = hst_disc.motions(iso, 1, only=["re_gu"])
    want = mos["re_gu"].frames
    assert [lvl for lvl, _ in mod_motions.check(path, {"re_gu": want})] == ["OK"]
    assert check.check(path)  # check.py, given the motions.glb
    assert_costume_passes_check(str(folder))
    # the clip is the disc's, but for the turned head: the feet and hands where the donor's are, the head not
    n, W, anim = clip_worlds(path, "re_gu")
    assert n == want + 1
    G = sk.worlds(mos["re_gu"].locals)
    for joint in ("Bip01", "Bip01LFoot", "Bip01RHand", "Racket"):
        disc = np.array([[-p[0], -p[1], p[2]] for p in G[sk.index[joint]][:n, 3, :3]])  # game space -> glTF
        assert np.abs(W[joint][:, :3, 3] - disc).max() < 1e-3, joint
    turned = [np.degrees(np.arccos(np.clip((np.trace(W["Bip01Head"][f][:3, :3].T @ W["Bip01Neck"][f][:3, :3])
                                            - 1) / 2, -1, 1))) for f in range(n)]
    assert max(turned) > 1
    # the face goes along (Starter's shape keys), and makemod gives the same from the saved .blend
    assert any(c["target"]["path"] == "weights" for c in anim["channels"])
    folder2, _ = makemod.make([str(saved)], out_dir=str(tmp_path / "cli"))
    g2, _ = glb.read(os.path.join(folder2, "motions.glb"))
    assert [a["name"] for a in g2["animations"]] == ["re_gu"]
    assert json.load(open(os.path.join(folder2, "mod.json")))["motions"] == "motions.glb"


def test_ashley_moves_unchanged_none_go_in_the_mod_and_a_take_brings_its_motion(tmp_path, addon_zip, iso):
    got, out, saved, said = run_blender(tmp_path, addon_zip, "starter", 0, iso, "none")
    assert got["load"] == ["FINISHED"] and got["changed"] == [] and got["export"] == ["FINISHED"]
    with zipfile.ZipFile(out) as z:
        assert "motions.glb" not in z.namelist()
        assert "motions" not in json.loads(z.read("mod.json"))
    # the same Ashley with sh_f_t changed and a take of it: both go in, the take without its racket
    t2 = tmp_path / "take"
    t2.mkdir()
    got, out, saved, said = run_blender(t2, addon_zip, "starter", 0, iso, "sh_f_t")
    assert (got["take"], got["again"]) == ("sh_f_t.001", "sh_f_t.1")
    assert got["changed"] == ["sh_f_t", "sh_f_t.1", "sh_f_t.2"], got
    path = str(out.parent / "starter" / "motions.glb")
    g, _ = glb.read(path)
    anims = {a["name"]: a for a in g["animations"]}
    assert set(anims) == {"sh_f_t", "sh_f_t.1", "sh_f_t.2"}
    assert anims["sh_f_t.1"].get("extras") == {"racket": False} and "extras" not in anims["sh_f_t"]
    want = hst_disc.motions(iso, 0, only=["sh_f_t"])[1]["sh_f_t"].frames
    assert all(lvl == "OK" for lvl, _ in mod_motions.check(path, {"sh_f_t": want}))
    assert check.check(path)  # check.py takes a motions.glb too
