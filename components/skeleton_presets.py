#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""Skeleton Presets -- coded graph pairs (P, F-RD, gyroid*) as starting points.

Inputs:  T (str: "P" | "F-RD" | "gyroid"), m (int tiling, 1), a (float cell edge, 1.0)
Outputs: SA, SB (SkeletonSet objects), B (bounding box Brep)
"""
import Rhino.Geometry as rg

# --BSSG-PREAMBLE--

SA = SB = B = None

_ensure_value_list("T", [
    ("Schwarz P", '"P"'),
    ("F-RD", '"F-RD"'),
    ("gyroid (unavailable)", '"gyroid"'),
])

if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
else:
    from bssg import schwarz_p_graphs, frd_graphs, gyroid_graphs

    _type = (str(T) if T is not None else "P").strip()
    _m = int(m) if m is not None else 1
    _a = float(a) if a is not None else 1.0

    _builders = {"P": schwarz_p_graphs, "F-RD": frd_graphs,
                 "gyroid": gyroid_graphs}
    _key = {"p": "P", "schwarz p": "P", "f-rd": "F-RD", "frd": "F-RD",
            "gyroid": "gyroid"}.get(_type.lower())
    if _key is None:
        _err(f"unknown preset type {_type!r}; expected P, F-RD, or gyroid")
    else:
        try:
            SA, SB, (_lo, _hi) = _builders[_key](m=_m, a=_a)
            SA._bssg_label = "A"
            SB._bssg_label = "B"
            B = rg.Brep.CreateFromBox(rg.BoundingBox(
                rg.Point3d(_lo, _lo, _lo), rg.Point3d(_hi, _hi, _hi)))
        except NotImplementedError as exc:
            # the documented gyroid stub (see core/presets.py): warn, no output
            _warn(str(exc))
