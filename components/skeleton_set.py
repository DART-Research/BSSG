#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""Skeleton Set -- curves become a validated, cached skeleton family.

Inputs:  C (list of curves; any Rhino curve is sampled to a polyline),
         L (str label: "A" (red) or "B" (cyan))
Outputs: S (SkeletonSet object)

Warnings, not repairs: unusable curves are reported and skipped; the input
curves are never modified.
"""
import Rhino.Geometry as rg

# --BSSG-PREAMBLE--

S = None

_ensure_value_list("L", [
    ("A (red)", '"A"'),
    ("B (cyan)", '"B"'),
])

# fidelity of the polyline sampling of free-form curves; the core resamples
# by arc length again (at h/2) before distance queries
_DIST_TOL = 1e-3
_ANGLE_TOL = 0.0174533     # ~1 degree


def _curve_vertices(crv):
    """Polyline vertex array from any Rhino curve, or None."""
    ok, pl = crv.TryGetPolyline()
    if ok and pl.Count >= 2:
        return [(p.X, p.Y, p.Z) for p in pl]
    plc = crv.ToPolyline(_DIST_TOL, _ANGLE_TOL, 0.0, 0.0)
    if plc is None:
        return None
    ok, pl = plc.TryGetPolyline()
    if not ok or pl.Count < 2:
        return None
    return [(p.X, p.Y, p.Z) for p in pl]


if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
elif not C:
    _warn("Skeleton Set needs at least one curve")
else:
    from bssg import SkeletonSet

    _label = (str(L) if L is not None else "A").strip().upper()
    if _label not in ("A", "B"):
        _warn(f'label {_label!r} is not "A" or "B"; using "A"')
        _label = "A"

    curves, skipped = [], 0
    for item in C:
        crv = _coerce_curve(item)
        pts = _curve_vertices(crv) if crv is not None else None
        if pts is None:
            skipped += 1
            continue
        curves.append(pts)
    if skipped:
        _warn(f"{skipped} input(s) could not be read as curves and were "
              "skipped")
    if not curves:
        _err("no usable curves in C")
    else:
        S = SkeletonSet(curves)
        S._bssg_label = _label
