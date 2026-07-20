#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""BSSG Solve -- one-node wrapper: domain + skeletons -> mesh + report.

Inputs:  D (bounding Brep, or a Domain/Grid from BSSG Domain), SA, SB
         (SkeletonSet objects), n (int resolution, 96), tau (float iso, 0.0),
         normalized (bool, False)
Outputs: M (mesh), R (report JSON text)

Wrapper only: all geometry happens in bssg.pipeline.run (no smoothing,
deterministic). Degenerate inputs surface as warnings, never repairs.
"""
import json

# --BSSG-PREAMBLE--

M = R = None

if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
elif D is None or SA is None or SB is None:
    _warn("BSSG Solve needs D (bounding Brep), SA and SB (skeleton sets)")
else:
    import bssg

    _sa, _sb = _unwrap(SA), _unwrap(SB)
    corners = _bbox_corners(D)
    if corners is None:
        _err(f"unsupported domain input of type {type(D).__name__}; supply a "
             "Brep (its world bounding box is used) or a BSSG Domain")
    elif not isinstance(_sa, bssg.SkeletonSet) \
            or not isinstance(_sb, bssg.SkeletonSet):
        _err("SA and SB must be skeleton sets (from Skeleton Set, Skeleton "
             f"Presets, or Interpolate); got {type(_sa).__name__} / "
             f"{type(_sb).__name__}")
    else:
        _n = int(n) if n is not None else 96
        _tau = float(tau) if tau is not None else 0.0
        _norm = bool(normalized) if normalized is not None else False
        pmin, pmax = corners
        try:
            verts, faces, report = bssg.run(
                pmin, pmax, _sa, _sb, n=_n, tau=_tau, normalize=_norm)
        except ValueError as exc:
            _err(str(exc))
        else:
            warning = report.get("degenerate_input_warning")
            if warning:
                _warn(warning)
            M = _arrays_to_mesh(verts, faces)
            report["settings"] = {
                "pmin": list(pmin), "pmax": list(pmax), "n": _n, "tau": _tau,
                "normalized": _norm, "bssg_version": bssg.__version__,
            }
            R = json.dumps(report, indent=2, default=str)
