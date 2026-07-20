#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""BSSG Extract -- iso-surface at tau; welded, culled, deterministic mesh.

Inputs:  F (field from BSSG Field), tau (float iso value, 0.0)
Outputs: M (bisector mesh), R (report JSON text)
"""
import json

# --BSSG-PREAMBLE--

M = R = None

if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
elif F is None:
    _warn("BSSG Extract needs a field F (from BSSG Field)")
else:
    import bssg
    from bssg import marching_cubes, diagnose_mesh

    _f = _unwrap(F)
    if not hasattr(_f, "field") or not hasattr(_f, "grid"):
        _err(f"F must be a BSSG field object, got {type(_f).__name__}")
    else:
        _tau = float(tau) if tau is not None else 0.0
        try:
            verts, faces = marching_cubes(_f.field, _f.grid, tau=_tau)
        except ValueError as exc:
            _err(str(exc))
        else:
            report = diagnose_mesh(verts, faces)
            report["grid"] = {"shape": _f.grid.shape, "h": _f.grid.h,
                              "step": _f.step}
            report["settings"] = {
                "tau": _tau, "normalized": bool(_f.normalized),
                "field_range": list(_f.range),
                "bssg_version": bssg.__version__,
            }
            M = _arrays_to_mesh(verts, faces)
            R = json.dumps(report, indent=2, default=str)
