#! python 3
"""Publish step: authored .gh -> bssg.rhproj with per-component metadata.

Runs INSIDE Rhino (rhinocode script). Loads builder/out/bssg_components.gh,
wraps it as a component source, pulls each script component out as an
editable project code, stamps the frozen spec metadata on it (Title ->
compiled component name, SubCategory -> ribbon panel, description,
exposure), adds each to a fresh BSSG project at the Components/ path, adds
the bssg core package as an embedded python library, and stores
builder/out/bssg.rhproj.

Writes builder/out/publish_result.json.
"""
import json
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import spec  # noqa: E402

OUT_DIR = os.path.join(HERE, "out")
GH_PATH = os.path.join(OUT_DIR, "bssg_components.gh")
RHPROJ_PATH = os.path.join(OUT_DIR, "bssg.rhproj")
VERSION = "0.1.0"
RESULT = {"components": []}

import System  # noqa: E402
from System.Reflection import BindingFlags  # noqa: E402
from Rhino.Runtime.Code import RhinoCode  # noqa: E402
from RhinoCodePlatform.Rhino3D.Projects import (  # noqa: E402
    Rhino3DComponentSourceEditable,
)

ALL = (BindingFlags.Public | BindingFlags.NonPublic |
       BindingFlags.Instance | BindingFlags.Static)


def components_path(proj):
    return proj.GetType().GetProperty("ComponentsPath", ALL).GetValue(proj)


def add_at_path(proj, path, code):
    for m in proj.GetType().GetMethods(ALL):
        if m.Name == "Add":
            names = [p.ParameterType.Name for p in m.GetParameters()]
            if names == ["Rhino3DProjectPath", "Rhino3DProjectCode"]:
                return m.Invoke(
                    proj, System.Array[System.Object]([path, code]))
    raise RuntimeError("Add(Rhino3DProjectPath, Rhino3DProjectCode) not found")


