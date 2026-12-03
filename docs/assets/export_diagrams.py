#!/usr/bin/env python3
"""Export the five existing regions of the supplied draw.io canvas.

Uses Python's standard library and the official draw.io desktop CLI.
The editable source is read only; selected cells retain their original geometry.
Explicit export-only label adjustments below fix overflowing native equations
and clarify one output-state label. Each adjustment is recorded in the manifest.
"""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "lumixed-v1-diagrams.drawio"
PANELS = [
    ("lumixed-system", "System integration", "PWSs71U0GS-WbuL_WBLc-", 1, 37),
    ("lumixed-banked-architecture", "Banked accelerator", "PWSs71U0GS-WbuL_WBLc-", 38, 251),
    ("lumixed-unscaled-datapath", "Unscaled datapath", "wR644PyF2-gbz0dEFRQH-", 0, 9999),
    ("lumixed-product-reconstruction", "Scheduling and finite-FP reconstruction", "kDWsCnuHLbKybweRqJiG-", 1, 251),
    ("lumixed-window-reuse", "Window and weight-buffer reuse", "kDWsCnuHLbKybweRqJiG-", 252, 937),
]

# Only labels that overflow their original boxes are resized. The long matrix
# subscripts need smaller fonts than the short labels; the narrow WD boxes also
# need a modest reduction. Keys are original cell numbers, not new geometry.
# Each pair is (expected original fontSize, export fontSize).
RECONSTRUCTION_FONT_SIZES = {
    22: (28, 16),
    38: (28, 22),
    39: (28, 20),
    43: (23, 13),
    59: (28, 22),
    60: (28, 20),
    61: (28, 20),
    65: (28, 20),
    69: (28, 24),
    73: (28, 16),
    76: (28, 22),
    77: (28, 20),
    81: (23, 13),
    84: (28, 22),
    85: (28, 20),
    86: (28, 20),
    90: (28, 20),
    133: (21, 16),
    148: (21, 16),
    158: (21, 16),
    168: (21, 16),
}


