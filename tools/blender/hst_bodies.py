"""HST's 14 bodies: each character's skeleton at its own proportions, and the reshape that puts a Blender rig (and its
skinned meshes, shape keys too) on one of them. The Starter example's variants (examples/starter/make_blend.py
--character N) and the add-on's Base character menu both use it.

python3 tools/blender/hst_bodies.py [DIR]   rewrites tools/blender/hst_bodies.json from the disc's models
                                            (DIR/pcNN_c00.glb, default out/models/hst from `fore2gltf hst`)

hst_bodies.json holds, per HST character (0-13, TParam's order), its 54 core joints' bind positions in game space
(metres, Y down, feet at y = 0, facing +Z), read from its pcNN_c00.glb the same way tools/rerig/make_skeleton.py reads
pc00's into standard/hst_skeleton.json; `body` names the first character with the same skeleton (Jun and Momoko have
Ashley's, Kent has Cody's), so one Starter per body fits all who share it.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "hst_bodies.json")
# HST's own names, TParam's order (tools/rerig/make_skeleton.py NAMES)
NAMES = ["Ashley", "Cody", "Jun", "Kaito", "Momoko", "JJ", "Carol", "Big Chief", "Miranda", "Kent", "Lola", "Will",
         "Gloria", "Suzuki"]
# left-handers, whom the game mirrors (standard §6 `hand`): a mod on their body plays with "hand": "left"
LEFT_HANDED = (6, 11)  # Carol, Will
SAME = 0.001  # skeletons this close (metres, every joint but the racket) are one body

# the child each bone points at (tools/rerig/rerig.py CHILD: its direction is what the rerig reads)
CHILD = {"Bip01Spine": "Bip01Spine1", "Bip01Spine1": "Bip01Spine2", "Bip01Spine2": "Bip01Neck", "Bip01Neck": "Bip01Head"}
for _s in "LR":
    CHILD.update({f"Bip01{_s}Clavicle": f"Bip01{_s}UpperArm", f"Bip01{_s}UpperArm": f"Bip01{_s}Forearm",
                  f"Bip01{_s}Forearm": f"Bip01{_s}Hand", f"Bip01{_s}Hand": f"Bip01{_s}Finger2",
                  f"Bip01{_s}Thigh": f"Bip01{_s}Calf", f"Bip01{_s}Calf": f"Bip01{_s}Foot", f"Bip01{_s}Foot": f"Bip01{_s}Toe0"})
    for _f in range(5):
        CHILD.update({f"Bip01{_s}Finger{_f}": f"Bip01{_s}Finger{_f}1", f"Bip01{_s}Finger{_f}1": f"Bip01{_s}Finger{_f}2"})


def character(key):
    """0-13, or a name ("cody", "Big Chief", "big_chief") -> the character's index; ValueError otherwise."""
    s = str(key).strip()
    if s.isdigit() and 0 <= int(s) < len(NAMES):
        return int(s)
    flat = {n.lower().replace(" ", "_"): i for i, n in enumerate(NAMES)}
    k = s.lower().replace(" ", "_").replace("-", "_")
    if k in flat:
        return flat[k]
    raise ValueError(f"{key!r} isn't an HST character: give 0-13 or one of {', '.join(NAMES)}")


def slug(n):
    return NAMES[n].lower().replace(" ", "_")


def hand(n):
    return "left" if n in LEFT_HANDED else "right"


def load():
    return json.load(open(DATA, encoding="utf-8"))


def bodies():
    """[(the body's first character, [every character with that body])], in index order."""
    out = {}
    for c in load()["characters"]:
        out.setdefault(c["body"], []).append(c["index"])
    return sorted(out.items())


# --- Blender's side ---------------------------------------------------------------------------------------------

def blender_positions(n):
    """Character n's joints in Blender space (Z up, facing -Y, left at +X) -> {name: Vector}."""
    from mathutils import Vector
    c = load()["characters"][n]
    return {k: Vector((-p[0], -p[2], -p[1])) for k, p in c["bind_positions"].items()}


def tails(P, parent):
    """Each bone's tail from the joints P: towards its child, else a short stub (make_blend.py's rule)."""
    from mathutils import Vector
    out = {}
    for n, h in P.items():
        if n in CHILD:
            out[n] = P[CHILD[n]].copy()
        elif n in ("Bip01", "Bip01Pelvis"):
            out[n] = h + Vector((0, 0, 0.05 if n == "Bip01" else 0.04))
        elif n == "Bip01Head":
            out[n] = h + Vector((0, 0, 0.3))
        elif n == "Racket":
            out[n] = h + Vector((0, 0, 0.2))
        else:  # finger tips, toes: on along the parent's bone
            d = h - P[parent[n]]
            out[n] = h + d.normalized() * max(0.02, min(d.length, 0.08))
    return out


