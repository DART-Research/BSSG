#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""Diagnostics -- components, boundary loops, genus, degeneracy warnings.

Inputs:  M (mesh)
Outputs: N (number of connected components),
         L (boundary loops per component), G (genus per component),
         W (warning messages), R (full topology report JSON)
"""
import json

# --BSSG-PREAMBLE--

N = L = G = W = R = None

if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
else:
    mesh = _coerce_mesh(M)
    if mesh is None:
        _warn("Diagnostics needs a mesh M")
    else:
        from bssg import diagnose_mesh

        verts, faces = _mesh_to_arrays(mesh)
        report = diagnose_mesh(verts, faces)
        N = report["n_components"]
        L = [c["boundary_loops"] for c in report["components"]]
        G = [c["genus"] for c in report["components"]]
        W = []
        if not report["watertight"]:
            W.append("mesh has open boundary loops (not watertight)")
        for i, c in enumerate(report["components"]):
            if c["genus"] < 0:
                W.append(f"component {i}: negative genus {c['genus']} -- "
                         "non-manifold or degenerate connectivity")
        for w in W:
            _warn(w)
        R = json.dumps(report, indent=2, default=str)
