"""Blender add-on: File > Export > HST mod (.zip), a ready Hot Shots Tennis Rust character mod from the open scene.

Install the zip that `python3 tools/makemod.py --addon-zip hst_mod_addon.zip` builds (Edit > Preferences > Add-ons >
Install from Disk), tick it, then File > Export > HST mod (.zip). No terminal and no separate Python are needed: the
add-on runs tools/makemod.py's own code (it ships inside the zip) with Blender's Python.

The scene is exported to .glb with Blender's default glTF settings plus Custom Properties (spring hair), fitted onto
the HST skeleton (rerig) and checked (check.py), exactly as `makemod.py` does. Next to the chosen .zip the mod's
folder is written too (its mod.json can be edited and given back). A mod.json next to the .blend is used when there is
one. Problems show in Blender's status bar and in a popup, with what to do.

Donor (the 3D View's sidebar, HST mod tab, and the export's options): one of HST's 14 characters. Picking one
reshapes Starter_Rig, and every mesh it skins, onto that character's proportions (tools/blender/hst_bodies.py), and the
export then writes that character as the mod.json's donor, params.base, ai_row and hand, so its moves fit. Another
rig is left as it is; only the mod.json is set.

Load donor's moves (the same tab): the Donor's own motions, read from the person's Hot Shots Tennis disc image (asked
for once, then kept in the add-on's preferences; nothing from it is ever put in the repo), as one action per motion
on Starter_Rig, named as the standard names them (re_gu, sh_f_t, …), the face on its shape keys
(tools/blender/hst_motions.py). Move plays one. On export, every move that differs from the disc's (and every take,
NAME.1, NAME.001) goes into the mod's motions.glb; the unchanged ones are left out and play as the donor's.
"""
import contextlib
import io
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile

import bpy
from bpy.props import EnumProperty, FloatProperty, StringProperty
from bpy_extras.io_utils import ExportHelper

bl_info = {
    "name": "HST mod (.zip)",
    "author": "opentennis-mods",
    "version": (1, 0, 0),
    "blender": (4, 2, 0),
    "location": "File > Export > HST mod (.zip)",
    "description": "Export the scene as a Hot Shots Tennis Rust character mod the game's Add mod takes",
    "category": "Import-Export",
}


def _makemod():
    """tools/makemod.py: the copy shipped in the add-on's zip (tools/ beside this file), else the repo's (../)."""
    here = os.path.dirname(os.path.abspath(__file__))
    for tools in (os.path.join(here, "tools"), os.path.dirname(here)):
        if os.path.isfile(os.path.join(tools, "makemod.py")):
            if tools not in sys.path:
                sys.path.insert(0, tools)
            import makemod
            return makemod
    raise ImportError("makemod.py isn't next to the add-on: install the zip that `makemod.py --addon-zip` builds")


def _bodies():
    """tools/blender/hst_bodies.py: the zip's copy, else the repo's (this file's folder)."""
    here = os.path.dirname(os.path.abspath(__file__))
    for d in (os.path.join(here, "tools", "blender"), here):
        if os.path.isfile(os.path.join(d, "hst_bodies.py")):
            if d not in sys.path:
                sys.path.insert(0, d)
            import hst_bodies
            return hst_bodies
    raise ImportError("hst_bodies.py isn't next to the add-on: install the zip that `makemod.py --addon-zip` builds")


def _motions():
    """tools/blender/hst_motions.py: the zip's copy, else the repo's (this file's folder)."""
    _bodies()  # puts tools/blender on the path
    import hst_motions
    return hst_motions


RIG = "Starter_Rig"  # the rig the Donor menu reshapes (the Starter example's)
DONOR = "hst_donor"  # the scene's Donor: unset until picked (or set by the Starter's make_blend.py)


def _donor_items():
    return [(str(i), name, f"Play with {name}'s motions, faces and stats, at {name}'s proportions", i)
            for i, name in enumerate(_bodies().NAMES)]


# the menu reads and writes the scene's own custom property (DONOR), not a property of the add-on's: the Starter's
# make_blend.py sets it with no add-on, and Blender 5 keeps an add-on's properties apart from custom ones
def _donor_get(scene):
    return int(scene.get(DONOR, 0))


