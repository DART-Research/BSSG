#! python 3
"""Post-install spike test: exercises the COMPILED BSSG components after the
plugin has been installed and Rhino restarted.

    rhinocode script tests/test_spike_postinstall.py

Finds the compiled "Skeleton Presets" and "BSSG Solve" proxies in the BSSG
category, wires them (P preset, m=1, n=48, tau=0), solves, and compares
against a direct bssg.run reference. The components are solved BEFORE the
harness imports bssg, so their import must be satisfied by the library
embedded in the plugin -- this is the embed verification.

Writes tests/out/spike_postinstall_result.json.
"""
import json
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, "out")
os.makedirs(OUT_DIR, exist_ok=True)
RESULT = {}

import Grasshopper  # noqa: E402
from Grasshopper.Kernel import GH_Document  # noqa: E402
from Grasshopper.Kernel.Parameters import (  # noqa: E402
    Param_String, Param_Integer, Param_Number, Param_Boolean,
)
from Grasshopper.Kernel.Types import (  # noqa: E402
    GH_String, GH_Integer, GH_Number, GH_Boolean,
)

N, TAU = 48, 0.0


def value_param(cls, goo):
    p = cls()
    p.CreateAttributes()
    p.SetPersistentData(goo)
    return p


def messages(comp):
    out = {}
    for level in ("Error", "Warning", "Remark"):
        lv = getattr(Grasshopper.Kernel.GH_RuntimeMessageLevel, level)
        msgs = [str(m) for m in comp.RuntimeMessages(lv)]
        if msgs:
            out[level] = msgs
    return out


def in_param(comp, nick):
    return next(p for p in comp.Params.Input if p.NickName == nick)


def out_param(comp, nick):
    return next(p for p in comp.Params.Output if p.NickName == nick)


try:
    bssg_proxies = {}
    for p in Grasshopper.Instances.ComponentServer.ObjectProxies:
        try:
            if p.Desc.Category == "BSSG":
                bssg_proxies[p.Desc.Name] = p
        except Exception:
            continue
    RESULT["bssg_proxies"] = {
        name: {"subcategory": str(p.Desc.SubCategory),
               "guid": str(p.Guid)}
        for name, p in bssg_proxies.items()
    }
    if ("Skeleton Presets" not in bssg_proxies
            or "BSSG Solve" not in bssg_proxies):
        raise RuntimeError(
            "compiled BSSG components not found -- was the plugin installed "
            "and Rhino restarted?")

    # if the user already solved BSSG components this session, bssg is in
    # sys.modules -- its __file__ tells us which copy satisfied the import
    pre = sys.modules.get("bssg")
    RESULT["bssg_preimported_from"] = getattr(pre, "__file__", None)

    doc = GH_Document()
    doc.Enabled = True
    presets = bssg_proxies["Skeleton Presets"].CreateInstance()
    solve = bssg_proxies["BSSG Solve"].CreateInstance()
    for c in (presets, solve):
        c.CreateAttributes()
        doc.AddObject(c, False)

    feeds = [
        (presets, "T", value_param(Param_String, GH_String("P"))),
        (presets, "m", value_param(Param_Integer, GH_Integer(1))),
        (presets, "a", value_param(Param_Number, GH_Number(1.0))),
        (solve, "n", value_param(Param_Integer, GH_Integer(N))),
        (solve, "tau", value_param(Param_Number, GH_Number(TAU))),
        (solve, "normalized", value_param(Param_Boolean, GH_Boolean(False))),
    ]
    for comp, nick, prm in feeds:
        doc.AddObject(prm, False)
        in_param(comp, nick).AddSource(prm)
    for nick_out, nick_in in (("SA", "SA"), ("SB", "SB"), ("B", "D")):
        in_param(solve, nick_in).AddSource(out_param(presets, nick_out))

    doc.NewSolution(True)

    RESULT["presets_messages"] = messages(presets)
    RESULT["solve_messages"] = messages(solve)

    mesh = report_txt = None
    for prm in solve.Params.Output:
        vals = [getattr(g, "Value", g)
                for g in prm.VolatileData.AllData(True)]
        if prm.NickName == "M" and vals:
            mesh = vals[0]
        if prm.NickName == "R" and vals:
            report_txt = str(vals[0])

    RESULT["component"] = {
        "mesh_vertices": mesh.Vertices.Count if mesh else None,
        "mesh_faces": mesh.Faces.Count if mesh else None,
        "coord_sum": (sum(v.X + v.Y + v.Z for v in mesh.Vertices)
                      if mesh else None),
        "report_grid": (json.loads(report_txt)["grid"]
                        if report_txt else None),
    }

    # which bssg did the component actually import?
    mod = sys.modules.get("bssg")
    RESULT["bssg_module_file"] = getattr(mod, "__file__", None)

    # reference AFTER the component ran (so the embed satisfied the import)
    core_dir = os.path.abspath(os.path.join(
        HERE, "..", "..", "bssg"))
    if core_dir not in sys.path:
        sys.path.insert(0, core_dir)
    import bssg
    sa, sb, (lo, hi) = bssg.schwarz_p_graphs(m=1, a=1.0)
    verts, faces, report = bssg.run([lo] * 3, [hi] * 3, sa, sb, n=N, tau=TAU)
    RESULT["reference"] = {
        "mesh_vertices": int(len(verts)),
        "mesh_faces": int(len(faces)),
        "coord_sum": float(verts.sum()),
        "report_grid": json.loads(json.dumps(report["grid"])),
    }

    c, r = RESULT["component"], RESULT["reference"]
    RESULT["parity"] = {
        "vertices_equal": c["mesh_vertices"] == r["mesh_vertices"],
        "faces_equal": c["mesh_faces"] == r["mesh_faces"],
        "coord_sum_close": (
            c["coord_sum"] is not None
            and abs(c["coord_sum"] - r["coord_sum"])
            <= 1e-6 * max(1.0, abs(r["coord_sum"]))),
        "grid_equal": c["report_grid"] == r["report_grid"],
    }
    RESULT["pass"] = all(RESULT["parity"].values())
except Exception:
    RESULT["fatal"] = traceback.format_exc()

with open(os.path.join(OUT_DIR, "spike_postinstall_result.json"), "w") as fh:
    json.dump(RESULT, fh, indent=2, default=str)
