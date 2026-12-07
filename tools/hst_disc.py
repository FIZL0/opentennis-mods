"""HST's own motions read straight from the person's Hot Shots Tennis disc image (.iso), in plain Python with numpy:
no unpacking step, no Rust, nothing written to disk. The Blender add-on's "Load donor's moves" runs it with Blender's
own Python; nothing read from the disc is ever committed.

    python3 tools/hst_disc.py ISO N    lists character N's motions (name, frames, face or not)

What it reads, and the code it follows (opentennis crates, the same as tools/fore2gltf):
 - the ISO 9660 file system: PC/PCnnC00.XB (the body's model) and PCANI/PCnnANI.XB (its motions);
 - the `xe\\0\\x01` archives (tools/unxb: stored, LZ, Huffman and Huffman-then-LZ entries), only the entries it needs;
 - the .MDL's node tree: names, parents, rest locals (hst-data mdl.rs `tree_item`);
 - each motion's .ANI2 (hst-data ani.rs) and its .MOR face tracks (mor.rs);
 - the game's sampler, as it draws a clip (hst-sim pose.rs `Clip::sample_drawn`: squad rotations, Hermite positions
   scaled by bone length; face.rs `sample`), at every game frame (60 Hz).

Matrices are row-vector, as the game's (model = local . parent), in game space (metres, Y down, facing +Z).
"""
import os
import re
import struct
import sys

import numpy as np

SECTOR = 2048
DISC_ID = "SCUS_976.10"  # Hot Shots Tennis (USA)

# hst_data::ani::MOTIONS, the game's motion table, in its order; a motion's name in a mod drops the `_pc%02d`
MOTIONS = [
    "mo_pc%02d_ad00", "mo_pc%02d_tb_f_ad00", "mo_pc%02d_tb_b_ad00", "mo_pc%02d_run_f", "mo_pc%02d_run_b",
    "mo_pc%02d_run_l", "mo_pc%02d_run_r", "mo_pc%02d_dush_f", "mo_pc%02d_ad01", "mo_pc%02d_tb_f_ad01",
    "mo_pc%02d_tb_b_ad01", "mo_pc%02d_run_f_ti", "mo_pc%02d_run_b_ti", "mo_pc%02d_run_l_ti", "mo_pc%02d_run_r_ti",
    "mo_pc%02d_dush_f_ti", "sh_pc%02d_f_t", "sh_pc%02d_b_t", "sh_pc%02d_f_s", "sh_pc%02d_b_s", "sh_pc%02d_f_l",
    "sh_pc%02d_b_l", "sh_pc%02d_f_v", "sh_pc%02d_b_v", "sh_pc%02d_f_v_l", "sh_pc%02d_b_v_l", "sh_pc%02d_f_t_c",
    "sh_pc%02d_b_t_c", "sh_pc%02d_f_w", "sh_pc%02d_b_w", "mo_pc%02d_receive_f", "sh_pc%02d_s_n",
    "sh_pc%02d_serve_ad00", "mo_pc%02d_serve_l", "mo_pc%02d_serve_r", "sh_pc%02d_serve_up00",
    "sh_pc%02d_serve_up01", "sh_pc%02d_serve_t", "sh_pc%02d_serve_u", "sh_pc%02d_f_k01", "sh_pc%02d_b_k01",
    "sh_pc%02d_s_k01", "sh_pc%02d_s_u_k01", "re_pc%02d_ball", "re_pc%02d_gu", "re_pc%02d_di", "re_pc%02d_gu_set",
    "re_pc%02d_di_set", "sh_pc%02d_s_n_dummy", "sh_pc%02d_serve_t_dummy", "re_pc%02d_ball_dummy",
    "mo_pc%02d_receive_f_dummy", "sh_pc%02d_serve_ad00_ball", "re_pc%02d_gu_set_dummy", "re_pc%02d_co01_f",
]
# the four reactions never loop: a mod's may be shorter than the donor's (standard §6 motions)
REACTIONS = ("re_gu", "re_di", "re_gu_set", "re_di_set")


def mod_name(motion):
    """`sh_pc%02d_f_t` -> `sh_f_t`: the motion's name in a mod's motions.glb."""
    return motion.replace("_pc%02d", "")


def file_stem(motion, n):
    return motion.replace("%02d", f"{n:02d}")


