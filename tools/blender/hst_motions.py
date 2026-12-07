"""The Donor's own motions in Blender: loaded from the person's disc onto Starter_Rig as actions, one per motion, named
as standard §6 `motions` names them (`re_gu`, `sh_f_t`, …), so a modder can play, change and keep any of them; on
export the ones that differ from the disc's go into the mod's motions.glb (tools/mod_motions.py writes it), the rest
are left out and play as the donor's.

load(rig, iso, n)       character n's motions from the disc image (tools/hst_disc.py) as actions on `rig`: the body's
                        keys on the rig's pose bones, the .MOR face on its meshes' shape keys (one action, two slots),
                        at 60 frames a second, frame f = game frame f (from 0)
changed(rig)            the motion actions that differ from what load() put there (or that it never made: takes)
bake(rig, path)         those, sampled at every frame as the game will play them, to a JSON file makemod turns into
                        motions.glb (world matrices in glTF space, so it needs no Blender)
play(rig, action)       shows one: the action on the rig and on its face

Each action keeps where it came from in custom properties: hst_motion (its name), hst_donor (the character),
hst_frames (the donor clip's length in game frames: the export is never shorter) and hst_original (a fingerprint of
its keys as loaded, so an edit is seen). `racket` (False hides the racket) and `voice` (a voice key) on an action go
into the clip's extras as standard §6 says.

Needs Blender 4.4 or newer (actions with slots).
"""
import hashlib
import json
import os
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
for _d in (os.path.dirname(HERE), HERE):  # tools/ (hst_disc.py) and tools/blender/ (hst_bodies.py)
    if _d not in sys.path:
        sys.path.insert(0, _d)
import hst_disc  # noqa: E402

FPS = 60
TAKE = re.compile(r"^(?P<base>[a-z0-9_]+?)(?:\.(?P<take>\d+))?$")
# game space (metres, Y down, facing +Z) -> the Starter's Blender space (Z up, facing -Y): hst_bodies.blender_positions
GAME_TO_BLENDER = np.array([[-1, 0, 0, 0], [0, 0, -1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], np.float64)
# Blender space -> glTF's (Y up), as Blender's glTF export turns it
BLENDER_TO_GLTF = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], np.float64)
EXTRAS = ("racket", "voice")


class MotionsError(Exception):
    """Something the modder fixes: the message says what and what to do."""


def needs_slots():
    import bpy
    if bpy.app.version < (4, 4, 0):
        raise MotionsError(f"Loading the donor's moves needs Blender 4.4 or newer (this is "
                           f"{bpy.app.version_string}): install a newer Blender.")


def export_name(name):
    """An action's name -> (its motions.glb name, the motion it is a take of), or None for another action.
    `sh_f_t` -> ("sh_f_t", "sh_f_t"); Blender's copy `sh_f_t.001` and `sh_f_t.2` are takes ("sh_f_t.1", "sh_f_t")."""
    m = TAKE.match(name.strip())
    if not m or m.group("base") not in hst_disc.NAMES:
        return None
    base, take = m.group("base"), m.group("take")
    if take is None:
        return base, base
    if int(take) < 1:
        return None
    return f"{base}.{int(take)}", base


# --- keys in an action --------------------------------------------------------------------------------------------

def _bag(action, slot):
    """The action's channel bag for `slot` (its first layer's keyframe strip), made when missing."""
    layer = action.layers[0] if action.layers else action.layers.new("Layer")
    strip = layer.strips[0] if layer.strips else layer.strips.new(type="KEYFRAME")
    return strip.channelbag(slot, ensure=True) if hasattr(strip, "channelbag") else strip.channelbags.new(slot)


def _bags(action):
    out = []
    for layer in action.layers:
        for strip in layer.strips:
            out += list(strip.channelbags)
    return out


def _keys(bag, path, values, frames, group=None):
    """values [frames, k] -> k F-curves on `path`, a LINEAR key per frame."""
    grp = None
    if group:
        grp = bag.groups.get(group) if hasattr(bag.groups, "get") else None
        grp = grp or bag.groups.new(group)
    for i in range(values.shape[1]):
        fc = bag.fcurves.new(path, index=i)
        if grp is not None:
            fc.group = grp
        fc.keyframe_points.add(len(frames))
        co = np.empty(2 * len(frames), np.float32)
        co[0::2], co[1::2] = frames, values[:, i]
        fc.keyframe_points.foreach_set("co", co)
        fc.keyframe_points.foreach_set("interpolation", [1] * len(frames))  # LINEAR
        fc.update()


