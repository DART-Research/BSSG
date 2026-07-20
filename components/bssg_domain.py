#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""BSSG Domain -- bounding volume to grid: box, resolution, admissibility.

Inputs:  B (bounding Brep; its world bounding box is the domain), n (int, 96)
Outputs: D (domain grid specification, consumed by BSSG Field / Solve)
"""

# --BSSG-PREAMBLE--

D = None

if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
elif B is None:
    _warn("BSSG Domain needs a bounding Brep")
else:
    from bssg import Domain

    corners = _bbox_corners(B)
    if corners is None:
        _err(f"unsupported domain input of type {type(B).__name__}; supply "
             "a Brep, Box, or BoundingBox")
    else:
        _n = int(n) if n is not None else 96
        pmin, pmax = corners
        try:
            D = Domain(pmin, pmax).grid(_n)
        except ValueError as exc:
            _err(str(exc))
