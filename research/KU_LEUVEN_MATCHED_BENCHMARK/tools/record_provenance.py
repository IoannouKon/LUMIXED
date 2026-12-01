"""Record public-safe tool versions and hashes from the completed build."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import numpy as np


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(command, line_match):
    output = subprocess.check_output(command, stderr=subprocess.STDOUT, text=True)
    return next(line.strip() for line in output.splitlines() if re.search(line_match, line))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", required=True, type=Path)
    parser.add_argument("--destination", required=True, type=Path)
    parser.add_argument("--chipyard", required=True, type=Path)
    args = parser.parse_args()
    base = args.build
    provenance = {
        "lumixed_source_revision": "13c701bce0dc2e45fd0dba9877b65ab35b2beae8",
        "chipyard_checkout_revision": capture(["git", "-C", args.chipyard, "rev-parse", "HEAD"], r"^[a-f0-9]{40}$"),
        "ku_revision": capture(["git", "-C", base / "ku-source", "rev-parse", "HEAD"], r"^[a-f0-9]{40}$"),
        "ku_fp_dependency_revision": capture(["git", "-C", base / "ku-source/chisel-float", "rev-parse", "HEAD"], r"^[a-f0-9]{40}$"),
        "verilator": capture(["verilator", "--version"], r"^Verilator "),
        "java": capture(["java", "-version"], r'^(openjdk|java) version'),
        "lumixed_firtool": capture(["firtool", "--version"], r"firtool-[0-9]"),
        "ku_scala_chisel_firtool": ["2.13.14", "6.4.0", "1.62.0"],
        "lumixed_scala_chisel": ["2.13.16", "6.7.0"],
        "numpy": np.__version__,
        "configuration_source_sha256": sha(args.chipyard / "generators/chipyard/src/main/scala/config/LUMIXEDConfigs.scala"),
        "tapeout_jar_sha256": sha(args.chipyard / ".classpath_cache/tapeout.jar"),
        "lumixed": {p.parent.name: json.loads(p.read_text()) for p in sorted(base.glob("lumixed-*/elaboration.json"))},
        "ku": {p.parent.name: sha(p) for p in sorted(base.glob("ku-rtl/*/KUBenchmark.sv"))},
        "harness_sha256": {p.name: sha(p) for p in sorted(Path(__file__).parent.iterdir())
                           if p.is_file() and p.suffix in {".py", ".cpp", ".hpp", ".scala", ".sh"}},
    }
    args.destination.write_text(json.dumps(provenance, indent=2) + "\n")


if __name__ == "__main__":
    main()
