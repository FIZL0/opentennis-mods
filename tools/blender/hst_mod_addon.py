"""Blender add-on: File > Export > HST mod (.zip), a ready Hot Shots Tennis Rust character mod from the open scene.

Install the zip that `python3 tools/makemod.py --addon-zip hst_mod_addon.zip` builds (Edit > Preferences > Add-ons >
Install from Disk), tick it, then File > Export > HST mod (.zip). No terminal and no separate Python are needed: the
add-on runs tools/makemod.py's own code (it ships inside the zip) with Blender's Python.

The scene is exported to .glb with Blender's default glTF settings plus Custom Properties (spring hair), fitted onto
the HST skeleton (rerig) and checked (check.py), exactly as `makemod.py` does. Next to the chosen .zip the mod's
folder is written too (its mod.json can be edited and given back). A mod.json next to the .blend is used when there is
one. Problems show in Blender's status bar and in a popup, with what to do.

Base character (the 3D View's sidebar, HST mod tab, and the export's options): one of HST's 14 characters. Picking one
reshapes Starter_Rig, and every mesh it skins, onto that character's proportions (tools/blender/hst_bodies.py), and the
export then writes that character as the mod.json's donor, params.base, ai_row and hand, so its moves fit. Another
rig is left as it is; only the mod.json is set.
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


RIG = "Starter_Rig"  # the rig Base character reshapes (the Starter example's)
BASE = "hst_base_character"  # the scene's Base character: unset until picked (or set by the Starter's make_blend.py)


def _base_items():
    return [(str(i), name, f"Play with {name}'s motions, faces and stats, at {name}'s proportions", i)
            for i, name in enumerate(_bodies().NAMES)]


# the menu reads and writes the scene's own custom property (BASE), not a property of the add-on's: the Starter's
# make_blend.py sets it with no add-on, and Blender 5 keeps an add-on's properties apart from custom ones
def _base_get(scene):
    return int(scene.get(BASE, 0))


def _base_set(scene, value):
    scene[BASE] = int(value)
    rig = scene.objects.get(RIG)
    if rig is not None and rig.type == "ARMATURE":
        _bodies().reshape(rig, int(value))


def base_character(scene):
    """The scene's Base character (0-13), or None when none was picked."""
    v = scene.get(BASE)
    return None if v is None else int(v)


def set_base(folder, zpath, n):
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
        mod["donor_why"] = (f"Base character {names[n]} (the Blender add-on): at {names[n]}'s proportions, so "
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
        draw_base(layout, context.scene)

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
            base = base_character(context.scene)
            if base is not None:
                set_base(folder, zpath, base)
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


def draw_base(layout, scene):
    layout.prop(scene, "hst_base_character")
    rig = scene.objects.get(RIG)
    layout.label(text="Reshapes Starter_Rig to them, and sets mod.json" if rig else "Sets mod.json's donor to them",
                 icon="INFO")


class VIEW3D_PT_hst_mod(bpy.types.Panel):
    """The 3D View's sidebar tab: the Base character"""

    bl_label = "HST mod"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "HST mod"

    def draw(self, context):
        draw_base(self.layout, context.scene)


CLASSES = (EXPORT_SCENE_OT_hst_mod, VIEW3D_PT_hst_mod)


def register():
    bpy.types.Scene.hst_base_character = EnumProperty(
        name="Base character", items=_base_items(), get=_base_get, set=_base_set,
        description="The HST character this one plays as: their motions, faces and stats, at their proportions")
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.TOPBAR_MT_file_export.append(menu_export)


def unregister():
    bpy.types.TOPBAR_MT_file_export.remove(menu_export)
    for c in reversed(CLASSES):
        bpy.utils.unregister_class(c)
    del bpy.types.Scene.hst_base_character


if __name__ == "__main__":
    register()
