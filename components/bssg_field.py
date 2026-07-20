#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""BSSG Field -- distance-difference field on the grid; normalized option.

Inputs:  D (grid from BSSG Domain), SA, SB (SkeletonSet objects),
         normalized (bool, False: f = dA - dB; True: fhat in (-1, 1))
Outputs: F (sampled field object, consumed by BSSG Extract / Labyrinth Solids)
"""
from types import SimpleNamespace

# --BSSG-PREAMBLE--

F = None

if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
elif D is None or SA is None or SB is None:
    _warn("BSSG Field needs D (from BSSG Domain), SA and SB (skeleton sets)")
else:
    import bssg
    from bssg import evaluate_bisector, sample_step, check_degenerate_input

    _grid = _unwrap(D)
    _sa, _sb = _unwrap(SA), _unwrap(SB)
    if not hasattr(_grid, "axes") or not hasattr(_grid, "h"):
        _err(f"D must be a BSSG Domain grid, got {type(_grid).__name__}")
    elif not isinstance(_sa, bssg.SkeletonSet) \
            or not isinstance(_sb, bssg.SkeletonSet):
        _err("SA and SB must be skeleton sets; got "
             f"{type(_sa).__name__} / {type(_sb).__name__}")
    else:
        _norm = bool(normalized) if normalized is not None else False
        step = sample_step(_grid.h)
        field = evaluate_bisector(_grid, _sa, _sb, step=step,
                                  normalize=_norm)
        warning = check_degenerate_input(
            _sa.samples(step), _sb.samples(step), threshold=_grid.h)
        if warning:
            _warn(warning)
        F = SimpleNamespace(
            field=field, grid=_grid, normalized=_norm, step=step,
            range=(float(field.min()), float(field.max())),
        )