def _donor_set(scene, value):
    scene[DONOR] = int(value)
    rig = scene.objects.get(RIG)
    if rig is not None and rig.type == "ARMATURE":
        _bodies().reshape(rig, int(value))


def donor_of(scene):
    """The scene's Donor (0-13), or None when none was picked."""
    v = scene.get(DONOR)
    return None if v is None else int(v)


def set_donor(folder, zpath, n):
    """Character n as donor, params.base, ai_row and hand in the made mod's mod.json: in its folder (when written)
    and in its zip."""
    names = _bodies().NAMES

    def fix(mod):
        p = mod.get("params") if isinstance(mod.get("params"), dict) else {}
        if (mod.get("donor"), p.get("base"), mod.get("ai_row"), mod.get("hand")) == (n, n, n, _bodies().hand(n)):
            return None  # already that character's (the Starter's own mod.json): kept word for word
        mod["donor"] = n
        mod["ai_row"] = n
        p = mod.get("params") if isinstance(mod.get("params"), dict) else {}
        mod["params"] = {**p, "base": n, "override": p.get("override", {})}
        mod["hand"] = _bodies().hand(n)
        mod["donor_why"] = (f"Donor {names[n]} (the Blender add-on): at {names[n]}'s proportions, so "
                            f"{names[n]}'s motions and faces fit")
        return (json.dumps(mod, indent=2, ensure_ascii=False) + "\n").encode("utf-8")

    with zipfile.ZipFile(zpath) as z:
        entries = [(i, z.read(i)) for i in z.infolist()]
    data = next((fix(json.loads(raw.decode("utf-8"))) for i, raw in entries if i.filename == "mod.json"), None)
    if data is None:
        return
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for info, raw in entries:
            z.writestr(info, data if info.filename == "mod.json" else raw)
    if folder:
        with open(os.path.join(folder, "mod.json"), "wb") as f:
            f.write(data)


class _Tee(io.StringIO):
    """Keeps what makemod says, and still prints it to Blender's console."""

    def write(self, s):
        sys.__stdout__.write(s)
        return super().write(s)


def _lines(said):
    """makemod's output -> [(kind, text)]: kind FAIL, WARN, NOTE, PROBLEM, DONE, ... or '' for a 'what to do' line."""
    out = []
    for line in said.splitlines():
        kind, text = line[:7].strip(), line[8:].strip()
        if kind not in KINDS or kind == "..." or not text:  # Blender's own log lines, progress
            continue
            continue
        out.append((kind, for_blender(text)))
    return out


# makemod's advice is worded for its terminal use; in Blender the same is done in the export's options
BLENDER_WORDS = [
    (re.compile(r"give --height ([\d.]+) \(metres from the floor to the hips\)"),
     r"set Hip height to \1 m in the export's options (metres from the floor to the hips)"),
    (re.compile(r"run this again with --mod"), "export again with it picked as mod.json in the export's options"),
    (re.compile(r"give another --out"), "pick another folder"),
    (re.compile(r"run this again"), "export again"),
    (re.compile(r"the FAIL lines above"), "the problems above"),
]


def _with_todo(said, want):
    """makemod's output -> its `want` (FAIL, WARN) lines, each with the 'what to do' lines under it."""
    out, last = [], None
    for kind, text in _lines(said):
        if kind == want or (kind == "" and last == want):
            out.append((kind, text))
        last = kind or last
    return out


def for_blender(text):
    """makemod's words for its command line -> what to do in Blender's export instead."""
    for pattern, words in BLENDER_WORDS:
        text = pattern.sub(words, text)
    return text


KINDS = ("", "OK", "WARN", "FAIL", "NOTE", "DONE")  # what makemod.say() prints; a Problem is taken as it is


