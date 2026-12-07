"""Build examples/starter/starter.blend: Starter, the example character mod to copy and change.

blender -b --factory-startup --python examples/starter/make_blend.py [-- OUT.blend]
python3 examples/starter/make_blend.py [OUT.blend]      (finds Blender and runs the line above)

Starter is an original, simple character on HST's skeleton (standard/hst_skeleton.json, its 54 joints at their bind
pose, upright in Blender: Z up, feet on the floor, facing the Front view). Each body part is its own named object
(Head, Hair, Torso, Shorts, UpperArm.L, …), skinned to the armature `Starter_Rig`, all sharing one material whose
one texture, `starter_texture.png`, is packed in the .blend (repaint it in Texture Paint, or replace it with
Image > Replace). The Head holds the eyes, brows and mouth, and a shape key for each face channel of standard §4a
(blink_eye, joy_eye, joy_mouth, anger_eye, anger_mouth, sorrow_eye, sorrow_mouth, doki_eye, doki_mouth).

Turn it into a mod: python3 tools/makemod.py examples/starter/starter.blend --out DIR (mod.json beside it is used).

Another HST character's body: --character N (0-13, or a name: cody, big_chief, …) builds Starter, then reshapes it
onto that character's proportions (tools/blender/hst_bodies.py, the same reshape as the add-on's Donor menu), and
writes it with a mod.json whose donor, params.base, ai_row and hand are that character's, so its moves fit; by default
into examples/starter_<name>/starter_<name>.blend (Ashley, 0: examples/starter/starter.blend). --all writes one per
HST body (Jun and Momoko share Ashley's, Kent shares Cody's): the folders committed under examples/.
"""
import json
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "starter.blend")
sys.path.insert(0, os.path.join(ROOT, "tools", "blender"))
import hst_bodies  # noqa: E402
from hst_bodies import CHILD  # noqa: E402  (the child each bone points at: its direction is what the rerig reads)


def parse(args):
    """[OUT.blend] [--character N | --all] -> ([(character, out .blend)], error or None)."""
    args, n, every = list(args), 0, False
    if "--all" in args:
        args.remove("--all")
        every = True
    if "--character" in args:
        i = args.index("--character")
        if i + 1 >= len(args):
            return [], "--character needs a number 0-13 or a name"
        try:
            n = hst_bodies.character(args[i + 1])
        except ValueError as e:
            return [], str(e)
        del args[i:i + 2]
    if every:
        return [(first, default_out(first)) for first, _ in hst_bodies.bodies()], None
    return [(n, os.path.abspath(args[0]) if args else default_out(n))], None


def default_out(n):
    if n == 0:
        return OUT
    s = "starter_" + hst_bodies.slug(n)
    return os.path.join(os.path.dirname(HERE), s, s + ".blend")


def mod_json(n):
    """The mod.json of Starter at character n's proportions."""
    if n == 0:
        return json.load(open(os.path.join(HERE, "mod.json"), encoding="utf-8"))
    name = hst_bodies.NAMES[n]
    same = [hst_bodies.NAMES[c] for first, cs in hst_bodies.bodies() for c in cs if n in cs and c != n]
    also = f" ({' and '.join(same)} {'has' if len(same) == 1 else 'have'} the same)" if same else ""
    return {"standard": 1, "id": "starter_" + hst_bodies.slug(n), "name": f"Starter ({name})",
            "source": f"Example mod (opentennis-mods examples/starter, at {name}'s proportions)",
            "costumes": ["model/c00.glb"], "donor": n,
            "donor_why": f"Starter is built on HST's skeleton at {name}'s proportions{also}, so {name}'s motions and "
                         "faces fit it as they are; change donor, params.base and ai_row to play as another HST "
                         "character",
            "hand": hst_bodies.hand(n), "params": {"base": n, "override": {}}, "ai_row": n, "face": "morph"}


def write_mod_json(n, out):
    """mod.json beside out, unless the one there already says the same."""
    path = os.path.join(os.path.dirname(os.path.abspath(out)), "mod.json")
    want = mod_json(n)
    try:
        if json.load(open(path, encoding="utf-8")) == want:
            return
    except (OSError, ValueError):
        pass
    with open(path, "w", encoding="utf-8") as f:
        json.dump(want, f, indent=2, ensure_ascii=False)
        f.write("\n")

