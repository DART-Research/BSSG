#! python 3
# r: numpy
# r: scipy
# r: scikit-image
"""Labyrinth Solids -- the two void volumes as closed meshes, by field sign.

Inputs:  F (field from BSSG Field), side (str: "A" or "B")
Outputs: M (closed void mesh)

The sign region (f < 0 is labyrinth A, f > 0 labyrinth B) is closed against
the domain boundary by padding the sampled field with one layer of outside
values before contouring, which caps the region at the box faces (within one
grid spacing). Raw marching-cubes output: no smoothing anywhere.
"""

# --BSSG-PREAMBLE--

M = None

_ensure_value_list("side", [
    ("A", '"A"'),
    ("B", '"B"'),
])

if not _ensure_bssg():
    _err("bssg core library not found (looked in $BSSG_LIB and the plugin's "
         "libs/ folder)")
elif F is None:
    _warn("Labyrinth Solids needs a field F (from BSSG Field)")
else:
    import numpy as np
    from bssg import Domain, Grid, marching_cubes, diagnose_mesh

    _f = _unwrap(F)
    _side = (str(side) if side is not None else "A").strip().upper()
    if not hasattr(_f, "field") or not hasattr(_f, "grid"):
        _err(f"F must be a BSSG field object, got {type(_f).__name__}")
    elif _side not in ("A", "B"):
        _err(f'side must be "A" or "B", got {_side!r}')
    else:
        grid = _f.grid
        # phi < 0 inside the requested labyrinth
        phi = np.asarray(_f.field, dtype=float)
        if _side == "B":
            phi = -phi
        outside = float(np.abs(phi).max()) + 1.0
        phi_p = np.pad(phi, 1, mode="constant", constant_values=outside)

        axes = []
        for ax in grid.axes:
            s0 = float(ax[1] - ax[0])
            s1 = float(ax[-1] - ax[-2])
            axes.append(np.concatenate([[ax[0] - s0], ax, [ax[-1] + s1]]))
        pmin = [float(a[0]) for a in axes]
        pmax = [float(a[-1]) for a in axes]
        grid_p = Grid(domain=Domain(pmin, pmax), axes=tuple(axes), h=grid.h)

        try:
            verts, faces = marching_cubes(phi_p, grid_p, tau=0.0)
        except ValueError:
            _err(f"labyrinth {_side} is empty at this field/iso "
                 "configuration")
        else:
            report = diagnose_mesh(verts, faces)
            if not report["watertight"]:
                _warn("closed labyrinth mesh is not watertight -- inspect "
                      "with Diagnostics (field may pinch at grid resolution)")
            M = _arrays_to_mesh(verts, faces)