class EXPORT_SCENE_OT_hst_mod(bpy.types.Operator, ExportHelper):
    """Export the scene as an HST character mod (.zip) the game's Mods > Add mod takes"""

    bl_idname = "export_scene.hst_mod"
    bl_label = "Export HST mod"
    bl_options = {"PRESET"}

    filename_ext = ".zip"
    filter_glob: StringProperty(default="*.zip", options={"HIDDEN"})
    mod_json: StringProperty(
        name="mod.json", subtype="FILE_PATH", default="",
        description="The mod.json to use. Empty: the one next to the .blend, else a default one is written")
    char_name: StringProperty(name="Name", default="", description="The character's name, as the game shows it")
    height: FloatProperty(
        name="Hip height", default=0.0, min=0.0, max=2.0, unit="LENGTH",
        description="Scale the character so its hips are this high (HST: 0.58 to 0.95 m). 0: keep its size")

    def draw(self, context):
        layout = self.layout
        for prop in ("mod_json", "char_name", "height"):
            layout.prop(self, prop)
        draw_donor(layout, context.scene)

    def execute(self, context):
        out = os.path.abspath(bpy.path.abspath(self.filepath))
        if not out.lower().endswith(".zip"):
            out += ".zip"
        mod_json = bpy.path.abspath(self.mod_json) if self.mod_json else ""
        if not mod_json and bpy.data.filepath:
            beside = os.path.join(os.path.dirname(bpy.data.filepath), "mod.json")
            mod_json = beside if os.path.isfile(beside) else ""
        said = _Tee()
        work = tempfile.mkdtemp(prefix="hst-mod-")
        try:
            makemod = _makemod()
            # the .glb is named after the chosen zip: a default mod.json takes its id and name from it
            src = os.path.join(work, os.path.splitext(os.path.basename(out))[0] + ".glb")
            if context.object and context.object.mode != "OBJECT":
                bpy.ops.object.mode_set(mode="OBJECT")
            with contextlib.redirect_stdout(said):
                makemod.export_open_blend(src)
                try:
                    # made in the scratch folder first: only the picked zip, and the mod's own folder, are written
                    folder, zpath = makemod.make([src], mod_json or None, os.path.join(work, "out"),
                                                 self.char_name or None, self.height or None)
                except makemod.Problem as p:
                    sys.__stdout__.write(f"PROBLEM {p.what}\n        what to do: {p.todo}\n")  # the console
                    return self._failed(context, said.getvalue(), p.what, p.todo)
            donor = donor_of(context.scene)
            if donor is not None:
                set_donor(folder, zpath, donor)
            shutil.copyfile(zpath, out)
            keep = os.path.join(os.path.dirname(out), os.path.basename(folder))
            mine = [os.path.dirname(os.path.abspath(p)) for p in (bpy.data.filepath, mod_json) if p]
            own = makemod.own_files(keep, mine)
            if own:  # never remove the modder's own files (their .blend, a painted texture)
                shown = ", ".join(own[:3]) + (f" and {len(own) - 3} more" if len(own) > 3 else "")
                self.report({"WARNING"}, f"The mod's folder wasn't written: {keep} is there already and holds your "
                                         f"own files ({shown}), so it is left as it is. The zip has everything.")
                keep = None
            else:
                shutil.rmtree(keep, ignore_errors=True)  # an earlier export of this mod: only files an export writes
                shutil.copytree(folder, keep)
        except Exception as e:  # noqa: BLE001  anything else still gets a plain message, not a traceback popup
            return self._failed(context, said.getvalue(), f"The mod couldn't be made ({type(e).__name__}: {e}).",
                                "Check File > Export > glTF 2.0 works for this scene, and report this with the "
                                ".blend if it does.")
        finally:
            shutil.rmtree(work, ignore_errors=True)
        # check's warnings, each with its "what to do": Blender lists WARNING reports in its own Report box (seen on
        # screen, F5), a row each
        for _kind, text in _with_todo(said.getvalue(), "WARN"):
            self.report({"WARNING"}, text)
        # the full paths first (Info editor, console), then a line short enough for the status bar, which cuts the
        # middle out of a long one (seen on screen, F5): the last report is the one the status bar shows
        self.report({"INFO"}, f"HST mod saved: {out}" + (f"; its folder, to edit its mod.json: {keep}" if keep else ""))
        self.report({"INFO"}, f"HST mod saved as {os.path.basename(out)}. In the game: Mods > Add mod, pick this file."
                              + (f" Its folder: {os.path.basename(keep)}, beside it." if keep else ""))
        return {"FINISHED"}

    def _failed(self, context, said, what, todo):
        global last_popup
        lines = _with_todo(said, "FAIL")
        what, todo = for_blender(what), for_blender(todo or "")
        lines += [("PROBLEM", what)] + ([("", f"what to do: {todo}")] if todo else [])
        warns = _with_todo(said, "WARN")
        # INFO, not ERROR or WARNING: when a cancelled operator has those, Blender opens its own "Report" box right
        # over this popup (seen on screen, F5). The popup is the error; the status bar keeps the headline.
        for kind, text in lines + warns:
            if kind in ("FAIL", "WARN"):
                self.report({"INFO"}, text)
        self.report({"INFO"}, "The HST mod wasn't made: " + what.splitlines()[0])
        last_popup = popup_rows(lines + warns)
        if not bpy.app.background:
            context.window_manager.popup_menu(draw_popup, title="The HST mod wasn't made", icon="ERROR")
        return {"CANCELLED"}


