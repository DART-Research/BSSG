#! python 3
"""Full pre-compile parity harness for all 14 BSSG components. Runs INSIDE
Rhino on the authored builder/out/bssg_components.gh:

    rhinocode script tests/test_full_precompile.py

Wires the explicit chain (Presets -> Domain -> Field -> Extract), the Solve
wrapper, Diagnostics, Labyrinth Solids, Interpolate, Skeleton Set (parallel
lines), Curvature, Deviation Map, Compare, Report, and Export, then checks
every output against the pure bssg core in the same interpreter.

Writes tests/out/full_precompile_result.json.
"""
import json
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
BUILDER = os.path.join(os.path.dirname(HERE), "builder")
if BUILDER not in sys.path:
    sys.path.insert(0, BUILDER)
import spec  # noqa: E402

OUT_DIR = os.path.join(HERE, "out")
os.makedirs(OUT_DIR, exist_ok=True)
RESULT = {"checks": {}}

os.environ["BSSG_LIB"] = os.path.abspath(spec.BSSG_CORE_DIR)
if os.environ["BSSG_LIB"] not in sys.path:
    sys.path.insert(0, os.environ["BSSG_LIB"])

import Rhino.Geometry as rg  # noqa: E402
import Grasshopper  # noqa: E402
from Grasshopper.Kernel import GH_DocumentIO  # noqa: E402
from Grasshopper.Kernel.Parameters import (  # noqa: E402
    Param_String, Param_Integer, Param_Number, Param_Boolean, Param_Curve,
    Param_Brep,
)
from Grasshopper.Kernel.Types import (  # noqa: E402
    GH_String, GH_Integer, GH_Number, GH_Boolean, GH_Curve, GH_Brep,
)

N, TAU = 32, 0.0


def check(name, ok, detail=""):
    RESULT["checks"][name] = {"pass": bool(ok), "detail": str(detail)[:300]}


def value_param(cls, goos):
    p = cls()
    p.CreateAttributes()
    if not isinstance(goos, (list, tuple)):
        goos = [goos]
    for g in goos:
        p.PersistentData.Append(g)
    return p


def feed(doc, comp, nick, prm):
    doc.AddObject(prm, False)
    next(p for p in comp.Params.Input if p.NickName == nick).AddSource(prm)


def wire(src_comp, nick_out, dst_comp, nick_in):
    next(p for p in dst_comp.Params.Input
         if p.NickName == nick_in).AddSource(
        next(p for p in src_comp.Params.Output if p.NickName == nick_out))


def outputs(comp):
    d = {}
    for prm in comp.Params.Output:
        d[prm.NickName] = [getattr(g, "Value", g)
                           for g in prm.VolatileData.AllData(True)]
    return d


def errors(comp):
    return [str(m) for m in comp.RuntimeMessages(
        Grasshopper.Kernel.GH_RuntimeMessageLevel.Error)]


def close(a, b, rel=1e-6):
    return abs(a - b) <= rel * max(1.0, abs(a), abs(b))