def main():
    code = RhinoCode.CreateCode(System.Uri(GH_PATH))
    code.Load()
    srced = Rhino3DComponentSourceEditable(code)
    editables = list(srced.GetEditableComponents())

    by_nick = {c["nickname"]: c for c in spec.spike_components()}
    server = None
    for s in RhinoCode.ProjectServers:
        server = s
    proj = server.CreateProject()
    proj.Identity.Name = "BSSG"
    # identity version stays at the default (0.1); ProjectVersion forbids a
    # zero patch so 0.1.0 cannot be expressed -- final versioning in Phase 3
    try:
        proj.Identity.Description = (
            "Bisector Surfaces from Skeletal Graphs: curve-guided design of "
            "volumetric labyrinth partitions.")
    except Exception:
        RESULT["identity_description"] = "not settable"

    # Add re-wraps the code into the project's OWN editable source (the
    # object we pass in is discarded), so metadata must be stamped on the
    # source the project returns, not on a pre-built one. Authoring created
    # each component with title == spec nickname, so match on Title here.
    from Rhino.Runtime.Code.Display import Bitmap as RCBitmap
    from RhinoCodePlatform.GH.Display import ScriptImageSet, RenderedSet

    cpath = components_path(proj)
    added = add_at_path(proj, cpath, srced)
    RESULT["added_type"] = type(added).__name__
    for ed in added.GetEditableComponents():
        cspec = by_nick.get(str(ed.Title))
        entry = {"matched_on_title": str(ed.Title)}
        if cspec is not None:
            ed.Title = cspec["name"]
            ed.Nickname = cspec["nickname"]
            ed.Description = cspec["description"]
            ed.SubCategory = cspec["tab"]
            # icon: the source editable's Write only renders icons whose
            # Light image IS an Svg (isinst check -> TryRenderSvg ->
            # RenderedSet). Assign the identity SVG; bitmaps are silently
            # ignored. Fresh ScriptImageSet per component: the default is a
            # shared singleton and mutation bleeds across components.
            try:
                from Rhino.Runtime.Code.Display import Svg
                svg_name = cspec["icon"].replace("_24.png", ".svg")
                with open(os.path.join(spec.ICON_DIR, svg_name)) as fh:
                    svg = Svg(fh.read())
                with open(os.path.join(spec.ICON_DIR, cspec["icon"]),
                          "rb") as fh:
                    png = System.Array[System.Byte](fh.read())
                rc = RCBitmap(png, 24, 24)
                imgset_t = None
                for asm in System.AppDomain.CurrentDomain.GetAssemblies():
                    t = asm.GetType("Rhino.Runtime.Code.Display.ImageSet")
                    if t is not None:
                        imgset_t = t
                inner = System.Activator.CreateInstance(imgset_t, True)
                fresh = ScriptImageSet(inner, RenderedSet(rc, rc))
                fresh.Light = svg
                fresh.Dark = svg
                ed.Image = fresh
                entry["icon"] = (f"svg light set "
                                 f"(HasImage={ed.Image.HasImage})")
            except Exception as exc:
                entry["icon"] = f"failed: {type(exc).__name__}: {str(exc)[:100]}"
            try:
                ed.OnEdited()
            except Exception:
                entry["on_edited"] = "failed"
        entry.update({"title": str(ed.Title),
                      "nickname": str(ed.Nickname),
                      "subcategory": str(ed.SubCategory),
                      "id": str(ed.Id)})
        RESULT["components"].append(entry)

    # project + Grasshopper category icon from the BSSG identity mark. Same
    # rule as component icons: the project editable's Write only renders
    # SVG images (isinst Svg -> TryRenderSvg), so assign the mark SVGs.
    try:
        from Rhino.Runtime.Code.Display import Svg
        logo_dir = os.path.join(spec.WORKSPACE, "papers", "3_ijac_tool",
                                "identity", "logo")
        with open(os.path.join(logo_dir, "bssg_mark.svg")) as fh:
            mark_light = Svg(fh.read())
        with open(os.path.join(logo_dir, "bssg_mark_dark.svg")) as fh:
            mark_dark = Svg(fh.read())
        img = proj.Identity.Image
        img.Light = mark_light
        img.Dark = mark_dark
        RESULT["identity_icon"] = f"svg set (HasImage={img.HasImage})"
    except Exception:
        RESULT["identity_icon"] = traceback.format_exc()

    py3 = None
    for lang in RhinoCode.Languages:
        if "pythonnet" in str(lang.Id):
            py3 = lang
    bssg_pkg = os.path.abspath(os.path.join(spec.BSSG_CORE_DIR, "bssg"))
    lib = py3.CreateLibrary(System.Uri(bssg_pkg))
    RESULT["library_added"] = bool(proj.Libraries.Add(lib))

    RESULT["n_component_scripts"] = len(list(proj.GetComponentScripts()))
    storage = RhinoCode.StorageSites.CreateStorage(System.Uri(RHPROJ_PATH))
    RESULT["stored"] = bool(proj.TryStore(storage))
    RESULT["rhproj"] = RHPROJ_PATH

    # in-process build: the ONLY path on which the live Rendered icon sets
    # reach the generator (a CLI `rhinocode project build` re-reads the
    # stored .rhproj, where Rendered does not survive)
    try:
        host = proj.Host
        RESULT["host"] = str(host)
        target = None
        for t in proj.BuildTargets:
            s = str(t)
            if "8.*" in s and "macOS" not in s:
                target = t
                break
        RESULT["build_target"] = str(target)
        try:
            proj.Build(host, target, None)
            RESULT["built"] = True
        except Exception:
            from System import Progress
            progress = Progress[System.Object]()
            proj.Build(host, target, progress)
            RESULT["built"] = "with progress object"
    except Exception:
        RESULT["build_error"] = traceback.format_exc()


try:
    main()
except Exception:
    RESULT["fatal"] = traceback.format_exc()

with open(os.path.join(OUT_DIR, "publish_result.json"), "w") as fh:
    json.dump(RESULT, fh, indent=2, default=str)
