#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""Deviation Map -- curvature deviation omega mapped on the mesh, with stats.

Inputs:  M (analyzed mesh), K1, K2 (per-vertex principal curvatures from
         Curvature), cap (float display cap for omega, 0.5)
Outputs: M (vertex-colored mesh; turbo colormap over 0..cap, values above cap
         saturate), R (omega statistics JSON)

omega = |k1 + k2| / (2 max(|k1|, |k2|)): 0 at minimal-surface points, 1 at
umbilic (sphere-like) points. Statistics are reported over all vertices; the
Curvature component's interior mask I identifies the boundary band to
exclude when quoting interior numbers.
"""
import json

import System.Drawing as sd

# --BSSG-PREAMBLE--

R = None


def _turbo(x):
    """Turbo colormap polynomial approximation (x in 0..1) -> (r, g, b)."""
    x = min(max(x, 0.0), 1.0)
    r = (0.13572138 + x * (4.61539260 + x * (-42.66032258 + x * (
        132.13108234 + x * (-152.94239396 + x * 59.28637943)))))
    g = (0.09140261 + x * (2.19418839 + x * (4.84296658 + x * (
        -14.18503333 + x * (4.27729857 + x * 2.82956604)))))
    b = (0.10667330 + x * (12.64194608 + x * (-60.58204836 + x * (
        110.36276771 + x * (-89.90310912 + x * 27.34824973)))))
    return tuple(int(255 * min(max(v, 0.0), 1.0)) for v in (r, g, b))


if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
    M = None
else:
    mesh = _coerce_mesh(M)
    if mesh is None or not K1 or not K2:
        _warn("Deviation Map needs a mesh M and K1/K2 from Curvature")
        M = None
    else:
        import numpy as np
        from bssg import omega as omega_fn

        k1 = np.asarray([float(x) for x in K1])
        k2 = np.asarray([float(x) for x in K2])
        if len(k1) != mesh.Vertices.Count or len(k2) != mesh.Vertices.Count:
            _err(f"K1/K2 lengths ({len(k1)}/{len(k2)}) do not match the "
                 f"mesh vertex count ({mesh.Vertices.Count})")
            M = None
        else:
            _cap = float(cap) if cap is not None else 0.5
            if _cap <= 0:
                _cap = 0.5
            om = omega_fn(k1, k2)

            colored = mesh.DuplicateMesh()
            colored.VertexColors.Clear()
            for v in om:
                rr, gg, bb = _turbo(float(v) / _cap)
                colored.VertexColors.Add(sd.Color.FromArgb(rr, gg, bb))
            M = colored

            R = json.dumps({
                "omega": {
                    "median": float(np.median(om)),
                    "rms": float(np.sqrt(np.mean(om ** 2))),
                    "p95": float(np.percentile(om, 95)),
                    "max": float(np.max(om)),
                    "fraction_above_cap": float(np.mean(om > _cap)),
                },
                "settings": {"cap": _cap, "n_vertices": int(len(om)),
                              "colormap": "turbo (polynomial)"},
            }, indent=2)