try:
    gh_path = os.path.join(BUILDER, "out", "bssg_components.gh")
    io = GH_DocumentIO()
    if not io.Open(gh_path):
        raise RuntimeError(f"cannot open {gh_path}")
    doc = io.Document
    doc.Enabled = True

    comps = {str(o.NickName): o for o in doc.Objects}
    RESULT["nicknames"] = sorted(comps.keys())
    need = ["Domain", "Skeletons", "Presets", "Interp", "Field", "Extract",
            "Solve", "Diag", "Labyrinth", "Curv", "Deviation", "Compare",
            "Report", "Export"]
    missing = [nk for nk in need if nk not in comps]
    if missing:
        raise RuntimeError(f"authored doc is missing components: {missing}")

    # ------------------------------------------------------------- wiring
    presets, domain = comps["Presets"], comps["Domain"]
    field, extract = comps["Field"], comps["Extract"]
    solve, diag = comps["Solve"], comps["Diag"]
    laby, interp = comps["Labyrinth"], comps["Interp"]
    curv, dev = comps["Curv"], comps["Deviation"]
    compare, report_c, export_c = comps["Compare"], comps["Report"], comps["Export"]
    skel = comps["Skeletons"]

    feed(doc, presets, "T", value_param(Param_String, GH_String("P")))
    feed(doc, presets, "m", value_param(Param_Integer, GH_Integer(1)))
    feed(doc, presets, "a", value_param(Param_Number, GH_Number(1.0)))

    wire(presets, "B", domain, "B")
    feed(doc, domain, "n", value_param(Param_Integer, GH_Integer(N)))

    wire(domain, "D", field, "D")
    wire(presets, "SA", field, "SA")
    wire(presets, "SB", field, "SB")
    feed(doc, field, "normalized", value_param(Param_Boolean, GH_Boolean(False)))

    wire(field, "F", extract, "F")
    feed(doc, extract, "tau", value_param(Param_Number, GH_Number(TAU)))

    wire(presets, "B", solve, "D")
    wire(presets, "SA", solve, "SA")
    wire(presets, "SB", solve, "SB")
    feed(doc, solve, "n", value_param(Param_Integer, GH_Integer(N)))
    feed(doc, solve, "tau", value_param(Param_Number, GH_Number(TAU)))
    feed(doc, solve, "normalized", value_param(Param_Boolean, GH_Boolean(False)))

    wire(extract, "M", diag, "M")

    wire(field, "F", laby, "F")
    feed(doc, laby, "side", value_param(Param_String, GH_String("A")))

    wire(presets, "SA", interp, "S0")
    wire(presets, "SA", interp, "S1")
    feed(doc, interp, "t", value_param(Param_Number, GH_Number(0.5)))

    wire(extract, "M", curv, "M")
    feed(doc, curv, "k", value_param(Param_Integer, GH_Integer(2)))

    wire(extract, "M", dev, "M")
    wire(curv, "K1", dev, "K1")
    wire(curv, "K2", dev, "K2")
    feed(doc, dev, "cap", value_param(Param_Number, GH_Number(0.5)))

    wire(extract, "M", compare, "M")
    wire(extract, "M", compare, "Ref")
    feed(doc, compare, "s", value_param(Param_Integer, GH_Integer(5000)))

    wire(extract, "R", report_c, "R")
    wire(compare, "R", report_c, "R")

    export_base = os.path.join(OUT_DIR, "export_test", "p_cell")
    wire(extract, "M", export_c, "M")
    wire(extract, "R", export_c, "R")
    feed(doc, export_c, "P", value_param(Param_String, GH_String(export_base)))
    feed(doc, export_c, "go", value_param(Param_Boolean, GH_Boolean(True)))

    # Skeleton Set: two curves become a two-curve family
    line_a = rg.LineCurve(rg.Point3d(0.25, 0, 0.5), rg.Point3d(0.25, 1, 0.5))
    line_b = rg.LineCurve(rg.Point3d(0.75, 0, 0.5), rg.Point3d(0.75, 1, 0.5))
    feed(doc, skel, "C", value_param(Param_Curve,
                                     [GH_Curve(line_a), GH_Curve(line_b)]))
    feed(doc, skel, "L", value_param(Param_String, GH_String("A")))

    doc.NewSolution(True)

    # ------------------------------------------------------------ errors
    for nick in need:
        errs = errors(comps[nick])
        check(f"no_errors:{nick}", not errs, "; ".join(errs))

    # ------------------------------------------------- reference (core)
    import numpy as np
    import bssg
    sa, sb, (lo, hi) = bssg.schwarz_p_graphs(m=1, a=1.0)
    ref_grid = bssg.Domain([lo] * 3, [hi] * 3).grid(N)
    ref_field = bssg.evaluate_bisector(ref_grid, sa, sb)
    rv, rf = bssg.marching_cubes(ref_field, ref_grid, tau=TAU)
    ref_diag = bssg.diagnose_mesh(rv, rf)

    # ------------------------------------------------------ chain parity
    ex = outputs(extract)
    mesh = ex["M"][0] if ex.get("M") else None
    check("extract_mesh", mesh is not None and
          mesh.Vertices.Count == len(rv) and mesh.Faces.Count == len(rf),
          f"gh {mesh.Vertices.Count if mesh else None}/"
          f"{mesh.Faces.Count if mesh else None} vs core {len(rv)}/{len(rf)}")
    if mesh is not None:
        coord = sum(v.X + v.Y + v.Z for v in mesh.Vertices)
        check("extract_coords", close(coord, float(rv.sum())),
              f"{coord} vs {float(rv.sum())}")

    so = outputs(solve)
    smesh = so["M"][0] if so.get("M") else None
    check("solve_equals_chain", smesh is not None and mesh is not None and
          smesh.Vertices.Count == mesh.Vertices.Count and
          smesh.Faces.Count == mesh.Faces.Count)

    dg = outputs(diag)
    check("diagnostics", dg.get("N") == [ref_diag["n_components"]] and
          [int(x) for x in dg.get("G", [])] ==
          [int(c["genus"]) for c in ref_diag["components"]],
          f"N {dg.get('N')} G {dg.get('G')} vs core "
          f"{ref_diag['n_components']}")

    lb = outputs(laby)
    lmesh = lb["M"][0] if lb.get("M") else None
    if lmesh is not None:
        lverts = [(p.X, p.Y, p.Z) for p in lmesh.Vertices]
        lfaces = [(f.A, f.B, f.C) for f in lmesh.Faces]
        ldiag = bssg.diagnose_mesh(lverts, lfaces)
        check("labyrinth_watertight", ldiag["watertight"],
              f"components {ldiag['n_components']}")
    else:
        check("labyrinth_watertight", False, "no mesh")

    it = outputs(interp)
    sint = it["S"][0] if it.get("S") else None
    check("interpolate", isinstance(sint, bssg.SkeletonSet) and
          len(sint.curves()) == len(sa.curves()),
          f"{type(sint).__name__}")

    sk = outputs(skel)
    sset = sk["S"][0] if sk.get("S") else None
    check("skeleton_set", isinstance(sset, bssg.SkeletonSet)
          and len(sset) == 2,
          f"{type(sset).__name__} len "
          f"{len(sset) if hasattr(sset, '__len__') else '?'}")

    cv = outputs(curv)
    nv = mesh.Vertices.Count if mesh else -1
    check("curvature_shapes", all(
        len(cv.get(k, [])) == nv for k in ("H", "K1", "K2", "I")),
        {k: len(cv.get(k, [])) for k in ("H", "K1", "K2", "I")})
    if cv.get("H") and mesh is not None:
        gverts = [(p.X, p.Y, p.Z) for p in mesh.Vertices]
        gfaces = [(f.A, f.B, f.C) for f in mesh.Faces]
        V = np.asarray(gverts)
        Fc = np.asarray(gfaces, dtype=int)
        edges = np.concatenate([Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]])
        radius = 3.0 * float(np.median(
            np.linalg.norm(V[edges[:, 0]] - V[edges[:, 1]], axis=1)))
        ref_curv = bssg.curvature(V, Fc, radius=radius)
        med_gh = float(np.median(np.abs(np.asarray(
            [float(x) for x in cv["H"]]))))
        med_ref = float(np.median(np.abs(ref_curv["H"])))
        check("curvature_median_H", close(med_gh, med_ref, rel=1e-6),
              f"{med_gh} vs {med_ref}")

    dv = outputs(dev)
    dmesh = dv["M"][0] if dv.get("M") else None
    check("deviation_colors", dmesh is not None and
          dmesh.VertexColors.Count == nv,
          f"{dmesh.VertexColors.Count if dmesh else None} vs {nv}")
    if dv.get("R"):
        stats = json.loads(str(dv["R"][0]))
        om = bssg.omega(np.asarray([float(x) for x in cv["K1"]]),
                        np.asarray([float(x) for x in cv["K2"]]))
        check("deviation_stats", close(stats["omega"]["median"],
                                       float(np.median(om)), rel=1e-6),
              f"{stats['omega']['median']} vs {float(np.median(om))}")

    cp = outputs(compare)
    check("compare_self", cp.get("AE") == [0.0] and cp.get("Hd") and
          float(cp["Hd"][0]) < 5 * ref_grid.h,
          f"AE {cp.get('AE')} Hd {cp.get('Hd')}")

    rp = outputs(report_c)
    check("report_text", bool(rp.get("T")) and
          "BSSG report" in str(rp["T"][0]) and
          "hausdorff" in str(rp["T"][0]))

    epaths = [str(x) for x in outputs(export_c).get("F", [])]
    ok_files = (len(epaths) == 2 and all(os.path.isfile(p) for p in epaths))
    if ok_files:
        with open(epaths[0]) as fh:
            n_obj_v = sum(1 for ln in fh if ln.startswith("v "))
        with open(epaths[1]) as fh:
            payload = json.load(fh)
        ok_files = (n_obj_v == nv and
                    payload["export"]["mesh_vertices"] == nv)
    check("export_files", ok_files, epaths)

    RESULT["pass"] = all(c["pass"] for c in RESULT["checks"].values())
except Exception:
    RESULT["fatal"] = traceback.format_exc()
    RESULT["pass"] = False

with open(os.path.join(OUT_DIR, "full_precompile_result.json"), "w") as fh:
    json.dump(RESULT, fh, indent=2, default=str)
