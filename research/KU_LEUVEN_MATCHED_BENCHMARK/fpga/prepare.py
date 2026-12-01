"""Package an observable registered boundary around an already emitted core."""
import argparse
import hashlib
import json
import re
import shutil
from pathlib import Path


def ports(text, top):
    text = re.sub(r"//[^\n]*|/\*.*?\*/", "", text, flags=re.S)
    match = re.search(rf"\bmodule\s+{re.escape(top)}\s*\((.*?)\)\s*;", text, flags=re.S)
    if not match:
        raise ValueError(f"No ANSI port declaration for {top}")
    result = []
    direction = width = None
    for part in match[1].split(","):
        header = re.fullmatch(r"\s*(input|output)\s*(\[\d+:\d+\])?\s*(\w+)\s*", part)
        if header:
            direction, width, name = header.groups()
        else:
            tail = re.fullmatch(r"\s*(\w+)\s*", part)
            if not (tail and direction):
                raise ValueError(f"Unsupported port: {part.strip()}")
            name = tail[1]
        result.append((direction, width or "", name))
    if ("input", "", "clock") not in result or len({p[2] for p in result}) != len(result):
        raise ValueError("Missing or duplicate benchmark clock/ports")
    return result


def registered(top, declarations):
    lines = ["module RegisteredBoundary(",
             ",\n".join(f"  {direction} logic {width} {name}"
                        for direction, width, name in declarations), ");"]
    for direction, width, name in declarations:
        if name == "clock":
            continue
        lines.append(f"  logic {width} core_{name};")
    lines += ["  always_ff @(posedge clock) begin"]
    for direction, _, name in declarations:
        if name == "clock":
            continue
        lhs, rhs = (f"core_{name}", name) if direction == "input" else (name, f"core_{name}")
        lines.append(f"    {lhs} <= {rhs};")
    lines += ["  end", f"  (* keep_hierarchy = \"yes\" *) {top} core ("]
    lines += [",\n".join(f"    .{name}({'clock' if name == 'clock' else 'core_' + name})"
                        for _, _, name in declarations), "  );", "endmodule"]
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", required=True, type=Path)
    parser.add_argument("--plan", type=Path, default=Path(__file__).with_name("cases.json"))
    parser.add_argument("--case", required=True)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    plan = json.loads(args.plan.read_text())
    case = plan["cases"][args.case]
    source = args.build / case["rtl"]
    top = case["top"]
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    files = sorted(source.glob("*.sv")) + sorted(source.glob("*.v"))
    if not files:
        raise ValueError(f"Empty source directory: {source}")
    definitions = [(p, p.read_text()) for p in files]
    _, module = next((p, text) for p, text in definitions if re.search(rf"\bmodule\s+{top}\s*\(", text))
    io = ports(module, top)
    (out / "RegisteredBoundary.sv").write_text(registered(top, io))
    for file in files:
        shutil.copyfile(file, out / file.name)
    (out / "timing.xdc").write_text(f"create_clock -name benchmark_clk -period {plan['period_ns']} [get_ports clock]\n")
    (out / "manifest.json").write_text(json.dumps({
        "case": args.case, "top": top, "part": plan["part"], "period_ns": plan["period_ns"],
        "clock_boundary": "No board I/O or feeder. Registered native ports.",
        "port_count": len(io),
        "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.iterdir())},
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