def export_cells(stem, selected):
    """Return adjusted copies, leaving every original cell/geometry untouched."""
    copied = copy.deepcopy(selected)
    by_id = {cell.get("id"): cell for cell in copied}
    prefix = "kDWsCnuHLbKybweRqJiG-"
    adjustments = []
    if stem == "lumixed-product-reconstruction":
        for number, (old_size, new_size) in RECONSTRUCTION_FONT_SIZES.items():
            cell = by_id[prefix + str(number)]
            style = cell.get("style", "")
            old = f"fontSize={old_size};"
            if style.count(old) != 1:
                raise ValueError(f"Unexpected source fontSize in {cell.get('id')}")
            cell.set("style", style.replace(old, f"fontSize={new_size};", 1))
            original_label = cell.get("value", "")
            adjustment = {"cell_id": cell.get("id"), "label": original_label,
                          "attribute": "style.fontSize", "from": old_size, "to": new_size,
                          "reason": "Fit native mathematical label inside its unchanged box"}
            # The matrix labels also contain inline HTML font sizes, which
            # override mxCell.fontSize. Change only that declaration; preserve
            # the original TeX expression and all other label markup.
            old_css = f"font-size: {old_size}px;"
            if old_css in original_label:
                if original_label.count(old_css) != 1:
                    raise ValueError(f"Unexpected inline font size in {cell.get('id')}")
                cell.set("value", original_label.replace(old_css, f"font-size: {new_size}px;", 1))
                adjustment["inline_html_font_size"] = {"from": old_size, "to": new_size}
            elif "font-size" in original_label:
                raise ValueError(f"Unmatched inline font size in {cell.get('id')}")
            adjustments.append(adjustment)
    if stem == "lumixed-window-reuse":
        cell = by_id[prefix + "397"]
        old, new = "No products yet", "No partial sums yet"
        if cell.get("value") != old:
            raise ValueError("Unexpected source output-state label")
        cell.set("value", new)
        adjustments.append({"cell_id": cell.get("id"), "attribute": "value", "from": old, "to": new,
                            "reason": "Label describes output SRAM before accumulation, not product LUTs"})
    for original, adjusted in zip(selected, copied):
        a, b = original.find("mxGeometry"), adjusted.find("mxGeometry")
        if (a is None) != (b is None) or (a is not None and ET.tostring(a) != ET.tostring(b)):
            raise ValueError("Export adjustment changed geometry")
    return copied, adjustments


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--drawio", default="drawio", help="draw.io desktop executable")
    parser.add_argument("--extra-arg", action="append", default=[], help="Extra CLI argument; repeat as needed")
    args = parser.parse_args()
    executable = [args.drawio, *args.extra_arg, "--disable-update"]
    version = subprocess.run(executable + ["--version"], check=True, text=True, capture_output=True)
    match = re.search(r"\b\d+\.\d+\.\d+\b", version.stdout)
    if not match:
        raise RuntimeError("Could not identify draw.io version: " + version.stdout)
    source_sha256 = sha256(SOURCE)
    source_tree = ET.parse(SOURCE)
    diagrams = source_tree.getroot().findall("diagram")
    if len(diagrams) != 1:
        raise ValueError("Expected the original single-canvas draw.io document")
    model = diagrams[0].find("mxGraphModel")
    cells = list(model.find("root"))
    roots = [c for c in cells if c.get("id") in {"0", "1"}]
    exported_ids = set()
    records = []
    with tempfile.TemporaryDirectory(prefix="lumixed-drawio-") as temporary:
        for stem, title, prefix, first, last in PANELS:
            selected = [c for c in cells if c.get("id", "").startswith(prefix)
                        and first <= int(c.get("id")[len(prefix):]) <= last]
            if not selected:
                raise ValueError("Empty panel: " + stem)
            ids = {c.get("id") for c in selected}
            if ids & exported_ids:
                raise ValueError("Overlapping panel selection: " + stem)
            exported_ids |= ids
            for cell in selected:
                for attribute in ("parent", "source", "target"):
                    reference = cell.get(attribute)
                    if reference and reference not in ids | {"0", "1"}:
                        raise ValueError(f"External {attribute} in {cell.get('id')}: {reference}")
            document = ET.Element("mxfile", {"host": "app.diagrams.net"})
            page = ET.SubElement(document, "diagram", {"name": title, "id": stem})
            panel_model = ET.SubElement(page, "mxGraphModel", model.attrib)
            panel_root = ET.SubElement(panel_model, "root")
            adjusted, adjustments = export_cells(stem, selected)
            panel_root.extend(copy.deepcopy(roots) + adjusted)
            panel_path = Path(temporary) / (stem + ".drawio")
            ET.ElementTree(document).write(panel_path, encoding="utf-8", xml_declaration=True)
            record = {"name": stem, "title": title, "cell_prefix": prefix,
                      "cell_number_range": [first, last], "cells": len(selected),
                      "export_only_adjustments": adjustments, "exports": {}}
            for extension in ("png", "svg"):
                output = HERE / (stem + "." + extension)
                options = ["--export", "--format", extension, "--theme", "light",
                           "--size", "diagram", "--border", "16", "--timeout", "45"]
                options += ["--scale", "2"] if extension == "png" else ["--embed-svg-fonts", "false", "--embed-svg-images"]
                run = subprocess.run(executable + options + ["--output", str(output), str(panel_path)],
                                     text=True, capture_output=True, timeout=60)
                if run.returncode or not output.is_file():
                    raise RuntimeError(run.stdout + run.stderr)
                record["exports"][extension] = {"file": output.name, "sha256": sha256(output)}
                print("Exported " + output.name, flush=True)
            records.append(record)
    if exported_ids != {c.get("id") for c in cells if c.get("id") not in {"0", "1"}}:
        raise ValueError("The panel selections do not cover every source cell")
    if sha256(SOURCE) != source_sha256:
        raise ValueError("Editable source changed during export")
    manifest = {"source": SOURCE.name, "source_sha256": source_sha256,
                "source_page": diagrams[0].get("name"), "source_preserved": True,
                "cell_geometry_preserved": True,
                "drawio_version": match.group(), "png_scale": 2, "border": 16,
                "theme": "light", "panels": records}
    (HERE / "diagrams-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