def fingerprint(action):
    """A hash of the action's keys (every slot's F-curves: values, handles, interpolation) and its extras."""
    h = hashlib.sha1()
    for bag in _bags(action):
        for fc in sorted(bag.fcurves, key=lambda f: (f.data_path, f.array_index)):
            n = len(fc.keyframe_points)
            h.update(f"{bag.slot.identifier if bag.slot else ''}|{fc.data_path}|{fc.array_index}|{n}|".encode())
            for attr in ("co", "handle_left", "handle_right"):
                a = np.empty(2 * n, np.float32)
                fc.keyframe_points.foreach_get(attr, a)
                h.update(np.round(a, 5).tobytes())
            ip = np.empty(n, np.int32)
            fc.keyframe_points.foreach_get("interpolation", ip)
            h.update(ip.tobytes())
            h.update(str([(m.type, m.mute) for m in fc.modifiers]).encode())
            h.update(b"m" if fc.mute else b"")
    h.update(json.dumps({k: _plain(action.get(k)) for k in EXTRAS if k in action}, sort_keys=True).encode())
    return h.hexdigest()


def _plain(v):
    return v if isinstance(v, (bool, int, float, str)) or v is None else str(v)


# --- the rig ------------------------------------------------------------------------------------------------------

def face_keys(rig):
    """The shape key blocks of every mesh `rig` skins: [(Key datablock, names)]."""
    import bpy
    out = []
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not ob.data.shape_keys:
            continue
        if any(m.type == "ARMATURE" and m.object == rig for m in ob.modifiers) or ob.parent == rig:
            key = ob.data.shape_keys
            if all(k is not key for k, _ in out):
                out.append((key, [kb.name for kb in key.key_blocks[1:]]))
    return out


def _m(mat):
    return np.array([list(r) for r in mat], np.float64)


def rest_matrices(rig):
    """{bone: its rest matrix in the armature's space (4x4)}."""
    return {b.name: _m(b.matrix_local) for b in rig.data.bones}


def check_body(rig, n):
    """MotionsError unless the rig's joints are character n's (the Donor menu reshapes Starter_Rig to them)."""
    import hst_bodies
    want = hst_bodies.blender_positions(n)
    rest = rest_matrices(rig)
    far = max((float(np.linalg.norm(rest[k][:3, 3] - np.array(v))) for k, v in want.items() if k in rest),
              default=1.0)
    if far > 0.01:
        raise MotionsError(f"{rig.name} isn't at {hst_bodies.NAMES[n]}'s proportions (a joint is {far * 100:.0f} cm "
                           f"off): pick {hst_bodies.NAMES[n]} in the Donor menu (HST mod tab), then load the moves.")


# --- load ---------------------------------------------------------------------------------------------------------

def _quats(R):
    """Rotation matrices [frames, 3, 3] -> unit quaternions (w, x, y, z), Blender's order."""
    from mathutils import Matrix
    q = np.array([list(Matrix(r.tolist()).to_quaternion()) for r in R], np.float64)
    q /= np.linalg.norm(q, axis=-1, keepdims=True)
    for f in range(1, q.shape[0]):  # one hemisphere from key to key, so the curves don't flip
        if np.dot(q[f], q[f - 1]) < 0:
            q[f] = -q[f]
    return q


def bases(rig, sk, mo):
    """A motion's pose for each of the rig's bones its body has: {bone: [frames, 4, 4] matrix_basis}. Per joint the
    motion's world change from the body's rest (game space) is carried onto the bone's own rest in the rig."""
    G0 = sk.rest_worlds()
    G = sk.worlds(mo.locals)
    A0 = rest_matrices(rig)
    C, Ci = GAME_TO_BLENDER, GAME_TO_BLENDER.T
    posed = {}
    for b in rig.data.bones:
        i = sk.index.get(b.name)
        if i is None:
            continue
        D = np.linalg.inv(G0[i][0]) @ G[i]  # row-vector: rest world point . D = posed world point
        Dc = np.transpose(D, (0, 2, 1))  # column-vector
        posed[b.name] = C @ Dc @ Ci @ A0[b.name]
    out = {}
    for b in rig.data.bones:
        if b.name not in posed:
            continue
        if b.parent is None:
            out[b.name] = np.linalg.inv(A0[b.name]) @ posed[b.name]
            continue
        p = b.parent.name
        P = posed[p] if p in posed else None
        rel = np.linalg.inv(A0[p]) @ A0[b.name]
        if P is None:  # a parent the body lacks stays at rest
            P = A0[p][None]
        out[b.name] = np.linalg.inv(rel) @ np.linalg.inv(P) @ posed[b.name]
    return out


