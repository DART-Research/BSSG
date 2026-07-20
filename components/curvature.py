#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""Curvature -- jet-fitted per-vertex mean and principal curvatures.

Inputs:  M (mesh), r (float stencil radius in physical units; default 3x the
         median edge length, i.e. ~3 grid cells on an extracted bisector),
         k (int boundary rings excluded from the interior mask, 2)
Outputs: H (per-vertex mean curvature), K1, K2 (principal curvatures,
         k1 <= k2), I (interior-vertex mask, True = >= k rings from the
         boundary rim)
"""

# --BSSG-PREAMBLE--

H = K1 = K2 = I = None

if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
else:
    mesh = _coerce_mesh(M)
    if mesh is None:
        _warn("Curvature needs a mesh M")
    else:
        import numpy as np
        from bssg import curvature, interior_mask

        verts, faces = _mesh_to_arrays(mesh)
        V = np.asarray(verts, dtype=float)
        Fc = np.asarray(faces, dtype=int)

        _r = float(r) if r is not None else 0.0
        if _r <= 0.0:
            edges = np.concatenate(
                [Fc[:, [0, 1]], Fc[:, [1, 2]], Fc[:, [2, 0]]])
            lengths = np.linalg.norm(V[edges[:, 0]] - V[edges[:, 1]], axis=1)
            _r = 3.0 * float(np.median(lengths))
            _warn(f"no radius given; using 3 x median edge length = {_r:.4g}")
        _k = int(k) if k is not None else 2

        result = curvature(V, Fc, radius=_r)
        mask = interior_mask(V, Fc, rings=_k)
        H = [float(x) for x in result["H"]]
        K1 = [float(x) for x in result["k1"]]
        K2 = [float(x) for x in result["k2"]]
        I = [bool(x) for x in mask]