def _moves(old, new):
    """{bone: 4x4 Matrix} taking the old rest pose onto the new, in the rig's space. A bone with a child swings onto
    its new direction and stretches along it (limbs keep their thickness); feet keep their soles on the floor (moved
    across, scaled in height to the new ankle); the rest move with their joint."""
    from mathutils import Matrix
    M = {}
    for n, h0 in old.items():
        if n not in new:
            continue
        h1 = new[n]
        foot = n.replace("Toe0", "Foot") if "Toe0" in n or n.endswith("Foot") else None
        if foot and foot in old and foot in new and old[foot].z > 1e-4:
            f0, f1 = old[foot], new[foot]
            M[n] = Matrix.Translation((f1.x - f0.x, f1.y - f0.y, 0)) @ Matrix.Diagonal((1, 1, f1.z / f0.z, 1))
        elif n in CHILD and CHILD[n] in old and CHILD[n] in new:
            d0, d1 = old[CHILD[n]] - h0, new[CHILD[n]] - h1
            if d0.length < 1e-6 or d1.length < 1e-6:
                M[n] = Matrix.Translation(h1 - h0)
                continue
            u = d0.normalized()
            S = Matrix.Identity(3)
            k = d1.length / d0.length - 1
            for i in range(3):
                for j in range(3):
                    S[i][j] += k * u[i] * u[j]
            R = d0.rotation_difference(d1).to_matrix()
            M[n] = Matrix.Translation(h1) @ (R @ S).to_4x4() @ Matrix.Translation(-h0)
        else:
            M[n] = Matrix.Translation(h1 - h0)
    return M


def reshape(rig, n):
    """Put the armature object `rig` (HST's bone names) and every mesh it skins on character n's proportions: each
    vertex, and each shape key's, moves as its bones' weights say; then the bones move to n's joints."""
    import bpy
    P = blender_positions(n)
    parent = {b.name: b.parent.name if b.parent else None for b in rig.data.bones}
    P = {k: v for k, v in P.items() if k in parent}
    W = rig.matrix_world
    Wi = W.inverted()
    old = {b.name: b.head_local.copy() for b in rig.data.bones}
    M = _moves(old, P)
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not any(m.type == "ARMATURE" and m.object == rig for m in ob.modifiers):
            continue
        group = {g.index: g.name for g in ob.vertex_groups}
        # mesh space -> rig space -> moved -> back, per vertex: the blend of its bones' moves
        to_rig = Wi @ ob.matrix_world
        back = to_rig.inverted()
        per = []
        for v in ob.data.vertices:
            ws = [(M[group[g.group]], g.weight) for g in v.groups if g.group in group and group[g.group] in M and g.weight > 0]
            total = sum(w for _, w in ws)
            if not total:
                per.append(None)
                continue
            m = sum((mat * (w / total) for mat, w in ws[1:]), ws[0][0] * (ws[0][1] / total))
            per.append(back @ m @ to_rig)
        keys = ob.data.shape_keys.key_blocks if ob.data.shape_keys else []
        for kb in keys:
            for i, m in enumerate(per):
                if m is not None:
                    kb.data[i].co = m @ kb.data[i].co
        for i, m in enumerate(per):  # the mesh's own positions: its Basis key's, when it has keys
            if m is not None:
                v = ob.data.vertices[i]
                v.co = ob.data.shape_keys.reference_key.data[i].co if keys else m @ v.co
        ob.data.update()
    view = bpy.context.view_layer
    was = view.objects.active
    mode = rig.mode
    view.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    T = tails(P, parent)
    for eb in rig.data.edit_bones:
        if eb.name in P:
            eb.head, eb.tail = P[eb.name], T[eb.name]
    bpy.ops.object.mode_set(mode="OBJECT" if mode == "EDIT" else mode)
    view.objects.active = was


# --- writing hst_bodies.json from the disc's models ------------------------------------------------------------

def main(argv):
    root = os.path.dirname(os.path.dirname(HERE))
    src = argv[0] if argv else os.path.join(root, "out", "models", "hst")
    sys.path[:0] = [os.path.join(root, "tools", "rerig"), os.path.join(root, "tools", "psp2gltf")]
    import glb
    from rerig import binds
    std = json.load(open(os.path.join(root, "standard", "hst_skeleton.json"), encoding="utf-8"))
    names = [j["name"] for j in std["joints"]]
    chars = []
    for n in range(len(NAMES)):
        g, b = glb.read(os.path.join(src, f"pc{n:02d}_c00.glb"))
        B, _ = binds(g, b)
        pos = {k: [round(float(x), 5) for x in B[k][:3, 3]] for k in names}
        body = next((c["index"] for c in chars if all(
            max(abs(a - b) for a, b in zip(c["bind_positions"][k], pos[k])) < SAME for k in names if k != "Racket")), n)
        chars.append({"index": n, "name": NAMES[n], "body": body, "bip01_height": round(-pos["Bip01"][1], 4),
                      "bind_positions": pos})
    out = {"about": "HST's 14 characters' core joints at their own proportions (bind positions, game space: metres, "
                    "Y down, feet at y=0, facing +Z), from each pcNN_c00.glb; `body` is the first character with the "
                    "same skeleton. Written by tools/blender/hst_bodies.py.", "characters": chars}
    with open(DATA, "w", encoding="utf-8") as f:
        json.dump(out, f, separators=(",", ":"))
        f.write("\n")
    print(DATA, len(chars), "characters,", len({c["body"] for c in chars}), "bodies")


if __name__ == "__main__":
    main(sys.argv[1:])