def load(rig, iso, n, scene=None, report=print):
    """Character n's motions from the disc image `iso` as actions on `rig` -> (loaded names, kept names).
    An action already in the file under a motion's name is replaced when it is still the disc's, and kept (and
    named in `kept`) when the modder changed it."""
    import bpy
    needs_slots()
    check_body(rig, n)
    try:
        sk, mos = hst_disc.motions(iso, n)
    except hst_disc.DiscError as e:
        raise MotionsError(f"The moves couldn't be read from the disc: {e}") from e
    except OSError as e:
        raise MotionsError(f"The disc image couldn't be read ({e}): pick the Hot Shots Tennis .iso again.") from e
    faces = face_keys(rig)
    loaded, kept = [], []
    for name, mo in mos.items():
        old = bpy.data.actions.get(name)
        if old is not None:
            if old.get("hst_original") and fingerprint(old) == old["hst_original"]:
                bpy.data.actions.remove(old)
            else:
                kept.append(name)
                continue
        act = bpy.data.actions.new(name)
        act.use_fake_user = True  # kept in the .blend while no rig plays it
        slot = act.slots.new(id_type="OBJECT", name=rig.name)
        bag = _bag(act, slot)
        frames = np.arange(mo.frames + 1, dtype=np.float32)
        for bone, M in bases(rig, sk, mo).items():
            M = M[: len(frames)]
            if len(M) < len(frames):
                M = np.concatenate([M, np.repeat(M[-1:], len(frames) - len(M), 0)])
            path = f'pose.bones["{bone}"]'
            _keys(bag, path + ".rotation_quaternion", _quats(M[:, :3, :3]), frames, bone)
            t = M[:, :3, 3]
            if np.abs(t).max() > 1e-4:
                _keys(bag, path + ".location", t, frames, bone)
        for key, names in faces:
            have = [k for k in names if k in mo.face]
            if not have:
                continue
            kslot = act.slots.new(id_type="KEY", name=key.name)
            kbag = _bag(act, kslot)
            w = {k: mo.face[k] for k in have}
            fl = max(len(v) for v in w.values())
            ff = np.arange(fl, dtype=np.float32)
            for k in have:
                v = np.concatenate([w[k], np.repeat(w[k][-1:], fl - len(w[k]))])
                _keys(kbag, f'key_blocks["{k}"].value', v[:, None], ff, "Face")
        act.use_frame_range = True
        act.frame_range = (0, max(mo.frames, 1))
        act["hst_motion"] = name
        act["hst_donor"] = n
        act["hst_frames"] = mo.frames
        act["hst_original"] = fingerprint(act)
        loaded.append(name)
    scene = scene or bpy.context.scene
    scene.render.fps, scene.render.fps_base = FPS, 1.0
    first = bpy.data.actions.get(loaded[0] if loaded else (kept[0] if kept else ""))
    if first is not None:
        play(rig, first, scene)
    return loaded, kept


def play(rig, action, scene=None):
    """Show `action` on the rig and on its face, the scene's frames set to its range."""
    import bpy
    scene = scene or bpy.context.scene
    rig.animation_data_create()
    rig.animation_data.action = action
    slots = list(action.slots)
    obj = next((s for s in slots if s.target_id_type == "OBJECT"), None)
    if obj is not None:
        rig.animation_data.action_slot = obj
    for key, _ in face_keys(rig):
        ks = next((s for s in slots if s.target_id_type == "KEY"), None)
        key.animation_data_create()
        key.animation_data.action = action if ks is not None else None
        if ks is not None:
            key.animation_data.action_slot = ks
    lo, hi = action.frame_range
    scene.frame_start, scene.frame_end = int(lo), int(hi)
    scene.frame_set(int(lo))


def motion_actions():
    """[(action, motions.glb name, the motion it is a take of)] of every action named as a motion."""
    import bpy
    out = []
    for a in bpy.data.actions:
        e = export_name(a.name)
        if e:
            out.append((a, *e))
    return out


