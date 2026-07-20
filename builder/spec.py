"""BSSG component registry -- single source for the authoring script, the
project builder, and docs. Frozen metadata per ARCHITECTURE.md +
figures_src/make_diagrams.py + identity/generate_identity.py.

Input tuples: (nickname, hint, access, description). hint in
{"str","int","float","bool","brep","curve","mesh",None}; access "item"|"list".
Output tuples: (nickname, description). Components with script=None are
Phase-2 work and are skipped by the authoring script.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
ICON_DIR = os.path.join(WORKSPACE, "papers", "3_ijac_tool", "identity", "icons")
COMPONENTS_DIR = os.path.join(HERE, "..", "components")
BSSG_CORE_DIR = os.path.join(WORKSPACE, "code", "bssg")

CATEGORY = "BSSG"

# set A red / set B cyan -- the identity constants, used everywhere
RED = "#ED1C24"
CYAN = "#00AEEF"

COMPONENTS = [
    dict(key="domain", name="BSSG Domain", nickname="Domain", tab="Domain",
         icon="bssg_domain_24.png", script="bssg_domain.py",
         description="Bounding volume to grid: box, resolution, admissibility.",
         inputs=[("B", "brep", "item", "bounding Brep (world bounding box is the domain)"),
                 ("n", "int", "item", "resolution: points along the longest edge (default 96)")],
         outputs=[("D", "domain grid specification")]),
    dict(key="skeleton_set", name="Skeleton Set", nickname="Skeletons", tab="Skeletons",
         icon="skeleton_set_24.png", script="skeleton_set.py",
         description="Curves become a validated, cached skeleton family.",
         inputs=[("C", "curve", "list", "curves of one skeleton family"),
                 ("L", "str", "item", 'label: "A" (red) or "B" (cyan)')],
         outputs=[("S", "skeleton set")]),
    dict(key="presets", name="Skeleton Presets", nickname="Presets", tab="Skeletons",
         icon="skeleton_presets_24.png", script="skeleton_presets.py",
         description="Coded graph pairs (P, F-RD, gyroid*) as starting points.",
         inputs=[("T", "str", "item", 'preset type: "P", "F-RD", or "gyroid" (default "P")'),
                 ("m", "int", "item", "tiling m x m x m (default 1)"),
                 ("a", "float", "item", "unit cell edge length (default 1.0)")],
         outputs=[("SA", "skeleton set A (red)"),
                  ("SB", "skeleton set B (cyan)"),
                  ("B", "bounding box Brep")]),
    dict(key="interpolate", name="Interpolate", nickname="Interp", tab="Skeletons",
         icon="interpolate_24.png", script="interpolate.py",
         description="Morph between two skeleton states at parameter t.",
         inputs=[("S0", None, "item", "skeleton state at t=0"),
                 ("S1", None, "item", "skeleton state at t=1"),
                 ("t", "float", "item", "interpolation parameter 0..1")],
         outputs=[("S", "interpolated skeleton set")]),
    dict(key="field", name="BSSG Field", nickname="Field", tab="Solve",
         icon="bssg_field_24.png", script="bssg_field.py",
         description="Distance-difference field on the grid; normalized option.",
         inputs=[("D", None, "item", "domain grid (from BSSG Domain)"),
                 ("SA", None, "item", "skeleton set A"),
                 ("SB", None, "item", "skeleton set B"),
                 ("normalized", "bool", "item", "normalized field fhat in (-1,1) (default False)")],
         outputs=[("F", "sampled field object")]),
    dict(key="extract", name="BSSG Extract", nickname="Extract", tab="Solve",
         icon="bssg_extract_24.png", script="bssg_extract.py",
         description="Iso-surface at tau; welded, culled, deterministic mesh.",
         inputs=[("F", None, "item", "field (from BSSG Field)"),
                 ("tau", "float", "item", "iso value (default 0.0)")],
         outputs=[("M", "bisector mesh"), ("R", "report JSON")]),
    dict(key="solve", name="BSSG Solve", nickname="Solve", tab="Solve",
         icon="bssg_solve_24.png", script="bssg_solve.py",
         description="One-node wrapper: domain + skeletons to mesh + report.",
         inputs=[("D", None, "item", "bounding Brep (or a BSSG Domain grid)"),
                 ("SA", None, "item", "skeleton set A (red)"),
                 ("SB", None, "item", "skeleton set B (cyan)"),
                 ("n", "int", "item", "resolution along longest edge (default 96)"),
                 ("tau", "float", "item", "iso value (default 0.0)"),
                 ("normalized", "bool", "item", "use normalized field (default False)")],
         outputs=[("M", "bisector mesh"), ("R", "report JSON")]),
    dict(key="diagnostics", name="Diagnostics", nickname="Diag", tab="Read",
         icon="diagnostics_24.png", script="diagnostics.py",
         description="Components, boundary loops, genus, degeneracy warnings.",
         inputs=[("M", "mesh", "item", "mesh to diagnose")],
         outputs=[("N", "number of connected components"),
                  ("L", "boundary loops per component"),
                  ("G", "genus per component"),
                  ("W", "warning messages"),
                  ("R", "per-component topology report JSON")]),
    dict(key="labyrinth", name="Labyrinth Solids", nickname="Labyrinth", tab="Read",
         icon="labyrinth_solids_24.png", script="labyrinth_solids.py",
         description="The two void volumes as closed meshes, by field sign.",
         inputs=[("F", None, "item", "field (from BSSG Field)"),
                 ("side", "str", "item", 'labyrinth side: "A" or "B"')],
         outputs=[("M", "closed void mesh")]),
    dict(key="curvature", name="Curvature", nickname="Curv", tab="Analyze",
         icon="curvature_24.png", script="curvature.py",
         description="Jet-fitted per-vertex mean and principal curvatures.",
         inputs=[("M", "mesh", "item", "mesh to analyze"),
                 ("r", "float", "item", "stencil radius, physical units (default 3 grid cells)"),
                 ("k", "int", "item", "boundary rings excluded from statistics (default 2)")],
         outputs=[("H", "per-vertex mean curvature"),
                  ("K1", "per-vertex k1"), ("K2", "per-vertex k2"),
                  ("I", "interior-vertex mask")]),
    dict(key="deviation", name="Deviation Map", nickname="Deviation", tab="Analyze",
         icon="deviation_map_24.png", script="deviation_map.py",
         description="Curvature deviation mapped on the mesh, with statistics.",
         inputs=[("M", "mesh", "item", "analyzed mesh"),
                 ("K1", None, "list", "per-vertex k1"),
                 ("K2", None, "list", "per-vertex k2"),
                 ("cap", "float", "item", "display cap for omega (default 0.5)")],
         outputs=[("M", "vertex-colored mesh"), ("R", "omega statistics JSON")]),
    dict(key="compare", name="Compare", nickname="Compare", tab="Analyze",
         icon="compare_24.png", script="compare.py",
         description="Hausdorff, mean distance, area excess vs a reference mesh.",
         inputs=[("M", "mesh", "item", "mesh to evaluate"),
                 ("Ref", "mesh", "item", "reference mesh"),
                 ("s", "int", "item", "surface samples (default 20000)")],
         outputs=[("Hd", "symmetric Hausdorff distance"),
                  ("Dm", "mean distance"),
                  ("Drms", "RMS distance"),
                  ("AE", "fractional area excess vs reference"),
                  ("R", "distance metrics JSON")]),
    dict(key="report", name="Report", nickname="Report", tab="Analyze",
         icon="report_24.png", script="report.py",
         description="Formatted summary of any upstream reports.",
         inputs=[("R", None, "list", "report JSON strings from upstream components")],
         outputs=[("T", "formatted text panel")]),
    dict(key="export", name="Export", nickname="Export", tab="Export",
         icon="export_24.png", script="export.py",
         description="Mesh and report to files, with settings echoed.",
         inputs=[("M", "mesh", "item", "mesh to write"),
                 ("R", "str", "item", "report JSON to write alongside"),
                 ("P", "str", "item", "output path (without extension)"),
                 ("go", "bool", "item", "write files when True")],
         outputs=[("F", "written file paths")]),
]

TABS = ["Domain", "Skeletons", "Solve", "Read", "Analyze", "Export"]


def spike_components():
    return [c for c in COMPONENTS if c["script"]]