last_popup = []  # the rows of the last failure's popup: (text, icon)


def popup_rows(lines):
    """[(kind, text)] -> the popup's rows [(text, icon)]: one per line of text, the icon on its first."""
    rows = []
    for kind, text in lines:
        icon = {"FAIL": "CANCEL", "PROBLEM": "ERROR", "WARN": "INFO"}.get(kind, "BLANK1")
        for i, part in enumerate(text.splitlines()):
            rows.append((part, icon if i == 0 else "BLANK1"))
    return rows


def draw_popup(menu, _context):
    for text, icon in last_popup:
        menu.layout.label(text=text, icon=icon)


def menu_export(self, _context):
    self.layout.operator(EXPORT_SCENE_OT_hst_mod.bl_idname, text="HST mod (.zip)")


def draw_donor(layout, scene):
    layout.prop(scene, "hst_donor")
    rig = scene.objects.get(RIG)
    if rig:  # two lines: one of ~34 characters is all that reads whole in the sidebar and export window
        layout.label(text="Reshapes Starter_Rig to them,", icon="INFO")
        layout.label(text="and sets mod.json's donor", icon="BLANK1")
    else:
        layout.label(text="Sets mod.json's donor to them", icon="INFO")


ISO = "hst_iso"  # without the add-on's preferences (run from the repo): the disc image's path, on the scene


class HST_MOD_preferences(bpy.types.AddonPreferences):
    """Where the person's Hot Shots Tennis disc image is: asked once, by Load donor's moves"""

    bl_idname = __package__ or __name__
    iso: StringProperty(name="Hot Shots Tennis disc image", subtype="FILE_PATH", default="",
                        description="Your own Hot Shots Tennis (USA) .iso: the donor's moves are read from it")

    def draw(self, _context):
        self.layout.prop(self, "iso")


def _prefs():
    addon = bpy.context.preferences.addons.get(HST_MOD_preferences.bl_idname)
    return addon.preferences if addon is not None and addon.preferences is not None else None


def saved_iso(scene):
    p = _prefs()
    return (p.iso if p is not None else scene.get(ISO, "")) or ""


def save_iso(scene, path):
    p = _prefs()
    if p is not None:
        p.iso = path
        bpy.context.preferences.is_dirty = True  # kept with Blender's preferences
    else:
        scene[ISO] = path