def changed(rig=None):
    """The motion actions that differ from the disc's: [(action, glb name, motion)]; a take whose motion itself is
    unchanged brings that motion along (the game refuses a take without its motion)."""
    # `sh_f_t.001` and `sh_f_t.1` are both take 1: the later one (by name) takes the next free number
    taken, acts = set(), []
    for a, e, m in sorted(motion_actions(), key=lambda x: x[0].name):
        k = 1
        while e in taken:
            e, k = f"{m}.{k}", k + 1
        taken.add(e)
        acts.append((a, e, m))
    out =[(a, e, m) for a, e, m in acts if not a.get("hst_original") or fingerprint(a) != a["hst_original"]]
    names = {e for _, e, _ in out}
    for _, e, m in list(out):
        if e != m and m not in names:
            base = next((x for x in acts if x[1] == m), None)
            if base is not None:
                out.append(base)
                names.add(m)
    return out


# --- bake for export ----------------------------------------------------------------------------------------------

def _gltf(rig, M):
    """Armature-space matrices -> glTF world (the rig's object transform, then Blender's axes to glTF's)."""
    W = _m(rig.matrix_world)
    return BLENDER_TO_GLTF @ W @ M


def bake(rig, path, scene=None):
    """The changed motion actions, sampled at every frame through the rig (constraints and all), to `path` (JSON):
    {"rest": {bone: 4x4}, "clips": [{name, motion, donor, donor_frames, extras, world: {bone: [frames x 16]},
    face: {names, weights}}]}, glTF world space. -> the clip names, [] (and no file) when none changed."""
    import bpy
    todo = changed(rig)
    if not todo:
        return []
    scene = scene or bpy.context.scene
    ad = rig.animation_data
    was = (ad.action, ad.action_slot) if ad else (None, None)
    frame = scene.frame_current
    faces = face_keys(rig)
    was_faces = [(k, (k.animation_data.action, k.animation_data.action_slot) if k.animation_data else None)
                 for k, _ in faces]
    rest = {b.name: _gltf(rig, _m(b.matrix_local)) for b in rig.data.bones}
    clips = []
    try:
        for act, name, base in sorted(todo, key=lambda x: x[1]):
            play(rig, act, scene)
            lo, hi = (int(round(x)) for x in act.frame_range)
            want = int(act.get("hst_frames", 0))
            world = {b.name: [] for b in rig.data.bones}
            for f in range(lo, hi + 1):
                scene.frame_set(f)
                for pb in rig.pose.bones:
                    world[pb.name].append(_gltf(rig, _m(pb.matrix)).ravel().tolist())
            n = len(next(iter(world.values())))
            for v in world.values():  # never shorter than the donor's clip: the last pose held
                v += [v[-1]] * max(0, want + 1 - n)
            clip = {"name": name, "motion": base, "donor": act.get("hst_donor"), "donor_frames": want,
                    "extras": {}, "world": world}
            if "racket" in act:
                clip["extras"]["racket"] = bool(act["racket"])
            if "voice" in act:
                clip["extras"]["voice"] = int(act["voice"])
            fnames, fw = [], []
            for key, names in faces:
                ks = next((s for s in act.slots if s.target_id_type == "KEY"), None)
                bag = next((b for b in _bags(act) if b.slot == ks), None) if ks is not None else None
                if bag is None:
                    continue
                curves = {}
                for fc in bag.fcurves:
                    m = re.fullmatch(r'key_blocks\["(.+)"\]\.value', fc.data_path)
                    if m and m.group(1) in names:
                        curves[m.group(1)] = fc
                for k, fc in curves.items():
                    if k not in fnames:
                        fnames.append(k)
                        fw.append([fc.evaluate(f) for f in range(lo, lo + max(n, want + 1))])
            if fnames:
                clip["face"] = {"names": fnames, "weights": [list(r) for r in zip(*fw)]}
            clips.append(clip)
    finally:
        if ad is not None:
            ad.action = was[0]
            if was[0] is not None and was[1] is not None:
                ad.action_slot = was[1]
        for key, w in was_faces:
            if key.animation_data is not None:
                key.animation_data.action = w[0] if w else None
                if w and w[0] is not None and w[1] is not None:
                    key.animation_data.action_slot = w[1]
        scene.frame_set(frame)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"about": "changed motions from Blender (tools/blender/hst_motions.py bake), glTF world space",
                   "fps": FPS, "rest": {k: v.ravel().tolist() for k, v in rest.items()}, "clips": clips}, f)
    return [c["name"] for c in clips]
