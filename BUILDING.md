# bssg_gh — building the BSSG Grasshopper plugin

User-facing documentation (install, components, examples) is in
[README.md](README.md); this file covers the build system.

The Grasshopper component family over the pure-Python core in `code/bssg/`,
per the frozen spec in `papers/3_ijac_tool/ARCHITECTURE.md`: fourteen
components in six tabs, compiled into a `.gha` with Rhino 8's project system.

Layout:

```text
components/   one .py per component -- the open source of record; each file is
              the exact script embedded in the corresponding Grasshopper
              component (script-mode Python 3, `# r:` pinned requirements)
builder/      spec.py                component registry (names, tabs, params, icons)
              author_components_gh.py  runs INSIDE Rhino (rhinocode script):
                                     builds the components .gh programmatically
              publish_rhproj.py      runs INSIDE Rhino: stores bssg.rhproj with
                                     per-component metadata + SVG icons and
                                     builds the .gha IN-PROCESS (a CLI
                                     `rhinocode project build` would drop icons)
              build.sh               author -> publish + in-process build
              out/                   generated .gh / .rhproj / build artifacts (untracked)
tests/        in-Rhino verification harness (result-file JSON pattern)
```

Build requires Rhino 8 running (the authoring step drives Grasshopper
in-process); the compiled plugin itself is a normal yak package.

Status: phase-1 spike (Skeleton Presets + BSSG Solve only).