class HST_OT_load_donor_motions(bpy.types.Operator):
    """Load the Donor's own moves from your Hot Shots Tennis disc image onto Starter_Rig, as actions you can play,
    change and keep. The disc image is asked for once"""

    bl_idname = "hst.load_donor_motions"
    bl_label = "Load donor's moves"
    bl_options = {"REGISTER", "UNDO"}

    filepath: StringProperty(subtype="FILE_PATH", default="", options={"HIDDEN", "SKIP_SAVE"})
    filter_glob: StringProperty(default="*.iso", options={"HIDDEN"})

    def invoke(self, context, _event):
        if self.filepath or os.path.isfile(bpy.path.abspath(saved_iso(context.scene))):
            return self.execute(context)
        context.window_manager.fileselect_add(self)  # once: the path is kept in the add-on's preferences
        return {"RUNNING_MODAL"}

    def execute(self, context):
        scene = context.scene
        iso = bpy.path.abspath(self.filepath or saved_iso(scene))
        rig = scene.objects.get(RIG)
        if rig is None or rig.type != "ARMATURE":
            self.report({"ERROR"}, f"No {RIG} in this scene: the moves load onto the Starter's rig. Open one of the "
                                   "Starter examples (examples/starter*/), or name your HST-boned armature " + RIG)
            return {"CANCELLED"}
        if not iso or not os.path.isfile(iso):
            self.report({"ERROR"}, "Pick your Hot Shots Tennis (USA) disc image (.iso) to load the moves from")
            return {"CANCELLED"}
        n = _donor_get(scene)
        hm = _motions()
        if context.object and context.object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
        try:
            loaded, kept = hm.load(rig, iso, n, scene)
        except hm.MotionsError as e:
            self.report({"ERROR"}, str(e))
            return {"CANCELLED"}
        save_iso(scene, iso)
        name = _bodies().NAMES[n]
        if kept:
            self.report({"WARNING"}, f"Kept your changed {', '.join(kept)}: delete an action to load the disc's again")
        self.report({"INFO"}, f"Loaded {len(loaded)} of {name}'s moves onto {RIG}: pick one under Move (HST mod "
                              "tab) or in the Action Editor. Changed ones go into the mod when you export.")
        return {"FINISHED"}


_move_items = []  # kept alive: Blender doesn't hold the strings a dynamic enum returns


def _moves(_self, _context):
    _move_items[:] = [(a.name, a.name, ("changed: goes into the mod" if a.get("hst_original") is None
                                        or _motions().fingerprint(a) != a["hst_original"] else "as on the disc"), i)
                      for i, (a, _e, _m) in enumerate(sorted(_motions().motion_actions(), key=lambda x: x[1]))]
    return _move_items or [("", "(none loaded)", "Load donor's moves first", 0)]


def _move_get(scene):
    rig = scene.objects.get(RIG)
    act = rig.animation_data.action if rig is not None and rig.animation_data else None
    return next((i for _n, _l, _d, i in _move_items if act is not None and _n == act.name), 0)


def _move_set(scene, value):
    rig = scene.objects.get(RIG)
    name = next((n for n, _l, _d, i in _move_items if i == value), None)
    act = bpy.data.actions.get(name or "")
    if rig is not None and act is not None:
        _motions().play(rig, act, scene)


def draw_motions(layout, scene):
    layout.operator(HST_OT_load_donor_motions.bl_idname, icon="ARMATURE_DATA")
    if any(True for _ in _motions().motion_actions()):
        layout.prop(scene, "hst_move")
        layout.label(text="Changed moves go into the mod's", icon="INFO")
        layout.label(text="motions.glb", icon="BLANK1")


class VIEW3D_PT_hst_mod(bpy.types.Panel):
    """The 3D View's sidebar tab: the Donor, and the donor's moves"""

    bl_label = "HST mod"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "HST mod"

    def draw(self, context):
        draw_donor(self.layout, context.scene)
        draw_motions(self.layout, context.scene)


CLASSES = (HST_MOD_preferences, HST_OT_load_donor_motions, EXPORT_SCENE_OT_hst_mod, VIEW3D_PT_hst_mod)


def register():
    bpy.types.Scene.hst_donor = EnumProperty(
        name="Donor", items=_donor_items(), get=_donor_get, set=_donor_set,
        description="The HST character this one plays as: their motions, faces and stats, at their proportions")
    bpy.types.Scene.hst_move = EnumProperty(
        name="Move", items=_moves, get=_move_get, set=_move_set,
        description="Play one of the donor's moves on Starter_Rig (and its face)")
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.TOPBAR_MT_file_export.append(menu_export)


def unregister():
    bpy.types.TOPBAR_MT_file_export.remove(menu_export)
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
    del bpy.types.Scene.hst_donor
    del bpy.types.Scene.hst_move


if __name__ == "__main__":
    register()
