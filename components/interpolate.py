#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""Interpolate -- morph between two skeleton states at parameter t.

Inputs:  S0, S1 (SkeletonSet objects; equal curve counts, paired by list
         order), t (float 0..1)
Outputs: S (interpolated SkeletonSet)

Topology may change at pinch events along the morph -- check Diagnostics on
the extracted result rather than assuming every t is valid.
"""

# --BSSG-PREAMBLE--

S = None

if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
elif S0 is None or S1 is None:
    _warn("Interpolate needs two skeleton sets S0 and S1")
else:
    import bssg

    _s0, _s1 = _unwrap(S0), _unwrap(S1)
    if not isinstance(_s0, bssg.SkeletonSet) \
            or not isinstance(_s1, bssg.SkeletonSet):
        _err("S0 and S1 must be skeleton sets; got "
             f"{type(_s0).__name__} / {type(_s1).__name__}")
    else:
        _t = float(t) if t is not None else 0.5
        if not (0.0 <= _t <= 1.0):
            _warn(f"t={_t} is outside 0..1; extrapolating linearly")
        try:
            S = bssg.interpolate(_s0, _s1, _t)
        except ValueError as exc:
            _err(str(exc))
        else:
            label = getattr(_s0, "_bssg_label", None)
            if label is not None:
                S._bssg_label = label
