"""A mod's motions.glb (standard §6 `motions`) from the moves a modder changed in Blender, and a check of one.

write(costume, baked, out)   the clips tools/blender/hst_motions.py `bake` wrote (JSON, glTF world space) as
                             motions.glb in the costume's own terms: its node tree, no meshes; per joint the clip's
                             world rotation change from the rig's rest carried onto the costume joint's rest, the
                             root (Bip01) moved as the rig's moved (scaled by the hips' height ratio); keys at 60 Hz;
                             a face as `weights` on a mesh-less `face` node; `racket` / `voice` as the clip's extras
check(path, frames)          what in a motions.glb the game would refuse: [(OK|FAIL, text)]. `frames`: {motion: the
                             donor clip's length in game frames}, for the length rule

Plain Python with numpy: makemod runs it outside Blender, after the costume is fitted onto the HST skeleton.
"""
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _d in (HERE, os.path.join(HERE, "psp2gltf"), os.path.join(HERE, "rerig")):
    if _d not in sys.path:
        sys.path.insert(0, _d)
import glb  # noqa: E402
import hst_disc  # noqa: E402
from rerig import mat_quat, node_mat, norm, worlds  # noqa: E402

FPS = 60.0
TAKE = re.compile(r"^(?P<base>.+?)(?:\.(?P<take>[^.]*))?$")


def sidecar(glb_path):
    """Where the Blender export leaves the changed moves next to the model it exported (`X.glb` -> `X.motions.json`)."""
    return os.path.splitext(glb_path)[0] + ".motions.json"


def _unit(m):
    u, _, vt = np.linalg.svd(m)
    r = u @ vt
    if np.linalg.det(r) < 0:
        u[:, -1] *= -1
        r = u @ vt
    return r


def write(costume, baked, out):
    """-> [(clip name, the motion it plays, the donor it was loaded from, the donor clip's frames)] written to `out`;
    [] (and no file) when `baked` holds no clip."""
    data = json.load(open(baked, encoding="utf-8"))
    clips = data.get("clips") or []
    if not clips:
        return []
    cg, _ = glb.read(costume)
    W0, parent = worlds(cg)
    joints = cg["skins"][0]["joints"]
    jset = set(joints)
    cname = {j: norm(cg["nodes"][j].get("name", "")) for j in joints}
    rest = {norm(k): np.array(v, np.float64).reshape(4, 4) for k, v in data["rest"].items()}
    root = next(j for j in joints if cname[j] == "Bip01")
    scale = W0[root][1, 3] / rest["Bip01"][1, 3] if abs(rest.get("Bip01", np.eye(4))[1, 3]) > 1e-6 else 1.0

    o = glb.Builder()
    o.g["asset"]["generator"] = "opentennis-mods mod_motions.py"
    for n in cg["nodes"]:  # the costume's node tree, no meshes or skins (channels bind by joint name)
        o.node(**{k: n[k] for k in ("name", "children", "translation", "rotation", "scale", "matrix") if k in n})
    o.g["scenes"] = [dict(cg["scenes"][cg.get("scene", 0)])]
    face_node, face_names = None, []
    done = []
    for clip in clips:
        world = {norm(k): np.array(v, np.float64).reshape(-1, 4, 4) for k, v in clip["world"].items()}
        n = max(len(v) for v in world.values())
        rot = {j: [] for j in joints}
        pos = []
        keyed = {j for j in joints if cname[j] in world and cname[j] in rest}
        for f in range(n):
            Wf = {}

            def w(j):
                if j in Wf:
                    return Wf[j]
                p = parent.get(j)
                pw = w(p) if p in jset else (W0[p] if p is not None else np.eye(4))
                if j in keyed:
                    P = world[cname[j]][min(f, len(world[cname[j]]) - 1)]
                    d = _unit(P[:3, :3] @ rest[cname[j]][:3, :3].T)
                    m = np.eye(4)
                    m[:3, :3] = d @ _unit(W0[j][:3, :3])
                    m[:3, 3] = (pw @ node_mat(cg["nodes"][j]))[:3, 3]
                    if j == root:
                        m[:3, 3] = W0[j][:3, 3] + scale * (P[:3, 3] - rest["Bip01"][:3, 3])
                else:
                    m = pw @ node_mat(cg["nodes"][j])
                Wf[j] = m
                return m

            for j in joints:
                p = parent.get(j)
                pw = w(p) if p in jset else (W0[p] if p is not None else np.eye(4))
                L = np.linalg.inv(pw) @ w(j)
                rot[j].append(mat_quat(_unit(L[:3, :3])))
                if j == root:
                    pos.append(L[:3, 3].copy())
        times = np.arange(n, dtype=np.float32) / FPS
        ti = o.accessor(times, glb.FLOAT, "SCALAR", minmax=True)
        ch, sm = [], []
        for j in joints:
            if j not in keyed:
                continue
            q = np.array(rot[j], np.float32)
            for k in range(1, len(q)):  # one hemisphere, so linear keys take the short way
                if np.dot(q[k], q[k - 1]) < 0:
                    q[k] = -q[k]
            sm.append({"input": ti, "output": o.accessor(q, glb.FLOAT, "VEC4"), "interpolation": "LINEAR"})
            ch.append({"sampler": len(sm) - 1, "target": {"node": j, "path": "rotation"}})
        sm.append({"input": ti, "output": o.accessor(np.array(pos, np.float32), glb.FLOAT, "VEC3"),
                   "interpolation": "LINEAR"})
        ch.append({"sampler": len(sm) - 1, "target": {"node": root, "path": "translation"}})
        face = clip.get("face")
        if face and face.get("names"):
            if face_node is None:
                face_names = list(face["names"])
                face_node = o.node(name="face", extras={"targetNames": face_names})
            idx = {k: i for i, k in enumerate(face["names"])}
            wts = np.zeros((n, len(face_names)), np.float32)
            src = np.array(face["weights"], np.float32).reshape(-1, len(face["names"]))
            for c, k in enumerate(face_names):
                if k in idx:
                    col = src[:, idx[k]]
                    wts[:, c] = np.concatenate([col, np.repeat(col[-1:], max(0, n - len(col)))])[:n]
            sm.append({"input": ti, "output": o.accessor(np.clip(wts, -2, 2).ravel(), glb.FLOAT, "SCALAR"),
                       "interpolation": "LINEAR"})
            ch.append({"sampler": len(sm) - 1, "target": {"node": face_node, "path": "weights"}})
        anim = {"name": clip["name"], "channels": ch, "samplers": sm}
        if clip.get("extras"):
            anim["extras"] = dict(clip["extras"])
        o.add("animations", anim)
        done.append((clip["name"], clip.get("motion"), clip.get("donor"), clip.get("donor_frames")))
    o.write(out)
    return done