# the texture: 256 px, a 4 x 4 grid of 64 px tiles, one colour (RGB 0-255) per material of the body
TEX = 256
TILE = 64
TILES = {"skin": (0, 0), "hair": (0, 1), "shirt": (0, 2), "shorts": (0, 3),
         "sock": (1, 0), "shoe": (1, 1), "eye": (1, 2), "mouth": (1, 3)}
COLOURS = {"skin": (241, 194, 160), "hair": (92, 58, 36), "shirt": (38, 140, 214), "shorts": (245, 245, 240),
           "sock": (250, 250, 250), "shoe": (230, 80, 60), "eye": (30, 34, 60), "mouth": (150, 50, 60)}
STRIPE = (255, 255, 255)  # the shirt's chest band and the shoes' soles
SPARE = (128, 128, 128)  # tiles nothing uses yet: room for more

FACE_CHANNELS = ["blink_eye", "joy_eye", "joy_mouth", "anger_eye", "anger_mouth",
                 "sorrow_eye", "sorrow_mouth", "doki_eye", "doki_mouth"]


def run_in_blender():
    """Started by plain Python: run this script again inside Blender, headless."""
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import makemod  # noqa: E402  (its find_blender only; makemod imports numpy)
    exe = makemod.find_blender()
    if not exe:
        sys.exit("Blender isn't found: install it, or set BLENDER to its program's path.")
    jobs, bad = parse(sys.argv[1:])
    if bad:
        sys.exit(bad)
    args = [a if a.startswith("--") or not os.path.splitext(a)[1] else os.path.abspath(a) for a in sys.argv[1:]]
    sys.exit(subprocess.run([exe, "-b", "--factory-startup", "--python", os.path.abspath(__file__), "--"] + args).returncode)