# names a mod's motions.glb may use: every skeletal motion (the ball paths and root dummies aren't)
NAMES = [mod_name(m) for m in MOTIONS if not m.endswith("_dummy") and not m.endswith("_ball") or m == "re_pc%02d_ball"]


class DiscError(Exception):
    """The disc image can't be read as Hot Shots Tennis: the message says why, in plain words."""


# --- ISO 9660 -----------------------------------------------------------------------------------------------------

class Iso:
    """A read-only ISO 9660 image: `read("PCANI/PC03ANI.XB")` -> bytes (names match without case or `;1`)."""

    def __init__(self, path):
        if not os.path.isfile(path):
            raise DiscError(f"{path} isn't there.")
        self.f = open(path, "rb")
        pvd = self._at(16 * SECTOR, SECTOR)
        if pvd[1:6] != b"CD001":
            raise DiscError(f"{os.path.basename(path)} isn't a disc image (.iso): no ISO 9660 file system in it.")
        self.root = self._record(pvd, 156)

    def close(self):
        self.f.close()

    def _at(self, off, n):
        self.f.seek(off)
        return self.f.read(n)

    @staticmethod
    def _record(d, o):
        n = d[o]
        extent, size = struct.unpack_from("<I", d, o + 2)[0], struct.unpack_from("<I", d, o + 10)[0]
        flags, nlen = d[o + 25], d[o + 32]
        name = d[o + 33:o + 33 + nlen].decode("ascii", "replace").split(";")[0].rstrip(".").upper()
        return {"len": n, "extent": extent, "size": size, "dir": bool(flags & 2), "name": name}

    def _list(self, rec):
        d = self._at(rec["extent"] * SECTOR, rec["size"])
        out, o = {}, 0
        while o < len(d):
            if d[o] == 0:  # records don't cross sectors: skip to the next one
                o = (o // SECTOR + 1) * SECTOR
                continue
            r = self._record(d, o)
            if r["name"] not in ("\x00", "\x01"):
                out[r["name"]] = r
            o += r["len"]
        return out

    def find(self, path):
        rec = self.root
        for part in path.replace("\\", "/").strip("/").split("/"):
            rec = self._list(rec).get(part.upper()) if rec["dir"] else None
            if rec is None:
                return None
        return rec

    def read(self, path):
        rec = self.find(path)
        if rec is None or rec["dir"]:
            raise DiscError(f"the disc has no {path}: is it Hot Shots Tennis (USA, {DISC_ID})?")
        return self._at(rec["extent"] * SECTOR, rec["size"])

    def disc_id(self):
        """The game's id from SYSTEM.CNF (`SCUS_976.10`), or None."""
        try:
            cnf = self.read("SYSTEM.CNF").decode("ascii", "replace")
        except DiscError:
            return None
        m = re.search(r"cdrom0:\\?([A-Z]{4}_\d{3}\.\d{2})", cnf)
        return m.group(1) if m else None


# --- xe archives (tools/unxb) ---------------------------------------------------------------------------------------

def _lz(src, size):
    out = bytearray()
    s = 0
    while len(out) < size:
        c = src[s]
        s += 1
        if c & 3 == 0:
            n = (c >> 2) + 1
            out += src[s:s + n]
            s += n
            continue
        if c & 1:
            v = c | src[s] << 8
            s += 1
            length, dist = (v >> 1 & 7) + 3, v >> 4
        else:
            v = c | src[s] << 8 | src[s + 1] << 16
            s += 2
            length, dist = (v >> 2 & 0x3FF) + 3, v >> 12
        start = len(out) - dist
        if start < 0:
            raise DiscError("an archive on the disc is damaged (LZ distance before its start)")
        if dist >= length:
            out += out[start:start + length]
        else:
            for i in range(length):
                out.append(out[start + i])
    return bytes(out[:size])


def _rev(v, bits):
    return int(f"{v:0{bits}b}"[::-1], 2) if bits else 0


def _huffman(src, size):
    table = [(0xFF, 0)] * 1024
    p = 0
    max_len = src[p]
    p += 1
    code = 0
    for length in range(1, max_len + 1):
        count = src[p]
        p += 1
        for _ in range(count):
            sym = src[p]
            p += 1
            i = _rev(code & ((1 << length) - 1), length)
            while i < 1024:
                table[i] = (length, sym)
                i += 1 << length
            if length < 11:
                code += 1
        code <<= 1
    p += p & 1
    halves = memoryview(src)[p:]
    nh = len(halves) // 2
    words = struct.unpack_from(f"<{nh}H", halves, 0) if nh else ()
    hi = 0
    bits = n = 0
    out = bytearray()
    while len(out) < size:
        if n < 16:
            bits |= (words[hi] if hi < nh else 0) << n
            hi += 1
            n += 16
        length, sym = table[bits & 0x3FF]
        if length < 11:
            out.append(sym)
            bits >>= length
            n -= length
        else:
            bits >>= 10
            n -= 10
            if n < 16:
                bits |= (words[hi] if hi < nh else 0) << n
                hi += 1
                n += 16
            out.append(bits & 0xFF)
            bits >>= 8
            n -= 8
    return bytes(out)


def _block(d, at, dec):
    size, packed = struct.unpack_from("<II", d, at)
    src = d[at + 8:]
    return bytes(src[:size]) if packed == 0 else dec(src, size)


def xb_entries(data):
    """An `xe\\0\\x01` archive (little-endian, PS2) -> {entry path (`data/taguchi/x.MDL`): a reader () -> bytes}."""
    if data[:4] != b"xe\x00\x01":
        raise DiscError("a file on the disc isn't the game's archive (no xe header)")
    count = struct.unpack_from("<I", data, 4)[0]
    names = _block(data, 8 + count * 8, _lz)
    out, p = {}, 0
    for i in range(count):
        ln = names[p]
        name = names[p + 2:p + 2 + ln].decode("ascii", "replace")
        p += ln + 3
        size, w = struct.unpack_from("<II", data, 8 + i * 8)
        rel = "/".join(c for c in re.split(r"[\\/]", name) if c not in ("", ".", ".."))

        def read(size=size, w=w, rel=rel):
            off, kind = (w & 0x0FFFFFFF) * 4, w >> 28
            if kind == 3:
                b = data[off:off + size]
            elif kind == 2:
                b = _block(data, off, _lz)
            elif kind == 1:
                b = _block(data, off, _huffman)
            elif kind == 0:
                b = _block(_block(data, off, _huffman), 0, _lz)
            else:
                raise DiscError(f"{rel}: unknown archive entry kind {kind}")
            if len(b) != size:
                raise DiscError(f"{rel}: decoded {len(b)} bytes, expected {size}")
            return bytes(b)
        out[rel] = read
    return out


# --- MDL node tree, ANI2, MOR -------------------------------------------------------------------------------------

def _align(x):
    return (x + 15) & ~15


def mdl_skeleton(d):
    """A .MDL's node tree -> (names, parents (index or None), rest locals [4x4 row-vector])."""
    names, parents, rest = [], [], []
    p = [0]

    def take(n):
        b = d[p[0]:p[0] + n]
        if len(b) < n:
            raise DiscError("a model on the disc is cut short")
        p[0] = _align(p[0] + n)
        return b

    def item(depth, parent):
        if depth > 64:
            raise DiscError("a model on the disc has too deep a node tree")
        h = take(0x40)
        nsize = struct.unpack_from("<i", h, 0x38)[0]
        names.append(take(nsize).split(b"\0")[0].decode("ascii", "replace"))
        m = take(0xC0)
        rest.append(np.array(struct.unpack_from("<16f", m, 0x40), np.float64).reshape(4, 4))
        parents.append(parent)
        me = len(names) - 1
        for _ in range(struct.unpack_from("<i", take(4), 0)[0]):
            item(depth + 1, me)

    take(1)
    item(0, None)
    return names, parents, rest


def parse_ani2(d):
    """An .ANI2 -> (ticks per frame, [track: {name, length, rot: [(tick, q)], pos: [(tick, v4)]}])."""
    tpf, count = struct.unpack_from("<ii", d, 0)
    p, tracks, todo = 0x10, [], [count]
    while todo:
        if todo[-1] == 0:
            todo.pop()
            continue
        todo[-1] -= 1
        nlen, length = struct.unpack_from("<if", d, p)
        p += 16
        name = d[p:p + nlen].split(b"\0")[0].decode("ascii", "replace")
        p = _align(p + nlen)
        lists = []
        for _ in range(2):
            n = struct.unpack_from("<i", d, p)[0]
            p = _align(p + 4)
            ticks = struct.unpack_from(f"<{n}i", d, p)
            p = _align(p + 4 * n)
            vals = np.array(struct.unpack_from(f"<{4 * n}f", d, p), np.float64).reshape(n, 4)
            p += 16 * n
            lists.append((np.array(ticks, np.float64), vals))
        children = struct.unpack_from("<i", d, p)[0]
        p = _align(p + 4)
        tracks.append({"name": name, "length": length, "rot": lists[0], "pos": lists[1]})
        todo.append(children)
    if p != len(d):
        raise DiscError("a motion on the disc has bytes left after its tracks")
    return tpf, tracks


def parse_mor(d):
    """A .MOR -> (ticks per frame, [(target name without its `face\\x01` prefix, ticks, weights)])."""
    p = [0]

    def take(n):
        b = d[p[0]:p[0] + n]
        p[0] = _align(p[0] + n)
        return b
    tpf, count = struct.unpack_from("<ii", take(8), 0)
    out = []
    for _ in range(count):
        nsize, n = struct.unpack_from("<ii", take(8), 0)
        name = take(nsize).split(b"\0")[0].decode("ascii", "replace").split("\x01")[-1]
        ticks = np.array(struct.unpack_from(f"<{n}i", take(4 * n), 0), np.float64)
        vals = np.array(struct.unpack_from(f"<{n}f", take(4 * n), 0), np.float64)
        out.append((name, ticks, vals))
    return tpf, out


# --- the game's sampler (hst-sim pose.rs, host arithmetic as `sample_drawn`) --------------------------------------

def _qmul(a, b):
    ax, ay, az, aw = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    bx, by, bz, bw = b[..., 0], b[..., 1], b[..., 2], b[..., 3]
    return np.stack([aw * bx + ax * bw + ay * bz - az * by, aw * by + ay * bw + az * bx - ax * bz,
                     aw * bz + az * bw + ax * by - ay * bx, aw * bw - ax * bx - ay * by - az * bz], -1)


def _conj(q):
    return q * np.array([-1, -1, -1, 1.0])


def _qlog(q):
    n = np.linalg.norm(q[..., :3], axis=-1)
    a = np.arctan2(n, q[..., 3])
    k = np.where(n <= 0, 0.0, a / np.where(n <= 0, 1, n))
    return np.concatenate([q[..., :3] * k[..., None], np.zeros(q.shape[:-1] + (1,))], -1)


def _qexp(v):
    n = np.linalg.norm(v[..., :3], axis=-1)
    k = np.where(n <= 1e-4, 1.0, np.sin(n) / np.where(n <= 1e-4, 1, n))
    return np.concatenate([v[..., :3] * k[..., None], np.cos(n)[..., None]], -1)


def _squad_controls(q):
    """pose.rs `squad_control` for every key (the ends mirror their neighbour)."""
    n = len(q)
    prev = np.concatenate([q[1:2], q[:-1]]) if n > 1 else q
    nxt = np.concatenate([q[1:], q[-2:-1]]) if n > 1 else q
    e = _qexp(-(_qlog(_qmul(_conj(q), prev)) + _qlog(_qmul(_conj(q), nxt))) * 0.125)
    return _qmul(q, e)


def _slerp(a, b, t):
    """pose.rs `host_slerp`: a plain lerp for a negative or near-1 dot, else the slerp (no normalising)."""
    dot = np.sum(a * b, -1)
    sin2 = 1 - dot * dot
    plain = (dot < 0) | (sin2 <= 0) | (dot > 0.999)
    s = np.sqrt(np.where(plain, 1.0, sin2))
    theta = np.arctan2(s, dot)
    w1 = np.where(plain, 1 - t, np.sin((1 - t) * theta) / s)
    w2 = np.where(plain, t, np.sin(t * theta) / s)
    return a * w1[..., None] + b * w2[..., None]


def _find(ticks, t):
    """Per sample tick: (key index, fraction, held) as pose.rs `Keys::find` (held: the end key, no blend)."""
    n = len(ticks)
    i = np.clip(np.searchsorted(ticks, t, side="right") - 1, 0, max(n - 2, 0))
    held = (t >= ticks[-1]) | (t <= ticks[0])
    hold_i = np.where(t >= ticks[-1], n - 1, 0)
    span = ticks[np.minimum(i + 1, n - 1)] - ticks[i]
    u = np.where(span > 0, (t - ticks[i]) / np.where(span > 0, span, 1), 0.0)
    return i, u, held, hold_i


def sample_rotation(ticks, q, t):
    """Squad between keys at ticks `t` (array) -> [len(t), 4]."""
    if len(ticks) == 1:
        return np.repeat(q[:1], len(t), 0)
    s = _squad_controls(q)
    i, u, held, hold_i = _find(ticks, t)
    a = _slerp(q[i], q[i + 1], u)
    b = _slerp(s[i], s[i + 1], u)
    out = _slerp(a, b, 2 * (1 - u) * u)
    return np.where(held[:, None], q[hold_i], out)


def _position_tangents(ticks, p):
    n = len(p)
    tin, tout = np.zeros_like(p), np.zeros_like(p)
    if n == 2:
        tin[:] = tout[:] = p[1] - p[0]
    elif n > 2:
        for i in range(1, n - 1):
            span = ticks[i + 1] - ticks[i - 1]
            v = p[i + 1] - p[i - 1]
            tin[i] = v * ((ticks[i] - ticks[i - 1]) / span)
            tout[i] = v * ((ticks[i + 1] - ticks[i]) / span)
        first = ((p[1] - p[0]) * 3 - tin[1]) * 0.5
        last = ((p[n - 1] - p[n - 2]) * 3 - tout[n - 2]) * 0.5
        tin[0] = tout[0] = first
        tin[n - 1] = tout[n - 1] = last
    return tin, tout


def sample_position(ticks, p, t):
    """Hermite between keys (Catmull-Rom tangents) at ticks `t` -> [len(t), 4]."""
    if len(ticks) == 1:
        return np.repeat(p[:1], len(t), 0)
    tin, tout = _position_tangents(ticks, p)
    i, u, held, hold_i = _find(ticks, t)
    u = u[:, None]
    u2, u3 = u * u, u * u * u
    h01 = 3 * u2 - 2 * u3
    h00, h11, h10 = 1 - h01, u3 - u2, u + u3 - 2 * u2
    out = p[i] * h00 + tout[i] * h10 + tin[i + 1] * h11 + p[i + 1] * h01
    return np.where(held[:, None], p[hold_i], out)


def q_rows(q):
    """pose.rs `q_matrix`: a key quaternion -> the local's rotation rows [..., 3, 3]."""
    x, y, z, w = q[..., 0], q[..., 1], q[..., 2], q[..., 3]
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def sample_face(ticks, vals, t):
    """face.rs `sample` (no UV ramp): linear between keys, ramping from 0 to the first key, held after the last."""
    first = ticks[0]
    ramp = vals[0] * t / first if first > 0 else np.full_like(t, vals[0])
    mid = np.interp(t, ticks, vals)
    return np.where(t < first, ramp, np.where(t >= ticks[-1], vals[-1], mid))


class Skeleton:
    """A body's node tree: names, parents, rest locals (row-vector, game space)."""

    def __init__(self, names, parents, rest):
        self.names, self.parents, self.rest = names, parents, rest
        self.index = {n: i for i, n in enumerate(names)}

    def worlds(self, locals_):
        """[node][frames, 4, 4] locals -> worlds (row-vector: world = local . parent world)."""
        out = [None] * len(self.names)
        for i, par in enumerate(self.parents):  # parents come before their children (depth first)
            out[i] = locals_[i] if par is None else locals_[i] @ out[par]
        return out

    def rest_worlds(self):
        return self.worlds([r[None] for r in self.rest])


class Motion:
    """One motion as the game draws it on its own body: `locals` [node][frames, 4, 4] (rest where unkeyed),
    `face` {target: weights per frame} (from its .MOR), `frames` its length in game frames (last key / ticks per frame:
    the game's `Clip::length`), `keyed` the node names it keys."""

    def __init__(self, name, frames, locals_, face, keyed):
        self.name, self.frames, self.locals, self.face, self.keyed = name, frames, locals_, face, keyed


def motion(sk, ani, mor=None, name=""):
    """Sample an .ANI2 (and its .MOR) on skeleton `sk` at every game frame: frame f at tick f x ticks per frame."""
    tpf, tracks = parse_ani2(ani)
    tpf = max(tpf, 1)
    end = max([0.0] + [float(lst[0][-1]) for t in tracks for lst in (t["rot"], t["pos"]) if len(lst[0])])
    length = end / tpf
    frames = int(np.ceil(length)) + 1
    t = np.arange(frames, dtype=np.float64) * tpf
    locals_ = [np.repeat(r[None], frames, 0) for r in sk.rest]
    keyed = []
    for tr in tracks:
        node = sk.index.get(tr["name"])
        if node is None or (not len(tr["rot"][0]) and not len(tr["pos"][0])):
            continue
        keyed.append(tr["name"])
        r = sk.rest[node][3]
        if tr["length"] == 0 or tr["name"] == "Bip01Pelvis":
            scale = 1.0
        else:
            bone = abs(r[1]) if tr["name"] == "Bip01" else float(np.linalg.norm(r[:3]))
            scale = bone / tr["length"]
        if len(tr["rot"][0]):
            # normalised, as tools/fore2gltf bakes it: squad between far-apart keys lerps to a shorter quaternion,
            # whose raw rows (the game's own) are no rotation a rig can hold
            q = sample_rotation(tr["rot"][0], tr["rot"][1], t)
            locals_[node][:, :3, :3] = q_rows(q / np.linalg.norm(q, axis=-1, keepdims=True))
        if len(tr["pos"][0]):
            p = sample_position(tr["pos"][0], tr["pos"][1], t)
            locals_[node][:, 3, :3] = p[:, :3] * scale
            locals_[node][:, 3, 3] = p[:, 3]
    face = {}
    if mor:
        ftpf, ftracks = parse_mor(mor)
        ftpf = max(ftpf, 1)
        last = max([0.0] + [float(tk[-1]) for _, tk, _ in ftracks if len(tk)])
        fframes = max(frames, int(np.ceil(last / ftpf)) + 1)
        ft = np.arange(fframes, dtype=np.float64) * ftpf
        for target, tk, vals in ftracks:
            if len(tk):
                face[target] = sample_face(tk, vals, ft)
    return Motion(name, round(length), locals_, face, keyed)


# --- a character's motions from the disc ---------------------------------------------------------------------------

def open_disc(path):
    """The disc image at `path` as an Iso, refused in plain words unless it is Hot Shots Tennis (USA)."""
    iso = Iso(path)
    did = iso.disc_id()
    if did != DISC_ID:
        iso.close()
        raise DiscError(f"{os.path.basename(path)} is {'disc ' + did if did else 'not a PlayStation 2 disc'}, not Hot "
                        f"Shots Tennis (USA, {DISC_ID}).")
    return iso


def skeleton(iso, n):
    """Character n's body (PC/PCnnC00.XB's pcNN_t*.MDL) -> Skeleton."""
    entries = xb_entries(iso.read(f"PC/PC{n:02d}C00.XB"))
    body = f"pc{n:02d}_t"
    mdl = next((k for k in entries if k.rsplit("/", 1)[-1].lower().startswith(body) and k.lower().endswith(".mdl")),
               None)
    if mdl is None:
        raise DiscError(f"the disc's PC/PC{n:02d}C00.XB holds no body model")
    return Skeleton(*mdl_skeleton(entries[mdl]()))


def motions(path, n, only=None):
    """Character n's motions from the disc image at `path`: (Skeleton, {mod name (`sh_f_t`): Motion}), in the game's
    order; the ball paths and root dummies (not skeletal) are left out. `only`: just these mod names."""
    if not 0 <= n <= 13:
        raise DiscError(f"{n} isn't an HST character (0-13).")
    iso = open_disc(path)
    try:
        sk = skeleton(iso, n)
        entries = xb_entries(iso.read(f"PCANI/PC{n:02d}ANI.XB"))
    finally:
        iso.close()
    by_stem = {k.rsplit("/", 1)[-1].lower(): v for k, v in entries.items()}
    out = {}
    for m in MOTIONS:
        name = mod_name(m)
        if name not in NAMES or (only is not None and name not in only):
            continue
        stem = file_stem(m, n).lower()
        ani = by_stem.get(stem + ".ani2")
        if ani is None:
            continue
        mor = by_stem.get(stem + ".mor")
        mo = motion(sk, ani(), mor() if mor else None, name)
        if "Bip01" in mo.keyed or "Bip01Pelvis" in mo.keyed:
            out[name] = mo
    return sk, out


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 1
    try:
        _, got = motions(argv[0], int(argv[1]))
    except DiscError as e:
        print("PROBLEM", e)
        return 1
    for name, mo in got.items():
        print(f"{name:16} {mo.frames:4} frames  {len(mo.keyed):3} joints  {'face' if mo.face else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
