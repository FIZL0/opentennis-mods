"""Make a ready character mod from a Blender model: one folder and one .zip the game's Add mod takes.

python3 tools/makemod.py MODEL.blend|MODEL.glb [MORE.glb …] [--mod mod.json] [--out DIR] [--name NAME] [--height M]
blender -b --python tools/makemod.py -- MODEL.blend …   (the same, with Blender's own Python: no Python install)
python3 tools/makemod.py --addon-zip hst_mod_addon.zip   (the Blender add-on: File > Export > HST mod (.zip))

Each model is one costume (c00, c01, … in the order given). A .blend is exported to .glb by Blender in the
background with its default glTF settings plus Custom Properties (spring hair, standard §3b); a .glb exported from
Blender with default settings works as is. Every costume is rerigged onto the HST skeleton (tools/rerig/rerig.py)
and checked (tools/rerig/check.py). The mod.json is the one given with --mod, else the one next to the first model,
else a default one written for you (its id and name from the file name, the donor the HST character nearest in
height). Files next to that mod.json that a mod may carry are copied too: face.json, racket.glb, motions.glb and the
voice*/ and textures/ folders.

Output: DIR/<id>/ (default DIR: the first model's folder) and DIR/<id>.zip. Problems are said in plain words with
what to do; the exit code is 1 when the mod would be refused by the game.
"""
import argparse
import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "psp2gltf"))
sys.path.insert(0, os.path.join(HERE, "rerig"))
sys.path.insert(0, HERE)  # mod_motions.py, hst_disc.py
import check  # noqa: E402
import glb  # noqa: E402
import rerig  # noqa: E402

# the file types the game takes in a mod's zip (opentennis crates/hst-base/src/modfs.rs EXTENSIONS)
ALLOWED = ("json", "glb", "png", "webp", "tm2", "wav", "ogg")
# files and folders next to mod.json that are copied into the mod as they are
EXTRA_FILES = ("face.json", "racket.glb", "motions.glb")
EXTRA_DIRS = ("textures",)  # and every voice*/ folder
FACES = ("morph", "texture", "none")
# in a mod folder makemod wrote: the list of the files it wrote, so it never removes one a modder added (B1)
WROTE = ".makemod"

# Blender's side: export the open .blend to .glb (run as `blender -b FILE.blend --python makemod.py -- --export OUT`)
EXPORT_FLAG = "--export-glb"

# the Blender add-on's installable zip (`makemod.py --addon-zip OUT`): tools/blender/hst_mod_addon.py as the
# package's __init__.py, and beside it this command's own files in the repo's layout, so it runs this code
ADDON_FLAG = "--addon-zip"
ADDON = "hst_mod_addon"
ADDON_FILES = ("tools/makemod.py", "tools/rerig/rerig.py", "tools/rerig/check.py", "tools/psp2gltf/glb.py",
               "standard/hst_skeleton.json", "tools/blender/hst_bodies.py", "tools/blender/hst_bodies.json",
               "tools/hst_disc.py", "tools/mod_motions.py", "tools/blender/hst_motions.py")


class Problem(Exception):
    """A problem the modder fixes: `what` is wrong, `todo` what to do about it."""

    def __init__(self, what, todo=""):
        super().__init__(what)
        self.what, self.todo = what, todo


def say(kind, text):
    print(f"{kind:7} {text}", flush=True)


def blender_args():
    """This script's own arguments: after `--` when Blender runs it, else the command line's."""
    if "--" in sys.argv:
        return sys.argv[sys.argv.index("--") + 1:]
    return sys.argv[1:]


def in_blender():
    try:
        import bpy  # noqa: F401
        return True
    except ImportError:
        return False


