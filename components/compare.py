#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""Compare -- Metro-style distances and area excess vs a reference mesh.

Inputs:  M (mesh to evaluate), Ref (reference mesh),
         s (int surface samples per mesh, 20000)
Outputs: Hd (symmetric Hausdorff distance), Dm (mean distance),
         Drms (RMS distance), AE (fractional area excess (A-Aref)/Aref),
         R (report JSON)
"""
import json

# --BSSG-PREAMBLE--

Hd = Dm = Drms = AE = R = None

if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
else:
    mesh = _coerce_mesh(M)
    ref = _coerce_mesh(Ref)
    if mesh is None or ref is None:
        _warn("Compare needs meshes M and Ref")
    else:
        from bssg import mesh_distance, area_excess

        _s = int(s) if s is not None else 20000
        v1, f1 = _mesh_to_arrays(mesh)
        v2, f2 = _mesh_to_arrays(ref)
        dist = mesh_distance(v1, f1, v2, f2, samples=_s)
        ae = area_excess(v1, f1, v2, f2)
        Hd = float(dist["hausdorff"])
        Dm = float(dist["mean"])
        Drms = float(dist["rms"])
        AE = float(ae)
        R = json.dumps({
            "hausdorff": Hd, "mean": Dm, "rms": Drms, "area_excess": AE,
            "settings": {"samples": _s,
                          "n_vertices": [len(v1), len(v2)],
                          "n_faces": [len(f1), len(f2)]},
        }, indent=2)
