#! python 3
"""Export -- mesh and report to files, with settings echoed.

Inputs:  M (mesh), R (report JSON string), P (str output path, extension
         ignored), go (bool: write files when True)
Outputs: F (written file paths)

Writes <P>.obj (triangle mesh) and <P>.json (the report, wrapped with an
export-settings echo). The go gate keeps file writes an explicit user
decision instead of a side effect of every solve.
"""
import json
import os
import datetime

# --BSSG-PREAMBLE--

F = None

mesh = _coerce_mesh(M)
if not go:
    _warn("set go = True to write files")
elif mesh is None or not P:
    _warn("Export needs a mesh M and an output path P")
else:
    base = os.path.splitext(str(P))[0]
    out_dir = os.path.dirname(base)
    if out_dir and not os.path.isdir(out_dir):
        try:
            os.makedirs(out_dir, exist_ok=True)
        except OSError as exc:
            _err(f"cannot create output directory {out_dir}: {exc}")
            base = None

    if base:
        verts, faces = _mesh_to_arrays(mesh)
        obj_path = base + ".obj"
        with open(obj_path, "w") as fh:
            fh.write("# BSSG export\n")
            for v in verts:
                fh.write(f"v {v[0]:.9g} {v[1]:.9g} {v[2]:.9g}\n")
            for f in faces:
                fh.write(f"f {f[0] + 1} {f[1] + 1} {f[2] + 1}\n")

        json_path = base + ".json"
        try:
            report = json.loads(str(_unwrap(R))) if R else None
        except (ValueError, TypeError):
            report = str(_unwrap(R))
        payload = {
            "export": {
                "written": datetime.datetime.now().isoformat(timespec="seconds"),
                "mesh_vertices": len(verts),
                "mesh_faces": len(faces),
                "files": [os.path.basename(obj_path),
                           os.path.basename(json_path)],
            },
            "report": report,
        }
        with open(json_path, "w") as fh:
            json.dump(payload, fh, indent=2, default=str)

        F = [obj_path, json_path]