def check(path, frames=None):
    """What in motions.glb the game would refuse (standard §6 `motions`): [(OK|FAIL, text)]."""
    frames = frames or {}
    out = []
    try:
        g, b = glb.read(path)
    except Exception as e:  # noqa: BLE001
        return [("FAIL", f"motions.glb isn't a readable .glb ({e})")]
    anims = g.get("animations", [])
    names = [a.get("name", "") for a in anims]
    if not anims:
        out.append(("FAIL", "motions.glb holds no clip"))
    twice = sorted({n for n in names if names.count(n) > 1})
    if twice:
        out.append(("FAIL", f"two clips are named {', '.join(twice)}: each motion and take needs a name of its own"))
    for a in anims:
        name = a.get("name", "")
        m = TAKE.match(name)
        base, take = m.group("base"), m.group("take")
        if base not in hst_disc.NAMES:
            out.append(("FAIL", f"{name}: no HST motion is named {base} (standard §6 motions)"))
            continue
        if take is not None and (not take.isdigit() or int(take) < 1):
            out.append(("FAIL", f"{name}: a take's number must be a whole number from 1"))
            continue
        if take is not None and base not in names:
            out.append(("FAIL", f"{name}: a take of {base}, which motions.glb lacks"))
        end = 0.0
        for c in a.get("channels", []):
            s = a["samplers"][c["sampler"]]
            t = glb.get_accessor(g, b, s["input"])
            end = max(end, float(t[-1]) if len(t) else 0.0)
            if c["target"].get("path") == "weights":
                node = g["nodes"][c["target"]["node"]]
                tn = node.get("extras", {}).get("targetNames")
                w = glb.get_accessor(g, b, s["output"])
                if not tn:
                    out.append(("FAIL", f"{name}: a face (weights) on a node with no extras.targetNames"))
                elif w.size != len(t) * len(tn):
                    out.append(("FAIL", f"{name}: the face has {w.size} weights for {len(t)} keys x {len(tn)} names"))
                elif np.abs(w).max(initial=0) > 2:
                    out.append(("FAIL", f"{name}: a face weight outside -2..2"))
        want = frames.get(base)
        if want and base not in hst_disc.REACTIONS and end * FPS < want - 0.5:
            out.append(("FAIL", f"{name}: {end * FPS:.0f} frames, shorter than the donor's {base} ({want})"))
        else:
            out.append(("OK", f"{name}: {round(end * FPS)} frames at 60 Hz"))
    return out
