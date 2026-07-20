#! python 3
"""Pre-compile spike parity test. Runs INSIDE Rhino:

    rhinocode script tests/test_spike_precompile.py

Opens builder/out/bssg_components.gh, wires Skeleton Presets -> BSSG Solve
(P preset, m=1, n=48, tau=0), solves, and compares the component outputs
against a direct bssg.run reference in the same interpreter.

Writes tests/out/spike_precompile_result.json.
"""
import json
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDER = os.path.join(os.path.dirname(HERE), "builder")
for p in (BUILDER,):
    if p not in sys.path:
        sys.path.insert(0, p)
import spec  # noqa: E402

OUT_DIR = os.path.join(HERE, "out")
os.makedirs(OUT_DIR, exist_ok=True)
RESULT = {}

# components resolve bssg through the preamble's $BSSG_LIB fallback
os.environ["BSSG_LIB"] = os.path.abspath(spec.BSSG_CORE_DIR)
if os.environ["BSSG_LIB"] not in sys.path:
    sys.path.insert(0, os.environ["BSSG_LIB"])

import Grasshopper  # noqa: E402
from Grasshopper.Kernel import GH_DocumentIO  # noqa: E402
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


def outputs_of(comp):
    d = {}
    for prm in comp.Params.Output:
        vals = []
        for goo in prm.VolatileData.AllData(True):
            vals.append(getattr(goo, "Value", goo))
        d[prm.NickName] = vals
    return d


try:
    gh_path = os.path.join(BUILDER, "out", "bssg_components.gh")
    io = GH_DocumentIO()
    if not io.Open(gh_path):
        raise RuntimeError(f"cannot open {gh_path}")
    doc = io.Document
    doc.Enabled = True

    by_name = {o.Name: o for o in doc.Objects}
    presets = by_name["Skeleton Presets"]
    solve = by_name["BSSG Solve"]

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
        target = next(p for p in comp.Params.Input if p.NickName == nick)
        target.AddSource(prm)

    def out_param(comp, nick):
        return next(p for p in comp.Params.Output if p.NickName == nick)

    for nick_out, nick_in in (("SA", "SA"), ("SB", "SB"), ("B", "D")):
        next(p for p in solve.Params.Input
             if p.NickName == nick_in).AddSource(out_param(presets, nick_out))

    doc.NewSolution(True)

    RESULT["presets_messages"] = messages(presets)
    RESULT["solve_messages"] = messages(solve)

    sol_out = outputs_of(solve)
    mesh = sol_out["M"][0] if sol_out.get("M") else None
    report_txt = sol_out["R"][0] if sol_out.get("R") else None
    RESULT["component"] = {
        "mesh_vertices": mesh.Vertices.Count if mesh else None,
        "mesh_faces": mesh.Faces.Count if mesh else None,
        "coord_sum": (sum(v.X + v.Y + v.Z for v in mesh.Vertices)
                      if mesh else None),
        "report_grid": (json.loads(report_txt)["grid"]
                        if report_txt else None),
    }

    # --- reference: pure core, same interpreter, same inputs
    import bssg
    sa, sb, (lo, hi) = bssg.schwarz_p_graphs(m=1, a=1.0)
    verts, faces, report = bssg.run([lo] * 3, [hi] * 3, sa, sb, n=N, tau=TAU)
    RESULT["reference"] = {
        "mesh_vertices": int(len(verts)),
        "mesh_faces": int(len(faces)),
        "coord_sum": float(verts.sum()),
        # json-roundtrip so tuples become lists, matching the parsed report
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

with open(os.path.join(OUT_DIR, "spike_precompile_result.json"), "w") as fh:
    json.dump(RESULT, fh, indent=2, default=str)