def texture_pixels():
    """RGBA floats, bottom row first (Blender's order)."""
    px = [0.0] * (TEX * TEX * 4)
    where = {v: k for k, v in TILES.items()}
    for y in range(TEX):
        for x in range(TEX):
            row, col = (TEX - 1 - y) // TILE, x // TILE  # row 0 is the top of the picture
            name = where.get((row, col))
            c = COLOURS[name] if name else SPARE
            ty = (TEX - 1 - y) % TILE  # 0 at the tile's top
            if name == "shirt" and 20 <= ty < 30:
                c = STRIPE
            if name == "shoe" and ty >= 48:
                c = STRIPE
            if name is None and ((x // 8) + (y // 8)) % 2:
                c = (112, 112, 112)
            i = (y * TEX + x) * 4
            px[i:i + 4] = [c[0] / 255, c[1] / 255, c[2] / 255, 1.0]
    return px


def tile_uv(name, u, v):
    """(u, v) in 0-1 over a tile -> the texture's UV (Blender: v up), kept 2 px inside the tile."""
    row, col = TILES[name]
    m = 2 / TEX
    s = TILE / TEX - 2 * m
    return (col * TILE / TEX + m + u * s, 1 - (row * TILE / TEX + m + (1 - v) * s))


def main():
    jobs, bad = parse(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    if bad:
        print(bad)
        sys.exit(1)
    for n, out in jobs:
        build(n, out)
        write_mod_json(n, out)


def build(who, out):
    """Starter at character `who`'s proportions, saved as out."""
    import bpy
    from mathutils import Matrix, Vector

    std = json.load(open(os.path.join(ROOT, "standard", "hst_skeleton.json"), encoding="utf-8"))
    joints = std["joints"]

    def B(p):
        """HST game space (Y down, facing +Z, left at -X) -> Blender (Z up, facing -Y, left at +X)."""
        return Vector((-p[0], -p[2], -p[1]))

    P = {j["name"]: B(j["bind_position"]) for j in joints}
    parent = {j["name"]: j["parent"] for j in joints}
    kids = {}
    for n, p in parent.items():
        kids.setdefault(p, []).append(n)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"

    # --- the armature: each bone from its joint towards its child; ends point on along their parent's bone
    arm = bpy.data.armatures.new("Starter_Rig")
    rig = bpy.data.objects.new("Starter_Rig", arm)
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.show_in_front = True
    bpy.ops.object.mode_set(mode="EDIT")
    eb = {}
    for j in joints:  # parents come first in the file
        n = j["name"]
        b = arm.edit_bones.new(n)
        b.head = P[n]
        if n in CHILD:
            tail = P[CHILD[n]]
        elif n in ("Bip01", "Bip01Pelvis"):
            tail = P[n] + Vector((0, 0, 0.05 if n == "Bip01" else 0.04))
        elif n == "Bip01Head":
            tail = P[n] + Vector((0, 0, 0.3))
        elif n == "Racket":
            tail = P[n] + Vector((0, 0, 0.2))
        else:  # finger tips, toes: on along the parent's bone
            d = P[n] - P[parent[n]]
            tail = P[n] + d.normalized() * max(0.02, min(d.length, 0.08))
        b.tail = tail
        b.use_deform = True
        if j["parent"]:
            b.parent = eb[j["parent"]]
        eb[n] = b
    bpy.ops.object.mode_set(mode="OBJECT")

    # --- the one material and its texture, packed
    img = bpy.data.images.new("starter_texture.png", TEX, TEX, alpha=False)
    img.pixels = texture_pixels()
    img.file_format = "PNG"
    img.pack()
    mat = bpy.data.materials.new("Starter")
    if mat.node_tree is None:  # Blender before 5 makes a material without nodes
        mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 1.0
    bsdf.inputs["Metallic"].default_value = 0.0
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.location = (-400, 300)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])

    # --- geometry helpers: each returns (verts, faces, uvs per face corner) in Blender space
    def ellipsoid(c, r, tile, seg=16, rings=10, frame=None, theta_max=None):
        """An ellipsoid at c with radii r along frame's columns (default the world axes); theta_max(phi) cuts it to a
        cap (the hair)."""
        fr = frame or Matrix.Identity(3)
        vs, fs, uv = [], [], []
        for i in range(rings + 1):
            for k in range(seg + 1):
                phi = 2 * math.pi * k / seg
                tm = theta_max(phi) if theta_max else math.pi
                th = tm * i / rings
                loc = Vector((r[0] * math.sin(th) * math.cos(phi), r[1] * math.sin(th) * math.sin(phi), r[2] * math.cos(th)))
                vs.append(c + fr @ loc)
        for i in range(rings):
            for k in range(seg):
                a, b = i * (seg + 1) + k, i * (seg + 1) + k + 1
                fs.append([a, a + seg + 1, b + seg + 1, b])
                uv.append([tile_uv(tile, k / seg, 1 - i / rings), tile_uv(tile, k / seg, 1 - (i + 1) / rings),
                           tile_uv(tile, (k + 1) / seg, 1 - (i + 1) / rings), tile_uv(tile, (k + 1) / seg, 1 - i / rings)])
        return vs, fs, uv

    def loft(rings, tile, seg=16, v_of=None):
        """A closed tube through rings of (centre, x radius, y radius) stacked upward; v_of(i) the texture height."""
        vs, fs, uv = [], [], []
        n = len(rings)
        for c, rx, ry in rings:
            for k in range(seg + 1):
                a = 2 * math.pi * k / seg
                vs.append(c + Vector((rx * math.sin(a), -ry * math.cos(a), 0)))
        vfun = v_of or (lambda i: i / (n - 1))
        for i in range(n - 1):
            for k in range(seg):
                a, b = i * (seg + 1) + k, i * (seg + 1) + k + 1
                fs.append([a, b, b + seg + 1, a + seg + 1])
                uv.append([tile_uv(tile, k / seg, vfun(i)), tile_uv(tile, (k + 1) / seg, vfun(i)),
                           tile_uv(tile, (k + 1) / seg, vfun(i + 1)), tile_uv(tile, k / seg, vfun(i + 1))])
        for end, top in ((0, False), (n - 1, True)):  # caps
            c = len(vs)
            vs.append(rings[end][0])
            base = end * (seg + 1)
            for k in range(seg):
                f = [base + k, base + k + 1, c] if top else [base + k + 1, base + k, c]
                fs.append(f)
                uv.append([tile_uv(tile, 0.5, vfun(end))] * 3)
        return vs, fs, uv

    def tube(p0, p1, r0, r1, tile, seg=12, steps=4, cap=0.6):
        """A rounded limb from p0 to p1, radius r0 to r1, its ends rounded past the joints by cap x radius."""
        d = (p1 - p0)
        z = d.normalized()
        x = z.cross(Vector((0, 0, 1)))
        if x.length < 1e-3:
            x = z.cross(Vector((0, 1, 0)))
        x.normalize()
        y = z.cross(x)
        fr = Matrix((x, y, z)).transposed()
        rings = []
        ends = [(-cap * r0, r0 * 0.5), (0.0, r0)]
        ends += [(d.length * t / steps, r0 + (r1 - r0) * t / steps) for t in range(1, steps)]
        ends += [(d.length, r1), (d.length + cap * r1, r1 * 0.5)]
        vs, fs, uv = [], [], []
        for h, r in ends:
            rings.append((h, r))
        n = len(rings)
        for h, r in rings:
            for k in range(seg + 1):
                a = 2 * math.pi * k / seg
                vs.append(p0 + fr @ Vector((r * math.cos(a), r * math.sin(a), h)))
        for i in range(n - 1):
            for k in range(seg):
                a, b = i * (seg + 1) + k, i * (seg + 1) + k + 1
                fs.append([a, b, b + seg + 1, a + seg + 1])
                uv.append([tile_uv(tile, k / seg, i / (n - 1)), tile_uv(tile, (k + 1) / seg, i / (n - 1)),
                           tile_uv(tile, (k + 1) / seg, (i + 1) / (n - 1)), tile_uv(tile, k / seg, (i + 1) / (n - 1))])
        for end, top in ((0, False), (n - 1, True)):
            c = len(vs)
            vs.append(p0 + fr @ Vector((0, 0, rings[end][0] + (0.3 * rings[end][1] if top else -0.3 * rings[end][1]))))
            base = end * (seg + 1)
            for k in range(seg):
                fs.append([base + k, base + k + 1, c] if top else [base + k + 1, base + k, c])
                uv.append([tile_uv(tile, 0.5, 1.0 if top else 0.0)] * 3)
        return vs, fs, uv

    def join(*parts):
        vs, fs, uv = [], [], []
        for pv, pf, pu in parts:
            o = len(vs)
            vs += pv
            fs += [[i + o for i in f] for f in pf]
            uv += pu
        return vs, fs, uv

    def seg_dist(p, a, b):
        ab = b - a
        t = 0.0 if ab.length_squared < 1e-12 else max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
        return (p - (a + ab * t)).length

    def bone_seg(n):
        return P[n], P[CHILD[n]] if n in CHILD else arm.bones[n].tail_local.copy()

    def part(name, geo, bones, fixed=None):
        """One body part: a mesh object skinned to the rig. Each vertex weighs the nearest of `bones` (their
        segments), the closest two blended; fixed=[(bone, weight)…] weights every vertex the same."""
        vs, fs, uv = geo
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in vs], [], fs)
        layer = me.uv_layers.new(name="UVMap")
        for poly, corners in zip(me.polygons, uv):
            for li, c in zip(poly.loop_indices, corners):
                layer.data[li].uv = c
        me.materials.append(mat)
        for poly in me.polygons:
            poly.use_smooth = True
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        ob.parent = rig
        mod = ob.modifiers.new("Armature", "ARMATURE")
        mod.object = rig
        groups = {b: ob.vertex_groups.new(name=b) for b in (bones if fixed is None else [b for b, _ in fixed])}
        segs = {b: bone_seg(b) for b in bones}
        for i, v in enumerate(me.vertices):
            if fixed is not None:
                ws = fixed
            else:
                d = sorted((seg_dist(v.co, *segs[b]), b) for b in bones)[:2]
                ws = [(d[0][1], 1.0)]
                if len(d) > 1:
                    w0, w1 = 1 / (d[0][0] + 0.01) ** 4, 1 / (d[1][0] + 0.01) ** 4
                    ws = [(d[0][1], w0 / (w0 + w1)), (d[1][1], w1 / (w0 + w1))]
            for b, w in ws:
                if w > 0.001:
                    groups[b].add([i], w, "REPLACE")
        return ob

    # --- the body
    for s, side in (("L", 1), ("R", -1)):
        sx = Vector((side, 0, 0))
        ua, fa, hd = P[f"Bip01{s}UpperArm"], P[f"Bip01{s}Forearm"], P[f"Bip01{s}Hand"]
        part(f"UpperArm.{s}", tube(ua, fa, 0.042, 0.036, "skin"), [f"Bip01{s}UpperArm", f"Bip01{s}Forearm"])
        part(f"Forearm.{s}", tube(fa, hd, 0.035, 0.029, "skin"), [f"Bip01{s}Forearm", f"Bip01{s}Hand"])
        f2 = P[f"Bip01{s}Finger2"]
        palm = ellipsoid((hd + f2) / 2, (0.06, 0.05, 0.024), "skin", seg=12, rings=8)
        fingers = tube(f2, P[f"Bip01{s}Finger22"], 0.026, 0.022, "skin", seg=10, steps=2)
        thumb = tube(P[f"Bip01{s}Finger0"], P[f"Bip01{s}Finger02"], 0.014, 0.012, "skin", seg=8, steps=2)
        part(f"Hand.{s}", join(palm, fingers, thumb),
             [f"Bip01{s}Hand", f"Bip01{s}Finger2", f"Bip01{s}Finger21", f"Bip01{s}Finger0", f"Bip01{s}Finger01"])
        th, ca, ft, toe = P[f"Bip01{s}Thigh"], P[f"Bip01{s}Calf"], P[f"Bip01{s}Foot"], P[f"Bip01{s}Toe0"]
        # the bare thigh starts inside the shorts leg (which reaches 45 % down): skin up in the hips pokes out of the
        # shorts when the leg swings, as the hips follow the pelvis
        part(f"Thigh.{s}", tube(th + sx * 0.005 + (ca - th) * 0.3, ca, 0.062, 0.05, "skin", steps=3, cap=0.3),
             [f"Bip01{s}Thigh", f"Bip01{s}Calf"])
        part(f"Calf.{s}", tube(ca, ft, 0.05, 0.036, "skin"), [f"Bip01{s}Calf", f"Bip01{s}Foot"])
        sock_top = ft + (ca - ft) * 0.35
        part(f"Sock.{s}", tube(sock_top, ft - Vector((0, 0, 0.05)), 0.042, 0.04, "sock", steps=2, cap=0.2),
             [f"Bip01{s}Calf", f"Bip01{s}Foot"])  # runs down into the shoe, bends with the ankle
        sv, sf, su = ellipsoid(Vector((ft.x, (ft.y + toe.y) / 2 - 0.01, 0.06)), (0.052, 0.12, 0.095), "shoe", seg=16, rings=10)
        sv = [Vector((v.x, v.y, max(v.z, 0.0))) for v in sv]  # flat soles on the floor
        part(f"Shoe.{s}", (sv, sf, su), [f"Bip01{s}Foot", f"Bip01{s}Toe0"])

    hip = P["Bip01Pelvis"]
    spine = [P[n] for n in ("Bip01Spine", "Bip01Spine1", "Bip01Spine2", "Bip01Neck")]
    torso = loft([(Vector((0, spine[0].y, 0.84)), 0.125, 0.085), (Vector((0, spine[0].y, 0.90)), 0.118, 0.082),
                  (Vector((0, spine[1].y, 0.98)), 0.122, 0.086), (Vector((0, spine[2].y, 1.06)), 0.135, 0.09),
                  (Vector((0, spine[2].y, 1.12)), 0.13, 0.085), (Vector((0, spine[3].y, 1.16)), 0.085, 0.065),
                  (Vector((0, spine[3].y, 1.175)), 0.045, 0.04)], "shirt")
    sleeves = [tube(P[f"Bip01{s}UpperArm"] - Vector((side * 0.02, 0, 0)),
                    P[f"Bip01{s}UpperArm"] + (P[f"Bip01{s}Forearm"] - P[f"Bip01{s}UpperArm"]) * 0.35,
                    0.056, 0.05, "shirt", steps=2, cap=0.3) for s, side in (("L", 1), ("R", -1))]
    part("Torso", join(torso, *sleeves),
         ["Bip01Spine", "Bip01Spine1", "Bip01Spine2", "Bip01Neck", "Bip01LClavicle", "Bip01RClavicle",
          "Bip01LUpperArm", "Bip01RUpperArm"])
    hips = loft([(Vector((0, hip.y, 0.74)), 0.135, 0.09), (Vector((0, hip.y, 0.80)), 0.138, 0.092),
                 (Vector((0, hip.y, 0.87)), 0.128, 0.088)], "shorts")
    legs = [tube(P[f"Bip01{s}Thigh"] + Vector((side * 0.005, 0, -0.03)),  # up into the hips: no gap when it swings
                 P[f"Bip01{s}Thigh"] + (P[f"Bip01{s}Calf"] - P[f"Bip01{s}Thigh"]) * 0.45,
                 0.078, 0.07, "shorts", steps=2, cap=0.5) for s, side in (("L", 1), ("R", -1))]
    part("Shorts", join(hips, *legs), ["Bip01Pelvis", "Bip01Spine", "Bip01LThigh", "Bip01RThigh"])
    part("Neck", tube(P["Bip01Neck"], P["Bip01Head"] + Vector((0, 0, 0.03)), 0.042, 0.04, "skin", steps=2),
         ["Bip01Neck", "Bip01Head"])

    # --- the head: skin, ears and nose, then the face features the shape keys move
    hc = P["Bip01Head"] + Vector((0, -0.01, 0.16))
    hr = Vector((0.16, 0.15, 0.17))
    head_parts = [ellipsoid(hc, hr, "skin", seg=24, rings=16)]
    for side in (1, -1):
        head_parts.append(ellipsoid(hc + Vector((side * 0.155, 0.01, -0.01)), (0.02, 0.03, 0.04), "skin", seg=10, rings=6))
    head_parts.append(ellipsoid(hc + Vector((0, -0.146, -0.045)), (0.016, 0.014, 0.013), "skin", seg=10, rings=6))

    def on_face(ox, oz, out=0.002):
        """The point on the head's front at (ox, oz) from its centre, pushed `out` along the surface normal, and the
        feature frame there (columns: across, up, outward)."""
        y = -hr.y * math.sqrt(max(0.0, 1 - (ox / hr.x) ** 2 - (oz / hr.z) ** 2))
        p = Vector((ox, y, oz))
        n = Vector((p.x / hr.x ** 2, p.y / hr.y ** 2, p.z / hr.z ** 2)).normalized()
        up = (Vector((0, 0, 1)) - n * n.z).normalized()
        across = up.cross(n)
        return hc + p + n * out, Matrix((across, up, n)).transposed()

    features = []  # (kind, side, centre, frame, radii, first vertex, vertex count)
    for kind, ox, oz, r, tile in (("eye", 0.058, -0.01, (0.024, 0.034, 0.007), "eye"),
                                  ("brow", 0.06, 0.05, (0.032, 0.007, 0.006), "hair")):
        for side in (1, -1):
            c, fr = on_face(side * ox, oz)
            g = ellipsoid(c, r, tile, seg=14, rings=8, frame=fr)
            features.append((kind, side, c, fr, r, sum(len(p[0]) for p in head_parts), len(g[0])))
            head_parts.append(g)
    c, fr = on_face(0, -0.085)
    r = (0.032, 0.009, 0.006)
    g = ellipsoid(c, r, "mouth", seg=16, rings=8, frame=fr)
    features.append(("mouth", 0, c, fr, r, sum(len(p[0]) for p in head_parts), len(g[0])))
    head_parts.append(g)
    head = part("Head", join(*head_parts), ["Bip01Head"], fixed=[("Bip01Head", 1.0)])

    # the hair: a cap over the head, lower at the back; brows share its colour
    def hair_edge(phi):  # phi: 0 at the right, pi/2 at the back
        back = (1 + math.sin(phi)) / 2
        return math.pi * (0.33 + 0.35 * back)
    hair = ellipsoid(hc + Vector((0, 0.005, 0.005)), hr * 1.07, "hair", seg=24, rings=10, theta_max=hair_edge)
    part("Hair", hair, ["Bip01Head"], fixed=[("Bip01Head", 1.0)])

    # --- the face channels (standard §4a) as shape keys on the Head, in each feature's own frame
    head.shape_key_add(name="Basis", from_mix=False)
    base = [v.co.copy() for v in head.data.vertices]

    def shape(name, move):
        """move(kind, side, a, b, r) -> (a, b) in the feature's frame (a across, b up, in metres from its centre)."""
        key = head.shape_key_add(name=name, from_mix=False)
        key.value = 0.0
        for kind, side, c, fr, r, first, count in features:
            inv = fr.transposed()
            for i in range(first, first + count):
                loc = inv @ (base[i] - c)
                got = move(kind, side, loc.x, loc.y, r)
                if got is None:
                    continue
                a, b = got
                key.data[i].co = c + fr @ Vector((a, b, loc.z))

    def outer(side, a, r):  # -1 at the inner end (towards the nose), +1 at the outer end
        return max(-1.0, min(1.0, a / r[0] * side))

    shape("blink_eye", lambda k, s, a, b, r: (a, b * 0.08 - 0.004) if k == "eye" else
          ((a, b - 0.006) if k == "brow" else None))
    shape("joy_eye", lambda k, s, a, b, r: (a, b * 0.22 + 0.012 * (1 - (a / r[0]) ** 2) - 0.004) if k == "eye" else
          ((a, b + 0.01) if k == "brow" else None))
    shape("joy_mouth", lambda k, s, a, b, r: (a * 1.3, b + 0.012 * (a / r[0]) ** 2 -
                                              (0.012 * (1 - (a / r[0]) ** 2) if b < 0 else 0)) if k == "mouth" else None)
    shape("anger_eye", lambda k, s, a, b, r: (a, b * 0.6 - 0.004) if k == "eye" else
          ((a, b + 0.012 * outer(s, a, r) - 0.008) if k == "brow" else None))
    shape("anger_mouth", lambda k, s, a, b, r: (a * 0.85, b * 0.6 - 0.01 * (a / r[0]) ** 2 + 0.004) if k == "mouth" else None)
    shape("sorrow_eye", lambda k, s, a, b, r: (a, b * 0.7 - 0.007 * (outer(s, a, r) + 1) / 2) if k == "eye" else
          ((a, b - 0.012 * outer(s, a, r) + 0.004) if k == "brow" else None))
    shape("sorrow_mouth", lambda k, s, a, b, r: (a * 0.8, b * 0.8 - 0.012 * (a / r[0]) ** 2 + 0.005) if k == "mouth" else None)
    shape("doki_eye", lambda k, s, a, b, r: (a * 1.3, b * 1.3) if k == "eye" else
          ((a, b + 0.018) if k == "brow" else None))
    shape("doki_mouth", lambda k, s, a, b, r: (a * 0.45, b * 2.4) if k == "mouth" else None)

    # --- another HST body: the whole of Starter moved onto that character's joints (Ashley's is the one built above)
    if hst_bodies.load()["characters"][who]["body"] != 0:
        hst_bodies.reshape(rig, who)
    if who:  # the add-on's Donor menu shows it, and its export sets mod.json to it
        scene["hst_donor"] = who

    # --- tidy: a collection per kind would hide things from a beginner; keep everything in the scene, rig selected
    for ob in scene.collection.objects:
        ob.select_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    scene["starter_about"] = ("Starter, the example HST character mod: change the parts, the texture or the shape "
                              "keys, then run tools/makemod.py on this file.")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0  # no starter.blend1 backup beside it
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out), compress=True)
    print(f"wrote {out}")


if __name__ == "__main__":
    try:
        import bpy  # noqa: F401
    except ImportError:
        run_in_blender()
    else:
        main()
