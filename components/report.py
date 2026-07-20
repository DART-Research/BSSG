#! python 3
"""Report -- formatted summary of any upstream reports.

Inputs:  R (list of report JSON strings from Solve / Extract / Diagnostics /
         Deviation Map / Compare)
Outputs: T (formatted text for a panel)

Pure formatting; no bssg dependency.
"""
import json

# --BSSG-PREAMBLE--

T = None


def _fmt(value, indent=0):
    pad = "  " * indent
    if isinstance(value, dict):
        lines = []
        for key, val in value.items():
            if isinstance(val, (dict, list)) and val:
                lines.append(f"{pad}{key}:")
                lines.append(_fmt(val, indent + 1))
            else:
                lines.append(f"{pad}{key}: {_scalar(val)}")
        return "\n".join(lines)
    if isinstance(value, list):
        if all(not isinstance(v, (dict, list)) for v in value):
            return f"{pad}{', '.join(_scalar(v) for v in value)}"
        return "\n".join(
            f"{pad}[{i}]\n{_fmt(v, indent + 1)}" for i, v in enumerate(value))
    return f"{pad}{_scalar(value)}"


def _scalar(v):
    if isinstance(v, float):
        return f"{v:.6g}"
    return str(v)


if not R:
    _warn("Report needs one or more report JSON strings")
else:
    blocks = ["== BSSG report =="]
    for i, item in enumerate(R):
        text = str(_unwrap(item))
        blocks.append(f"\n-- input {i + 1} --")
        try:
            blocks.append(_fmt(json.loads(text)))
        except (ValueError, TypeError):
            blocks.append(text)
    T = "\n".join(blocks)
