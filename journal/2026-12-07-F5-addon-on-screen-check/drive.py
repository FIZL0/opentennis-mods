"""Run inside a windowed Blender: install the add-on from the zip, open the scene, then step through the export.
argv after --: addon_zip out_zip mode(good|giant) shots_dir
Each step writes a marker file the outside waits on before it screenshots / types.
"""
import os
import sys

import bpy

addon_zip, out_zip, mode, marks = sys.argv[sys.argv.index("--") + 1:]


def mark(name):
    open(os.path.join(marks, name), "w").close()
    print("MARK", name, flush=True)


def win_ctx():
    win = bpy.context.window_manager.windows[0]
    area = max(win.screen.areas, key=lambda a: a.width * a.height)
    return dict(window=win, screen=win.screen, area=area, region=[r for r in area.regions if r.type == "WINDOW"][0])


def step_install():
    bpy.ops.preferences.addon_install(filepath=addon_zip)
    bpy.ops.preferences.addon_enable(module="hst_mod_addon")
    import hst_mod_addon
    print("ADDON FROM", hst_mod_addon.__file__, flush=True)
    if mode == "giant":  # three times too tall: check.py FAILs its hip height
        for o in bpy.data.objects:
            if o.parent is None:
                o.scale = [3 * s for s in o.scale]
    if mode == "nofaces":  # no face shape keys: check.py WARNs (the face stays still), nothing FAILs
        for o in bpy.data.objects:
            if o.type == "MESH" and o.data.shape_keys:
                o.shape_key_clear()
    bpy.app.timers.register(step_menu, first_interval=2.0)


def step_menu():
    with bpy.context.temp_override(**win_ctx()):
        bpy.ops.wm.call_menu(name="TOPBAR_MT_file_export")
    mark("menu")
    bpy.app.timers.register(step_browser, first_interval=4.0)


def step_browser():
    with bpy.context.temp_override(**win_ctx()):
        bpy.ops.export_scene.hst_mod("INVOKE_DEFAULT", filepath=out_zip)
    mark("browser")  # the outside screenshots the file browser, then writes "go"
    bpy.app.timers.register(step_export, first_interval=0.5)
    return None


def step_export():
    if not os.path.exists(os.path.join(marks, "go")):
        return 0.5
    main = bpy.context.window_manager.windows[0]
    # where the browser's Export button sits: a person's click leaves the pointer there (the popup opens at it)
    main.cursor_warp(int(main.width * 0.69), int(main.height * 0.29))
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            if area.type == "FILE_BROWSER":
                region = [r for r in area.regions if r.type == "WINDOW"][0]
                with bpy.context.temp_override(window=win, area=area, region=region):
                    bpy.ops.file.execute()  # the browser's "Export HST mod" button
                mark("exported")
                return None
    print("NO FILE BROWSER", flush=True)
    return None


bpy.app.timers.register(step_install, first_interval=3.0)
