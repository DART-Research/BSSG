# Shared component preamble. Not a component itself: author_components_gh.py
# splices this file verbatim into every component script in place of the line
# `# --BSSG-PREAMBLE--`, so each embedded script stays self-contained (script
# components cannot import sibling files). Names are underscore-prefixed to
# stay out of the way of the script-mode input/output variables.
import os as _os
import sys as _sys

import System as _System
import Rhino.Geometry as _rg
from Grasshopper.Kernel import GH_RuntimeMessageLevel as _MsgLevel


def _bssg_candidate_dirs():
    """Places the bssg package may live, most specific first."""
    dirs = []
    env = _os.environ.get("BSSG_LIB")
    if env:
        dirs.append(env)
    # compiled plugin: bssg ships in libs/ next to the .gha
    try:
        import clr
        asm = clr.GetClrType(type(ghenv.Component)).Assembly  # noqa: F821
        loc = getattr(asm, "Location", "") or ""
        if loc:
            base = _os.path.join(_os.path.dirname(loc), "libs")
            dirs.append(base)
            if _os.path.isdir(base):
                for d in sorted(_os.listdir(base)):
                    dirs.append(_os.path.join(base, d))
    except Exception:
        pass
    return dirs


def _ensure_bssg():
    try:
        import bssg  # noqa: F401
        return True
    except ImportError:
        pass
    for d in _bssg_candidate_dirs():
        if _os.path.isdir(d) and d not in _sys.path:
            _sys.path.insert(0, d)
            try:
                import bssg  # noqa: F401
                return True
            except ImportError:
                continue
    return False


def _err(msg):
    ghenv.Component.AddRuntimeMessage(_MsgLevel.Error, msg)  # noqa: F821


def _warn(msg):
    ghenv.Component.AddRuntimeMessage(_MsgLevel.Warning, msg)  # noqa: F821


def _unwrap(x):
    """Unwrap Grasshopper goo (no type hint) to its payload."""
    if x is not None and hasattr(x, "Value") \
            and not isinstance(x, _rg.GeometryBase):
        return x.Value
    return x


def _coerce_brep(x):
    """Brep from Brep/Box/BoundingBox/ghdoc Guid; None if not possible."""
    x = _unwrap(x)
    if isinstance(x, _System.Guid):
        import rhinoscriptsyntax as _rs
        b = _rs.coercebrep(x, False)
        if b is None:
            g = _rs.coercegeometry(x, False)
            x = g if g is not None else x
        else:
            x = b
    if isinstance(x, _rg.Brep):
        return x
    if isinstance(x, _rg.Box):
        return _rg.Brep.CreateFromBox(x)
    if isinstance(x, _rg.BoundingBox):
        return _rg.Brep.CreateFromBox(x)
    return None


def _coerce_curve(x):
    """Rhino Curve from curve goo / ghdoc Guid; None if not possible."""
    x = _unwrap(x)
    if isinstance(x, _System.Guid):
        import rhinoscriptsyntax as _rs
        c = _rs.coercecurve(x, -1, False)
        if c is not None:
            x = c
    return x if isinstance(x, _rg.Curve) else None


def _coerce_mesh(x):
    """Rhino Mesh from mesh goo / ghdoc Guid; None if not possible."""
    x = _unwrap(x)
    if isinstance(x, _System.Guid):
        import rhinoscriptsyntax as _rs
        m = _rs.coercemesh(x, False)
        if m is not None:
            x = m
    return x if isinstance(x, _rg.Mesh) else None


def _bbox_corners(dom):
    """(pmin, pmax) tuples from a Brep-like domain input, or a bssg
    Domain/Grid object; None if unusable."""
    d = _unwrap(dom)
    pmin = getattr(d, "pmin", None)
    pmax = getattr(d, "pmax", None)
    if pmin is not None and pmax is not None:          # bssg Domain
        return tuple(float(v) for v in pmin), tuple(float(v) for v in pmax)
    inner = getattr(d, "domain", None)                 # bssg Grid
    if inner is not None and hasattr(inner, "pmin"):
        return (tuple(float(v) for v in inner.pmin),
                tuple(float(v) for v in inner.pmax))
    brep = _coerce_brep(d)
    if brep is not None:
        bb = brep.GetBoundingBox(True)
        return (bb.Min.X, bb.Min.Y, bb.Min.Z), (bb.Max.X, bb.Max.Y, bb.Max.Z)
    return None


def _ensure_value_list(param_nick, items, offset_x=-190.0):
    """If input `param_nick` has no wires, schedule attaching a dropdown
    (GH_ValueList) preloaded with `items` = [(label, expression), ...] --
    e.g. [("Schwarz P", '\"P\"')]. Runs once per unwired state; users who
    prefer a panel can wire their own source instead."""
    comp = ghenv.Component  # noqa: F821
    target = None
    for p in comp.Params.Input:
        if p.NickName == param_nick:
            target = p
    if target is None or target.SourceCount > 0:
        return
    doc = comp.OnPingDocument()
    if doc is None:
        return
    import Grasshopper as _gh
    from Grasshopper.Kernel.Special import GH_ValueList, GH_ValueListItem

    def _attach(gdoc):
        if target.SourceCount > 0:
            return
        vl = GH_ValueList()
        vl.CreateAttributes()
        vl.NickName = param_nick
        vl.ListItems.Clear()
        for label, expr in items:
            vl.ListItems.Add(GH_ValueListItem(label, expr))
        try:
            pivot = target.Attributes.Pivot
        except Exception:
            pivot = comp.Attributes.Pivot
        vl.Attributes.Pivot = _System.Drawing.PointF(
            pivot.X + offset_x, pivot.Y - 10.0)
        gdoc.AddObject(vl, False)
        target.AddSource(vl)
        comp.ExpireSolution(False)

    doc.ScheduleSolution(
        10, _gh.Kernel.GH_Document.GH_ScheduleDelegate(_attach))


def _mesh_to_arrays(mesh):
    """(V, F) float/int lists from a Rhino mesh; quads are triangulated on a
    duplicate so the input mesh is never modified."""
    m = mesh.DuplicateMesh()
    m.Faces.ConvertQuadsToTriangles()
    verts = [(p.X, p.Y, p.Z) for p in m.Vertices]
    faces = [(f.A, f.B, f.C) for f in m.Faces]
    return verts, faces


def _arrays_to_mesh(verts, faces):
    """Rhino mesh from (N,3) vertex and (M,3) face arrays."""
    mesh = _rg.Mesh()
    mv = mesh.Vertices
    for v in verts:
        mv.Add(float(v[0]), float(v[1]), float(v[2]))
    mf = mesh.Faces
    for f in faces:
        mf.AddFace(int(f[0]), int(f[1]), int(f[2]))
    mesh.Normals.ComputeNormals()
    mesh.Compact()
    return mesh
