#!/bin/zsh
# BSSG plugin build driver: author components .gh (inside Rhino) -> emit
# .rhproj -> rhinocode project build -> yak package in builder/out/build/rh8/.
# Requires Rhino 8 running (the authoring step drives Grasshopper in-process).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
RC="/Applications/Rhino 8.app/Contents/Resources/bin/rhinocode"

echo "[1/3] authoring components .gh inside Rhino..."
rm -f "$HERE/out/author_result.json"
"$RC" script "$HERE/author_components_gh.py"
for i in {1..20}; do [ -f "$HERE/out/author_result.json" ] && break; sleep 3; done
python3 - "$HERE/out/author_result.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
assert d.get("saved"), f"authoring failed: {d}"
bad = [c for c in d["components"]
       if c.get("params_error") or c.get("source_error")]
assert not bad, f"component authoring errors: {bad}"
print(f"    authored {len(d['components'])} components -> {d['gh_path']}")
EOF

echo "[2/2] publish + in-process build (inside Rhino)..."
# The build must run in-process (proj.Build) rather than via
# `rhinocode project build`: component icons flow through live rendered
# image sets that never survive the .rhproj round-trip.
rm -f "$HERE/out/publish_result.json"
rm -rf "$HERE/out/build"
"$RC" script "$HERE/publish_rhproj.py"
for i in {1..40}; do [ -f "$HERE/out/publish_result.json" ] && break; sleep 3; done
python3 - "$HERE/out/publish_result.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1]))
assert d.get("stored"), f"publish failed: {d.get('fatal', d)}"
assert d.get("library_added"), "bssg library not added"
assert d.get("built"), f"in-process build failed: {d.get('build_error', d)}"
for c in d["components"]:
    print(f"    {c['title']} -> tab {c['subcategory']} | icon {c.get('icon')}")
EOF

echo "artifacts:"
find "$HERE/out/build" -maxdepth 2 -type f | grep -v "/src/"

echo "refreshing release/ ..."
mkdir -p "$HERE/../release"
cp "$HERE"/out/build/rh8/bssg-*.yak "$HERE/../release/BSSG-0.1.yak"
cp "$HERE/../README.md" "$HERE/../release/README.md"
echo "release/: BSSG-0.1.yak + README.md"
