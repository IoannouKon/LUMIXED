"""Elaborate unchanged LUMIXED with a stand-alone configuration overlay."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
CASES = {"compact": (8, 8, 2), "wide": (8, 4, 4)}


def run(argv, directory, log):
    command = [str(x) for x in argv]
    log.with_suffix(".command.json").write_text(json.dumps(command, indent=2))
    with log.open("wb") as stream:
        process = subprocess.run(command, cwd=directory, stdout=stream, stderr=subprocess.STDOUT)
    if process.returncode:
        raise RuntimeError(f"{log}\n{log.read_text(errors='replace')[-6000:]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chipyard", type=Path, required=True)
    parser.add_argument("--compiler-cache", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--case", choices=CASES, required=True)
    parser.add_argument("--format", choices=["int", "fp32"], required=True)
    args = parser.parse_args()
    cy, out = args.chipyard.resolve(), args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    jar = cy / ".classpath_cache/chipyard.jar"
    tapeout = cy / ".classpath_cache/tapeout.jar"
    source = sorted((REPO / "src/main/scala").glob("*.scala"))
    names = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in source}
    compiler = [
        next(args.compiler_cache.glob(f"**/{name}/2.13.16/{name}-2.13.16.jar"))
        for name in ("scala-compiler", "scala-library", "scala-reflect")
    ]
    plugin = next(args.compiler_cache.glob("**/chisel-plugin_2.13.16/6.7.0/*.jar"))
    b, rf, ys = CASES[args.case]
    fp = str(args.format == "fp32").lower()
    params = out / "BenchmarkConfig.scala"
    params.write_text(f"""package matched
import org.chipsalliance.cde.config.Config
class BenchmarkConfig extends Config(
  new Config((site, here, up) => {{
    case LUMIXED_PACKAGE.LUMIXEDParamsKey =>
      LUMIXED_PACKAGE.LUMIXED_Config.LUMIXED_Config.copy(
        Rin=4, Cin=3072, Cout=3072, banks_per_row={b}, table_capacity_factor={rf},
        parallel_rows={ys}, GROUP_SCALE_YS={ys}, FP_ACTIVATIONS={fp}, FP_BITS=32,
        INT_BITS=8, MIN_INT_BITS=8, WBitWidth=8, minWeightBits=2, OutBitWidth=32,
        DMA_Bytes=8, Dma_Ids=8, W_BUFFS=2, ROUNDED_ACCUMULATION=false,
        GROUP_SCALE_ALIGNED=false, GROUP_SCALE_DEFERRED=false, DEBUG=true,
        SKIP_ZERO_WEIGHTS=false, FLEXIBLE_BANK_GROUPING=false,
        WEIGHT_DMA_BURSTS=false, EARLY_WEIGHT_BUFFER_RELEASE=false)
  }}) ++ new chipyard.LUMIXEDRocketConfig)
""")
    classes = out / "classes"
    classes.mkdir(exist_ok=True)
    run(["java", "-cp", ":".join(map(str, compiler)), "scala.tools.nsc.Main",
         "-classpath", jar, f"-Xplugin:{plugin}", "-d", classes, *source, params,
         cy / "generators/chipyard/src/main/scala/config/LUMIXEDConfigs.scala"],
        out, out / "scala.log")
    overlay = out / "generator.jar"
    replacements = {str(p.relative_to(classes)): p for p in classes.rglob("*.class")}
    with zipfile.ZipFile(jar) as original, zipfile.ZipFile(overlay, "w", zipfile.ZIP_DEFLATED) as archive:
        for entry in original.infolist():
            if not entry.filename.startswith("LUMIXED_PACKAGE/") and entry.filename not in replacements:
                archive.writestr(entry, original.read(entry))
        for name, file in replacements.items():
            archive.write(file, name)
    dram = out / "dramsim"
    dram.mkdir(exist_ok=True)
    for path in (cy / "tools/DRAMSim2").iterdir():
        if path.is_file() and (path.suffix in (".h", ".a", ".so") or ".so." in path.name):
            shutil.copy2(path, dram / path.name)
    sim = out / "sim"
    sim.mkdir(exist_ok=True)
    run(["make", "-f", cy / "sims/verilator/Makefile", "-j1", f"base_dir={cy}",
         f"sim_dir={sim}", "CONFIG=BenchmarkConfig", "CONFIG_PACKAGE=matched",
         f"GENERATOR_CLASSPATH={overlay}", f"TAPEOUT_CLASSPATH={tapeout}",
         f"dramsim_dir={dram}", f"dramsim_lib={dram}/libdramsim.a", "SBT=/bin/false",
         "CHIPYARD_SCALA_SOURCES=", "CHIPYARD_VLOG_SOURCES=", "TAPEOUT_SCALA_SOURCES=",
         "TAPEOUT_VLOG_SOURCES=", "SCALA_BUILDTOOL_DEPS=", "SBT_SOURCES=", "NUMACTL=0",
         "-o", tapeout, "verilog"], sim, out / "generate.log")
    collateral = next((sim / "generated-src").glob("*/gen-collateral"))
    modules = {}
    for path in sorted(collateral.glob("*.sv")) + sorted(collateral.glob("*.v")):
        for module in re.findall(r"(?m)^module\s+(\w+)", path.read_text(errors="replace")):
            modules[module] = path
    pending, used = ["LUMIXEDExample"], set()
    while pending:
        path = modules[pending.pop()]
        if path in used:
            continue
        used.add(path)
        tokens = set(re.findall(r"\b[A-Za-z_]\w*\b", path.read_text(errors="replace")))
        pending.extend(name for name in tokens & modules.keys() if modules[name] not in used)
    rtl = out / "rtl"
    rtl.mkdir(exist_ok=True)
    for path in sorted(used):
        shutil.copy2(path, rtl / path.name)
    info = {"case": args.case, "format": args.format, "B": b, "RF": rf, "YS": ys,
            "source_sha256": names, "chipyard_jar_sha256": hashlib.sha256(jar.read_bytes()).hexdigest(),
            "rtl_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(rtl.iterdir())}}
    (out / "elaboration.json").write_text(json.dumps(info, indent=2) + "\n")
    print(f"{args.case} {args.format}: {len(used)} production RTL files")


if __name__ == "__main__":
    main()