def export_open_blend(out):
    """Inside Blender: the open file to .glb, with default settings and Custom Properties (spring hair), in its rest
    pose and without its actions (the costume is a model; a playing move would be taken for its rest pose). The
    donor's moves the modder changed (tools/blender/hst_motions.py) go next to it, for make() to put in motions.glb."""
    import bpy
    rigs = [o for o in bpy.data.objects if o.type == "ARMATURE"]
    was = [(r.data, r.data.pose_position) for r in rigs]
    try:
        for arm, _ in was:
            arm.pose_position = "REST"
        bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_extras=True, export_animations=False)
    finally:
        for arm, pos in was:
            arm.pose_position = pos
    donor_side = donor_sidecar(out)
    if os.path.isfile(donor_side):
        os.remove(donor_side)
    picked = bpy.context.scene.get(DONOR)  # the add-on's Donor menu (or the Starter's make_blend.py)
    if picked is not None:
        with open(donor_side, "w", encoding="utf-8") as f:
            json.dump({"donor": int(picked)}, f)
    rig = bpy.data.objects.get(MOTIONS_RIG)
    side = mod_motions_sidecar(out)
    if os.path.isfile(side):
        os.remove(side)
    if rig is not None and rig.type == "ARMATURE" and bpy.data.actions:
        sys.path.insert(0, os.path.join(HERE, "blender"))
        import hst_motions
        hst_motions.bake(rig, side)


MOTIONS_RIG = "Starter_Rig"  # the rig the add-on loads the donor's moves onto
DONOR = "hst_donor"  # the scene's Donor (tools/blender/hst_mod_addon.py DONOR): unset until picked


def donor_sidecar(glb_path):
    """Where the Blender export leaves the scene's Donor next to the model it exported (`X.glb` -> `X.donor.json`)."""
    return os.path.splitext(glb_path)[0] + ".donor.json"


