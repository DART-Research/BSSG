#! python 3
"""Author the BSSG components .gh programmatically. Runs INSIDE Rhino:

    rhinocode script builder/author_components_gh.py

For every implemented component in builder/spec.py: instantiate a
"Python 3 Script" component, set identity (name, nickname, description,
category/subcategory), icon override, input/output params (names, hints,
access), inject the component script (with the shared preamble spliced in),
and save the document to builder/out/bssg_components.gh.

Writes builder/out/author_result.json (rhinocode does not forward stdout).
"""
import json
import os
import re
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import spec  # noqa: E402

OUT_DIR = os.path.join(HERE, "out")
os.makedirs(OUT_DIR, exist_ok=True)
GH_PATH = os.path.join(OUT_DIR, "bssg_components.gh")
RESULT = {"components": [], "notes": {}}

import System  # noqa: E402
import Grasshopper  # noqa: E402
from Grasshopper.Kernel import GH_Document, GH_DocumentIO, GH_ParamAccess  # noqa: E402
from RhinoCodePluginGH.Components import Python3Component  # noqa: E402


def load_script(fname):
    """Component script with the shared preamble spliced in."""
    with open(os.path.join(spec.COMPONENTS_DIR, fname)) as fh:
        body = fh.read()
    with open(os.path.join(spec.COMPONENTS_DIR, "_preamble.py")) as fh:
        pre = fh.read()
    pre = "\n".join(
        ln for ln in pre.splitlines()
        if not ln.startswith("# Shared bssg-locator preamble")
        and not ln.startswith("# author_components_gh.py")
    )
    if "# --BSSG-PREAMBLE--" not in body:
        raise ValueError(f"{fname}: missing # --BSSG-PREAMBLE-- marker")
    return body.replace("# --BSSG-PREAMBLE--", pre)


def find_py3_proxy():
    for p in Grasshopper.Instances.ComponentServer.ObjectProxies:
        if p.Desc.Name == "Python 3 Script" and not p.Obsolete:
            return p
    raise RuntimeError("Python 3 Script proxy not found")


def hint_map(param):
    """Available type hints on a script param, keyed by lowercase name."""
    hints = {}
    for attr in ("TypeHints", "Hints", "AvailableHints"):
        coll = getattr(param, attr, None)
        if coll is None:
            continue
        try:
            for h in coll:
                name = getattr(h, "TypeName", None) or str(h)
                hints[str(name).lower()] = h
        except Exception:
            continue
        if hints:
            break
    return hints


HINT_ALIASES = {
    "str": ("str", "string", "text"),
    "int": ("int", "integer"),
    "float": ("float", "double", "number"),
    "bool": ("bool", "boolean"),
    "brep": ("brep",),
    "curve": ("curve",),
    "mesh": ("mesh",),
}


def apply_hint(param, hint_name, notes):
    if hint_name is None:
        return None
    hints = hint_map(param)
    if not hints:
        notes.setdefault("hint_api", "no hint collection found on param")
        return None
    notes.setdefault("hints_available", sorted(hints.keys()))
    aliases = HINT_ALIASES.get(hint_name, (hint_name,))
    # exact name first, then prefix -- never bare substring ("int" would
    # otherwise match the "no type hint" entry
    for match in (lambda k, a: k == a, lambda k, a: k.startswith(a)):
        for alias in aliases:
            for key, h in hints.items():
                if match(key, alias):
                    for setter in ("Hint", "TypeHint"):
                        try:
                            setattr(param, setter, h)
                            return f"{setter}<-{key}"
                        except Exception:
                            continue
    return None


