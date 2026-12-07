"""Blender add-on: File > Export > HST mod (.zip), a ready Hot Shots Tennis Rust character mod from the open scene.

Install the zip that `python3 tools/makemod.py --addon-zip hst_mod_addon.zip` builds (Edit > Preferences > Add-ons >
Install from Disk), tick it, then File > Export > HST mod (.zip). No terminal and no separate Python are needed: the
add-on runs tools/makemod.py's own code (it ships inside the zip) with Blender's Python.

The scene is exported to .glb with Blender's default glTF settings plus Custom Properties (spring hair), fitted onto
the HST skeleton (rerig) and checked (check.py), exactly as `makemod.py` does. Next to the chosen .zip the mod's
folder is written too (its mod.json can be edited and given back). A mod.json next to the .blend is used when there is
one. Problems show in Blender's status bar and in a popup, with what to do.
"""
import contextlib
import io
import os
import shutil
import sys
import tempfile

import bpy
from bpy.props import FloatProperty, StringProperty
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
        if kind == "..." or not text:
            continue
        out.append((kind, text))
    return out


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
                    folder, zpath = makemod.make([src], mod_json or None, os.path.dirname(out),
                                                 self.char_name or None, self.height or None)
                except makemod.Problem as p:
                    makemod.say("PROBLEM", p.what)
                    if p.todo:
                        makemod.say("", f"what to do: {p.todo}")
                    return self._failed(context, said.getvalue())
        except Exception as e:  # noqa: BLE001  anything else still gets a plain message, not a traceback popup
            said.write(f"PROBLEM The mod couldn't be made ({type(e).__name__}: {e}).\n"
                       f"        what to do: check File > Export > glTF 2.0 works for this scene, and report this "
                       f"with the .blend if it does.\n")
            return self._failed(context, said.getvalue())
        finally:
            shutil.rmtree(work, ignore_errors=True)
        if os.path.abspath(zpath) != out:
            os.replace(zpath, out)
        for kind, text in _lines(said.getvalue()):
            if kind == "WARN":
                self.report({"WARNING"}, text)
        self.report({"INFO"}, f"HST mod saved: {out} (in the game: Mods > Add mod, pick this file). "
                              f"Its folder: {folder}")
        return {"FINISHED"}

    def _failed(self, context, said):
        global last_popup
        lines =[(k, t) for k, t in _lines(said) if k in ("FAIL", "PROBLEM", "")]
        warns = [(k, t) for k, t in _lines(said) if k == "WARN"]
        head = next((t for k, t in lines if k == "PROBLEM"), "The mod couldn't be made.")
        for kind, text in lines + warns:
            if kind in ("FAIL", "WARN"):
                self.report({"ERROR" if kind == "FAIL" else "WARNING"}, text)
        self.report({"ERROR"}, head.splitlines()[0])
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


def register():
    bpy.utils.register_class(EXPORT_SCENE_OT_hst_mod)
    bpy.types.TOPBAR_MT_file_export.append(menu_export)


def unregister():
    bpy.types.TOPBAR_MT_file_export.remove(menu_export)
    bpy.utils.unregister_class(EXPORT_SCENE_OT_hst_mod)


if __name__ == "__main__":
    register()