def picked_donor(glb_path):
    """The Donor picked in the .blend that glb_path was exported from (0-13), or None when none was picked."""
    try:
        n = json.load(open(donor_sidecar(glb_path), encoding="utf-8"))["donor"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return n if isinstance(n, int) and 0 <= n <= 13 else None


def apply_donor(mod, n):
    """Character n as mod.json's donor, params.base, ai_row and hand, as the add-on's export does (its set_donor);
    a mod.json already that character's is kept as it is."""
    sys.path.insert(0, os.path.join(HERE, "blender"))
    import hst_bodies
    p = mod.get("params") if isinstance(mod.get("params"), dict) else {}
    if (mod.get("donor"), p.get("base"), mod.get("ai_row"), mod.get("hand")) == (n, n, n, hst_bodies.hand(n)):
        return
    name = hst_bodies.NAMES[n]
    mod["donor"] = n
    mod["ai_row"] = n
    mod["params"] = {**p, "base": n, "override": p.get("override", {})}
    mod["hand"] = hst_bodies.hand(n)
    mod["donor_why"] = f"Donor {name} (the Blender add-on): at {name}'s proportions, so {name}'s motions and faces fit"
    say("NOTE", f"mod.json: Donor {name}, as picked in the Donor menu (donor, params.base and ai_row {n}, hand "
                f"{mod['hand']})")


def mod_motions_sidecar(glb_path):
    import mod_motions
    return mod_motions.sidecar(glb_path)


def add_motions(baked, costume, stage, mod):
    """The changed moves (`baked`, from export_open_blend) as the mod's motions.glb, checked; mod.json's `motions`
    set. -> True when one was written."""
    import mod_motions
    out = os.path.join(stage, "motions.glb")
    had = os.path.isfile(out)
    done = mod_motions.write(costume, baked, out)
    if not done:
        return False
    if had:
        say("NOTE", "motions.glb: the moves changed in Blender replace the motions.glb next to mod.json")
    donor = mod.get("donor")
    names = [d[0] for d in done]
    say("NOTE", f"motions.glb: the moves you changed ({', '.join(names)}); every other move plays as the donor's")
    others = sorted({d[2] for d in done if d[2] is not None and d[2] != donor})
    if others:
        say("WARN", f"motions.glb: moves loaded from character {', '.join(map(str, others))}, but the donor is {donor}")
        say("", "  what to do: pick the donor they came from, or load the donor's moves again and redo the change")
    frames = {d[1]: d[3] for d in done if d[3]}
    bad = False
    for level, text in mod_motions.check(out, frames):
        if level != "OK":
            say(level, f"motions.glb: {text}")
            bad = True
    if bad:
        raise Problem("The game would refuse this mod's motions.glb (the FAIL lines above).",
                      "Fix those moves in Blender and run this again.")
    mod["motions"] = "motions.glb"
    mod["motions_why"] = (f"changed in Blender from the donor's own: {', '.join(names)} (makemod); the rest play as "
                          "the donor's")
    return True


def find_blender():
    """Blender's program: this one when running inside it, $BLENDER, `blender` on the PATH, or the usual installs."""
    if in_blender():
        import bpy
        return bpy.app.binary_path
    if os.environ.get("BLENDER"):
        return os.environ["BLENDER"]
    p = shutil.which("blender")
    if p:
        return p
    found = ["/Applications/Blender.app/Contents/MacOS/Blender"]
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"),):
        d = os.path.join(base, "Blender Foundation")
        if os.path.isdir(d):
            found += sorted((os.path.join(d, v, "blender.exe") for v in os.listdir(d)), reverse=True)
    return next((p for p in found if os.path.isfile(p)), None)


def blend_to_glb(src, out):
    exe = find_blender()
    if not exe:
        raise Problem(f"{os.path.basename(src)} is a Blender file, and Blender isn't found on this computer.",
                      "Install Blender, or set BLENDER to its program's path, or in Blender use File > Export > "
                      "glTF 2.0 (.glb) and give that file instead.")
    r = subprocess.run([exe, "-b", src, "--python", os.path.abspath(__file__), "--", EXPORT_FLAG, out],
                       capture_output=True, text=True)
    if r.returncode or not os.path.isfile(out):
        tail = "\n".join((r.stdout + r.stderr).strip().splitlines()[-8:])
        raise Problem(f"Blender couldn't export {os.path.basename(src)} to .glb:\n{tail}",
                      "Open the file in Blender and check that File > Export > glTF 2.0 works there.")


def look_at_source(path):
    """Problems rerig would trip on, said plainly before it runs."""
    try:
        g, b = glb.read(path)
    except Exception as e:  # noqa: BLE001
        raise Problem(f"{os.path.basename(path)} isn't a readable .glb ({e}).",
                      "Export it again from Blender as glTF Binary (.glb).")
    skins = g.get("skins", [])
    if not skins:
        raise Problem(f"{os.path.basename(path)} has no armature: the game can only animate a skinned model.",
                      "Parent the mesh to an armature with HST's bones (Ctrl+P > With Automatic Weights), "
                      "or start from a model made with this tool's example rig.")
    names = {rerig.norm(g["nodes"][j].get("name", "")) for s in skins for j in s["joints"]}
    need = [n for n in ("Bip01Pelvis", "Bip01Head", "Bip01Spine", "Bip01LThigh", "Bip01RThigh",
                        "Bip01LUpperArm", "Bip01RUpperArm") if n not in names]
    if need:
        nice = ", ".join(re.sub(r"Bip01(L|R)?", lambda m: "Bip01 " + (m.group(1) + " " if m.group(1) else ""), n) for n in need)
        raise Problem(f"{os.path.basename(path)}'s armature lacks the bones {nice}.",
                      "Name the bones as HST's skeleton does (3ds Max Biped names, e.g. `Bip01 L Thigh`; spaces "
                      "optional): the list is in standard/hst_skeleton.json.")


# check.py's FAIL and WARN lines -> what to do, by the start of the line
ADVICE = [
    ("scene root", "This is a bug in the rerig step, not in your model: please report it with the model."),
    ("one skin", "Join every mesh to one armature: in Blender, select the meshes and Ctrl+J, keep one Armature "
                 "modifier."),
    ("54 core joints", "Add the missing bones with HST's names (standard/hst_skeleton.json)."),
    ("core parents", "In Edit Mode set each listed bone's parent (Bone properties > Relations > Parent) to the one "
                     "after `want`."),
    ("rest pose", "The armature isn't in its rest pose: in Pose Mode clear it (Alt+R, Alt+G) or use Pose > Apply > "
                  "Apply Pose as Rest Pose, then export again."),
    ("bone axes", "That bone points another way than HST's: check it runs from its joint towards the next one down "
                  "the limb."),
    ("Bip01 height", "Scale the character in Blender (apply the scale: Ctrl+A > Scale), or give --height 0.8 (metres "
                     "from the floor to the hips)."),
    ("feet at y=0", "Move the character so its soles touch the floor (height 0) in Blender."),
    ("≤4 weights", "In Weight Paint mode use Weights > Limit Total (limit 4), then Weights > Normalize All."),
    ("≤256", "Split that mesh by material or body region (Edit Mode > P > By Material)."),
    ("face channels", "The face will stay still for these expressions: add shape keys with these names "
                      "(standard §4a), or set \"face\" in mod.json to \"none\"."),
    ("blink_eye", "The character won't blink: add a shape key named blink_eye."),
]


def run_check(path):
    """check.py on one costume -> [(OK|WARN|FAIL, line, advice)]."""
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            check.check(path)
    except Exception as e:  # noqa: BLE001
        raise Problem(f"{os.path.basename(path)} couldn't be checked after fitting ({type(e).__name__}: {e}).",
                      "Check the armature has HST's bone names and one skin (see standard/TUTORIAL.md).")
    out = []
    for line in buf.getvalue().splitlines():
        level, _, text = line.partition(" ")
        text = text.strip()
        advice = next((a for k, a in ADVICE if text.startswith(k)), "")
        out.append((level, text, advice))
    return out


def bip01_height(path):
    g, b = glb.read(path)
    B, _ = rerig.binds(g, b)
    return -B["Bip01"][1, 3] if "Bip01" in B else None


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_") or "my_character"


def default_mod(stem, height, costumes):
    """A mod.json for a model with none: the donor (whose motions, faces and stats it plays with) the HST character
    nearest in height."""
    _, std = rerig.load_standard()
    cast = std["characters"]
    donor = min(cast, key=lambda c: abs(c["bip01_height"] - height))["index"] if height else 0
    name = re.sub(r"[_\-]+", " ", stem).strip().title() or "My Character"
    return {"standard": 1, "id": slug(stem), "name": name, "costumes": costumes, "donor": donor, "hand": "right",
            "params": {"base": donor, "override": {}}, "ai_row": donor, "face": "morph",
            "donor_why": f"made by makemod: {next(c['name'] for c in cast if c['index'] == donor)} is the HST "
                         f"character nearest in height; change donor, params.base and ai_row to play as another"}


def mod_problems(m, folder):
    """What in mod.json the game would refuse, in plain words."""
    bad = []

    def char(key, v):
        if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 13:
            bad.append(f"`{key}` must be an HST character number 0–13 (it is {json.dumps(v)}).")
    if m.get("standard") != 1:
        bad.append(f"`standard` must be 1 (it is {json.dumps(m.get('standard'))}).")
    for k in ("id", "name"):
        if not isinstance(m.get(k), str) or not m.get(k).strip():
            bad.append(f"`{k}` must be some text, e.g. \"{'my_character' if k == 'id' else 'My Character'}\".")
    char("donor", m.get("donor"))
    if m.get("hand") not in ("right", "left"):
        bad.append(f"`hand` must be \"right\" or \"left\" (it is {json.dumps(m.get('hand'))}).")
    p = m.get("params")
    if not isinstance(p, dict):
        bad.append("`params` must be like {\"base\": 0, \"override\": {}}.")
    else:
        char("params.base", p.get("base"))
        if not isinstance(p.get("override", {}), dict):
            bad.append("`params.override` must be stats by column name with their values, e.g. {\"SPE\": 10}, or {}.")
    char("ai_row", m.get("ai_row"))
    if m.get("face") not in FACES:
        bad.append(f"`face` must be one of {', '.join(FACES)} (it is {json.dumps(m.get('face'))}).")
    if m.get("face") == "texture" and not os.path.isfile(os.path.join(folder, "face.json")):
        bad.append("`face` is \"texture\" but there is no face.json next to mod.json (standard §4b).")
    c = m.get("costumes")
    if not isinstance(c, list) or not c:
        bad.append("`costumes` must list the model files, e.g. [\"model/c00.glb\"].")
    else:
        missing = [x for x in c if not os.path.isfile(os.path.join(folder, x))]
        if missing:
            bad.append(f"`costumes` names files that aren't there: {', '.join(missing)}.")
    return bad


def extras(src_dir):
    """Files next to mod.json the mod carries as they are: (path in the mod, path on disk)."""
    out = []
    for f in EXTRA_FILES:
        if os.path.isfile(os.path.join(src_dir, f)):
            out.append((f, os.path.join(src_dir, f)))
    for d in sorted(os.listdir(src_dir)):
        if os.path.isdir(os.path.join(src_dir, d)) and (d in EXTRA_DIRS or d.startswith("voice")):
            for base, _, files in os.walk(os.path.join(src_dir, d)):
                for f in sorted(files):
                    full = os.path.join(base, f)
                    out.append((os.path.relpath(full, src_dir).replace(os.sep, "/"), full))
    return out


def own_files(folder, keep=()):
    """The files in an existing mod folder that makemod didn't write (a .blend, a painted PNG, notes), by their path
    in it: a folder with any is the modder's own and is never removed. What makemod wrote is the folder's WROTE list;
    with none, only mod.json and model/cNN.glb. A folder that is one of `keep` (the mod.json's or a model's own
    folder) counts as the modder's whole. [] when the folder can be replaced (or isn't there)."""
    if not os.path.isdir(folder):
        return []
    if any(os.path.samefile(folder, k) for k in keep if os.path.isdir(k)):
        return sorted(os.listdir(folder)) or ["(the folder itself)"]
    try:  # what makemod wrote there, as it listed it
        with open(os.path.join(folder, WROTE), encoding="utf-8") as f:
            wrote = {line.strip() for line in f if line.strip()} | {WROTE}
    except OSError:
        wrote = None  # a folder from before the list: only mod.json and the costumes are surely makemod's
    own = []
    for base, _, files in os.walk(folder):
        for f in files:
            rel = os.path.relpath(os.path.join(base, f), folder).replace(os.sep, "/")
            if wrote is not None:
                mine = rel in wrote
            else:
                mine = rel == "mod.json" or re.fullmatch(r"model/c\d+\.glb", rel)
            if not mine:
                own.append(rel)
    return sorted(own)


def write_wrote(folder):
    """List every file in the mod folder makemod just wrote, in the folder's WROTE file (not a type the zip takes)."""
    rels = []
    for base, _, files in os.walk(folder):
        rels += [os.path.relpath(os.path.join(base, f), folder).replace(os.sep, "/") for f in files]
    with open(os.path.join(folder, WROTE), "w", encoding="utf-8") as f:
        f.write("".join(r + "\n" for r in sorted(rels)))


def write_zip(folder, path):
    """The mod folder as a zip the game takes: mod.json at the top, only allowed file types, no folder entries."""
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(folder):
            for f in sorted(files):
                rel = os.path.relpath(os.path.join(base, f), folder).replace(os.sep, "/")
                if rel.rsplit(".", 1)[-1].lower() not in ALLOWED:
                    continue
                z.write(os.path.join(base, f), rel)


def make(models, mod_path=None, out_dir=None, name=None, height=None):
    """Build the mod; -> (folder, zip) or raise Problem."""
    models = [os.path.abspath(m) for m in models]
    for m in models:
        if not os.path.isfile(m):
            raise Problem(f"{m} isn't there.", "Check the file name.")
        if os.path.splitext(m)[1].lower() not in (".blend", ".glb"):
            raise Problem(f"{os.path.basename(m)} is neither a .blend nor a .glb.",
                          "Give a Blender file, or in Blender use File > Export > glTF 2.0 (.glb).")
    first = models[0]
    if mod_path is None and os.path.isfile(os.path.join(os.path.dirname(first), "mod.json")):
        mod_path = os.path.join(os.path.dirname(first), "mod.json")
    out_dir = os.path.abspath(out_dir or os.path.dirname(first))
    costumes = [f"model/c{i:02}.glb" for i in range(len(models))]
    work = tempfile.mkdtemp(prefix="makemod-")
    try:
        built, failed, baked, donor = [], False, None, None
        for i, src in enumerate(models):
            label = f"costume {i} ({os.path.basename(src)})"
            if src.lower().endswith(".blend"):
                say("...", f"{label}: exporting from Blender")
                glb_in = os.path.join(work, f"src{i:02}.glb")
                blend_to_glb(src, glb_in)
            else:
                glb_in = src
            if i == 0 and os.path.isfile(mod_motions_sidecar(glb_in)):
                baked = mod_motions_sidecar(glb_in)  # the moves changed in Blender (export_open_blend)
            if i == 0:
                donor = picked_donor(glb_in)  # the Donor menu's pick (export_open_blend)
            look_at_source(glb_in)
            out = os.path.join(work, f"c{i:02}.glb")
            say("...", f"{label}: fitting onto the HST skeleton")
            try:
                rerig.rerig(glb_in, out, height=height)
            except Exception as e:  # noqa: BLE001
                raise Problem(f"{label} couldn't be fitted onto the HST skeleton ({type(e).__name__}: {e}).",
                              "Check the armature has HST's bone names and one skin (see standard/TUTORIAL.md).")
            for level, text, advice in run_check(out):
                if level == "OK":
                    continue
                say(level, f"{label}: {text}")
                if advice:
                    say("", f"  what to do: {advice}")
                failed |= level == "FAIL"
            built.append(out)
        if failed:
            raise Problem("The game would refuse this mod (the FAIL lines above).", "Fix those in Blender and run this again.")

        if mod_path:
            try:
                mod = json.load(open(mod_path, encoding="utf-8"))
            except (OSError, ValueError) as e:
                raise Problem(f"{mod_path} can't be read as JSON ({e}).",
                              "Fix it (a JSON checker shows where), or delete it to get a default one.")
            if not isinstance(mod, dict):
                raise Problem(f"{mod_path} must be one {{…}} object.", "Delete it to get a default one.")
            if name:
                mod["name"] = name
            if mod.get("costumes") not in (None, costumes):
                say("NOTE", f"mod.json's costumes {mod.get('costumes')} are set to the models made: {costumes}")
            mod["costumes"] = costumes
            src_dir = os.path.dirname(os.path.abspath(mod_path))
        else:
            stem = name or re.sub(r"_c\d+$", "", os.path.splitext(os.path.basename(first))[0])
            mod = default_mod(stem, bip01_height(built[0]), costumes)
            if name:
                mod["name"] = name
            src_dir = None
            say("NOTE", f"no mod.json found: wrote a default one (id {mod['id']}, donor {mod['donor']}); edit it "
                        "in the mod folder and run this again with --mod to change them")

        if donor is not None:
            apply_donor(mod, donor)

        folder = os.path.join(out_dir, slug(str(mod.get("id") or "")) if mod.get("id") else "my_character")
        if mod.get("id") and os.path.basename(folder) != mod["id"]:
            say("NOTE", f"the folder is named {os.path.basename(folder)} (plain letters, digits and _); the id in "
                        f"mod.json stays {mod['id']!r}")
        stage = os.path.join(work, "mod")
        os.makedirs(os.path.join(stage, "model"))
        for c, f in zip(costumes, built):
            shutil.copyfile(f, os.path.join(stage, c))
        skipped = []
        for rel, full in extras(src_dir) if src_dir else []:
            if rel.rsplit(".", 1)[-1].lower() not in ALLOWED:
                skipped.append(rel)
                continue
            os.makedirs(os.path.dirname(os.path.join(stage, rel)) or stage, exist_ok=True)
            shutil.copyfile(full, os.path.join(stage, rel))
        if skipped:
            say("NOTE", f"left out (the game takes only {', '.join(ALLOWED)} files): {', '.join(skipped)}")
        if baked:
            add_motions(baked, built[0], stage, mod)
        with open(os.path.join(stage, "mod.json"), "w", encoding="utf-8") as f:
            json.dump(mod, f, indent=2, ensure_ascii=False)
            f.write("\n")
        bad = mod_problems(mod, stage)
        if bad:
            for b in bad:
                say("FAIL", f"mod.json: {b}")
            raise Problem("The game would refuse this mod's mod.json (the FAIL lines above).",
                          f"Fix {mod_path or 'mod.json'} and run this again.")

        zpath = folder + ".zip"
        own = own_files(folder, [os.path.dirname(m) for m in models] + ([src_dir] if src_dir else []))
        if own:  # never remove a modder's own files: the zip alone is written
            write_zip(stage, zpath)
            shown = ", ".join(own[:3]) + (f" and {len(own) - 3} more" if len(own) > 3 else "")
            say("WARN", f"the mod's folder wasn't written: {folder} is there already and holds your own files "
                        f"({shown}), so it is left as it is. The zip has everything.")
            say("", f"  what to do: to get the folder too, give another --out (or a mod.json with another id)")
            return None, zpath
        if os.path.isdir(folder):
            shutil.rmtree(folder)  # an earlier export of this mod: only files makemod writes
        shutil.copytree(stage, folder)
        write_wrote(folder)
        write_zip(folder, zpath)
        return folder, zpath
    finally:
        shutil.rmtree(work, ignore_errors=True)


def build_addon_zip(path):
    """The Blender add-on (File > Export > HST mod (.zip)) as one zip that Blender's Install from Disk takes."""
    path = os.path.abspath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in addon_entries():
            # the same bytes every time (no file dates or modes), so the zip committed at the repo root only
            # changes when its sources do
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            info.create_system = 3
            z.writestr(info, data, compresslevel=9)
    return path


def addon_entries():
    """The add-on zip's (name, bytes), in order; line ends as LF, so a Windows checkout builds the same zip."""
    files = [(os.path.join(HERE, "blender", ADDON + ".py"), f"{ADDON}/__init__.py")]
    files += [(os.path.join(ROOT, rel), f"{ADDON}/{rel}") for rel in ADDON_FILES]
    out = []
    for src, name in files:
        with open(src, "rb") as f:
            out.append((name, f.read().replace(b"\r\n", b"\n")))
    return out


def main(argv=None):
    argv = blender_args() if argv is None else argv
    if argv[:1] == [EXPORT_FLAG]:  # Blender's side of blend_to_glb
        export_open_blend(argv[1])
        return 0
    if argv[:1] == [ADDON_FLAG]:
        if len(argv) != 2:
            say("PROBLEM", f"give where to write the add-on: makemod.py {ADDON_FLAG} {ADDON}.zip")
            return 1
        say("DONE", f"Blender add-on {build_addon_zip(argv[1])}: in Blender, Edit > Preferences > Add-ons > "
                    "Install from Disk, tick it, then File > Export > HST mod (.zip)")
        return 0
    ap = argparse.ArgumentParser(prog="makemod", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("models", nargs="+", help="one .blend or .glb per costume, c00 first")
    ap.add_argument("--mod", help="the mod.json to use (default: the one next to the first model, else a new one)")
    ap.add_argument("--out", help="folder to write <id>/ and <id>.zip in (default: the first model's folder)")
    ap.add_argument("--name", help="the character's name, as the game shows it")
    ap.add_argument("--height", type=float, help="scale the character so its hips are this many metres up (HST: 0.58–0.95)")
    a = ap.parse_args(argv)
    try:
        folder, zpath = make(a.models, a.mod, a.out, a.name, a.height)
    except Problem as p:
        say("PROBLEM", p.what)
        if p.todo:
            say("", f"what to do: {p.todo}")
        return 1
    say("DONE", f"mod folder {folder}" if folder else "mod zip (its folder wasn't written, see WARN above)")
    say("", f"zip {zpath}: in the game, Mods > Add mod and pick this file")
    return 0


if __name__ == "__main__":
    code = main()
    if in_blender():
        sys.stdout.flush()
        os._exit(code)  # Blender would otherwise stay open on a script's exit code
    sys.exit(code)