def configure_params(comp, cspec, notes):
    """Rename/add/remove script params to match the spec."""
    from RhinoCodePluginGH.Parameters import ScriptVariableParam

    params = comp.Params

    def new_param(_t=None):
        return ScriptVariableParam()

    def long_name(nick, desc):
        """Tooltip title carrying the FULL description: the script param's
        Description property is recomputed from the type hint on reload
        (not serialized), so Name is the only reliable hover channel."""
        text = desc.strip().rstrip(".")
        return (text[0].upper() + text[1:]) if text else nick

    # --- inputs. Order matters: assigning a type hint RESETS the param's
    # Name/Description to the hint's own text, so the hint goes first and
    # the human-facing metadata is stamped afterwards.
    want_in = cspec["inputs"]
    while params.Input.Count > len(want_in):
        params.UnregisterInputParameter(params.Input[params.Input.Count - 1])
    while params.Input.Count < len(want_in):
        params.RegisterInputParam(new_param())
    for i, (nick, hint, access, desc) in enumerate(want_in):
        p = params.Input[i]
        applied = apply_hint(p, hint, notes)
        notes.setdefault("hints_applied", []).append(f"{nick}:{applied}")
        p.Name = long_name(nick, desc)
        p.NickName = nick
        p.Description = desc
        p.Access = GH_ParamAccess.list if access == "list" else GH_ParamAccess.item
        p.Optional = True

    # --- outputs: keep a console 'out' param only if the component class
    # insists on one at index 0; spec outputs follow.
    has_console = (params.Output.Count > 0
                   and params.Output[0].NickName in ("out", "stdout"))
    keep = 1 if has_console else 0
    want_out = cspec["outputs"]
    while params.Output.Count > keep + len(want_out):
        params.UnregisterOutputParameter(
            params.Output[params.Output.Count - 1])
    while params.Output.Count < keep + len(want_out):
        params.RegisterOutputParam(new_param())
    for i, (nick, desc) in enumerate(want_out):
        p = params.Output[keep + i]
        p.Name = long_name(nick, desc)
        p.NickName = nick
        p.Description = desc
    notes["console_out_kept"] = bool(has_console)

    try:
        comp.VariableParameterMaintenance()
    except Exception:
        pass
    params.OnParametersChanged()


def author():
    doc = GH_Document()
    x0, y0, dx, dy = 100.0, 100.0, 340.0, 300.0

    for idx, cspec in enumerate(spec.spike_components()):
        entry = {"key": cspec["key"], "name": cspec["name"]}
        notes = {}
        # The Create factory writes title + icon into the component's script
        # data, which is what the plugin builder extracts from the .gh --
        # SetIconOverride / comp.Name do NOT reach the build. The title
        # follows the last rename, so pass the nickname; the publish step
        # stamps the full name (ed.Title) at the project layer.
        icon_path = os.path.join(spec.ICON_DIR, cspec["icon"])
        icon_bmp = System.Drawing.Bitmap(icon_path)
        comp = Python3Component.Create(
            cspec["nickname"], load_script(cspec["script"]), icon_bmp, True)
        comp.CreateAttributes()
        comp.Attributes.Pivot = System.Drawing.PointF(
            x0 + (idx % 4) * dx, y0 + (idx // 4) * dy)
        doc.AddObject(comp, False)

        # safe: identical to the Create title, so the title does not move;
        # gives the .gh components stable nicknames for the test harness
        comp.NickName = cspec["nickname"]
        comp.Description = cspec["description"]
        try:
            comp.Category = spec.CATEGORY
            comp.SubCategory = cspec["tab"]
            entry["category_set"] = True
        except Exception as exc:
            entry["category_set"] = f"{type(exc).__name__}: {exc}"

        try:
            configure_params(comp, cspec, notes)
            entry["params"] = {
                "inputs": [p.NickName for p in comp.Params.Input],
                "outputs": [p.NickName for p in comp.Params.Output],
            }
        except Exception:
            entry["params_error"] = traceback.format_exc()

        entry["notes"] = notes
        RESULT["components"].append(entry)

    saved = GH_DocumentIO(doc).SaveQuiet(GH_PATH)
    RESULT["saved"] = bool(saved)
    RESULT["gh_path"] = GH_PATH


try:
    author()
except Exception:
    RESULT["fatal"] = traceback.format_exc()

with open(os.path.join(OUT_DIR, "author_result.json"), "w") as fh:
    json.dump(RESULT, fh, indent=2, default=str)
