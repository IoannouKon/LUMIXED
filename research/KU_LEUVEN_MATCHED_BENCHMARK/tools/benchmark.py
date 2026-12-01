"""Build Verilator drivers and run deterministic matched operands on both RTLs."""
import argparse
import csv
import hashlib
import json
import subprocess
from collections import Counter
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SHAPES = {"Q": (1024, 2048), "KV": (1024, 1024), "O": (2048, 1024),
          "GateUp": (1024, 3072), "Down": (3072, 1024)}
SEED = 19861201
GEOMETRIES = {"compact": (8, 8, 2), "wide": (8, 4, 4)}


def digest(payload):
    return hashlib.sha256(payload).hexdigest()


def fixture(directory, r, k, n, fmt, distribution):
    rng = np.random.default_rng(np.random.SeedSequence([SEED, k, n]))
    acts = rng.integers(-128, 128, (4, k), dtype=np.int16)[:r].astype(np.int8)
    weights = rng.integers(-1, 2, (k, n), dtype=np.int8)
    if distribution == "zeros":
        weights.fill(0)
    elif distribution == "signs":
        acts.flat[::2] = -128
        acts.flat[1::2] = 127
        weights[::2, :] = -1
        weights[1::2, :] = 1
        weights[:, ::2] *= -1
    elif distribution == "zero_heavy":
        weights[rng.random((k, n)) < 0.75] = 0

    # LUMIXED ABI v2: one continuous column-major stream of two's-complement W2.
    flat = (weights.T.reshape(-1).astype(np.uint8) & 3)
    padded = np.pad(flat, (0, (-flat.size) % 4))
    packed = (padded[0::4] | (padded[1::4] << 2) |
              (padded[2::4] << 4) | (padded[3::4] << 6))
    reconstructed = ((packed[:, None] >> np.array([0, 2, 4, 6], dtype=np.uint8)) & 3).reshape(-1)
    assert np.array_equal(reconstructed[:flat.size], flat)

    # KU upstream MatmulUtil: radix-three digits 1-w, mirrored indices above 4.
    terms = np.pad(weights, ((0, k % 2), (0, 0)))
    raw = 3 * (1 - terms[0::2]) + (1 - terms[1::2])
    keys = np.where(raw > 4, (8 - raw) | 8, raw).astype(np.uint8)
    decoded = np.where(keys & 8, 8 - (keys & 7), keys).astype(np.int8)
    assert np.array_equal(decoded, raw)
    assert np.array_equal(1 - decoded // 3, terms[0::2])
    assert np.array_equal(1 - decoded % 3, terms[1::2])

    exact = acts.astype(np.int64) @ weights.astype(np.int64)
    if fmt == "fp32":
        # Every intermediate sum is exactly representable at scale 2^-8.
        assert k * 128 < 2**24
        x = (acts.astype(np.float32) / 256).astype("<f4")
        expected = (exact.astype(np.float32) / 256).astype("<f4")
    else:
        x = acts
        expected = exact.astype("<i4")
    files = {"x": x.tobytes(), "w2": packed.tobytes(), "keys": keys.tobytes(),
             "expected": expected.tobytes(), "ternary": weights.tobytes()}
    directory.mkdir(parents=True, exist_ok=True)
    for name in ("x", "w2", "keys"):
        (directory / name).write_bytes(files[name])
    return files, {name + "_sha256": digest(data) for name, data in files.items()}, int(np.count_nonzero(weights == 0))


def command(args, log, timeout):
    with log.open("wb") as stream:
        result = subprocess.run([str(x) for x in args], stdout=stream, stderr=subprocess.STDOUT, timeout=timeout)
    if result.returncode:
        raise RuntimeError(log.read_text(errors="replace")[-4500:])


def simulator(build, rtl, design):
    driver = HERE / f"{design}_driver.cpp"
    top = "KUBenchmark" if design == "ku" else "LUMIXEDExample"
    inputs = sorted(rtl.glob("*.sv")) + sorted(rtl.glob("*.v"))
    if not inputs:
        raise FileNotFoundError(f"No RTL in {rtl}")
    hashes = {p.name: digest(p.read_bytes()) for p in inputs}
    tag = rtl.parent.name + "-" + rtl.name
    directory = build / "simulators" / tag
    directory.mkdir(parents=True, exist_ok=True)
    source_key = digest((driver.read_bytes() + (HERE / "bench_io.hpp").read_bytes() +
                         json.dumps(hashes, sort_keys=True).encode()))
    signature = directory / "signature.json"
    executable = directory / "obj/VBench"
    if not (signature.exists() and executable.exists() and json.loads(signature.read_text()) == source_key):
        # A mounted worktree can report timestamps coarser than the build filesystem.
        # Force recompilation of the host driver whenever the content key changes.
        (directory / "obj" / f"{driver.stem}.o").unlink(missing_ok=True)
        command(["verilator", "--cc", "--exe", "--build", "--timing", "--assert",
                 "-Wno-fatal", "--top-module", top, "--prefix", "VBench",
                 "--Mdir", directory / "obj", "-j", "1", "-CFLAGS", "-O2 -std=c++17",
                 *inputs, driver], directory / "build.log", 1200)
        signature.write_text(json.dumps(source_key))
    return executable, digest(executable.read_bytes()), source_key, hashes


def check_output(actual, expected, fmt):
    if len(actual) != len(expected):
        raise RuntimeError(f"Output size {len(actual)} != {len(expected)}")
    dtype = "<f4" if fmt == "fp32" else "<i4"
    a, e = (np.frombuffer(payload, dtype=dtype) for payload in (actual, expected))
    if not np.all(np.isfinite(a)):
        raise RuntimeError("Nonfinite output in finite acceptance case")
    mismatch = int(np.count_nonzero(a != e))
    return mismatch, int(np.count_nonzero(a.view("<u4") != e.view("<u4"))), float(np.max(np.abs(a-e)))


def execute(build, case, engine, fmt, dist):
    tag, r, k, n = case
    directory = build / "fixtures" / f"{tag}-{r}-{k}-{n}-{fmt}-{dist}"
    files, hashes, zeros = fixture(directory, r, k, n, fmt, dist)
    fields = dict(engine=engine, format=fmt, workload=tag, r=r, k=k, n=n, distribution=dist,
                  zeros=zeros, logical_macs=r*k*n, outputs=r*n, **hashes)
    try:
        if engine.startswith("ku"):
            design, l, j, tile_n = "ku", int(engine[-1]), 4, 8 if k == 17 else 32
            rtl = build / "ku-rtl" / f"{fmt}-{k}-{tile_n}-{l}-{j}"
            args = [r, k, n, tile_n, l, j, 4 if fmt == "fp32" else 1, directory/"x", directory/"keys"]
            fields.update(l=l, keys_per_table=j, col_tile=tile_n, peak_scalar_terms=2*l*j)
        else:
            design, geometry, latency = engine.split("-")
            b, rf, ys = GEOMETRIES[geometry]
            rtl = build / f"lumixed-{geometry}-{fmt}/rtl"
            args = [r, k, n, b, rf, ys, 32 if fmt == "fp32" else 8, latency, directory/"x", directory/"w2"]
            fields.update(b=b, rf=rf, ys=ys, peak_scalar_terms=b*min(r, ys))
        exe, binary_sha, rtl_driver_hash, rtl_hashes = simulator(build, rtl, design)
        fields.update(simulator_sha256=binary_sha, rtl_driver_key=rtl_driver_hash)
        output = directory / f"{engine}.output"
        log = directory / f"{engine}.log"
        command([exe, *args, output], log, 300)
        lines = log.read_text().splitlines()
        counters = json.loads(next(line for line in reversed(lines) if line.startswith("{")))
        if design == "ku":
            expected_retire = r * ((n + tile_n - 1) // tile_n) * ((k + 2*l - 1) // (2*l)) * (tile_n // j)
            if counters["retire_cycles"] != expected_retire:
                raise RuntimeError(f"Retired {counters['retire_cycles']} column groups, expected {expected_retire}")
        actual = output.read_bytes()
        mismatches, bit_mismatches, max_abs = check_output(actual, files["expected"], fmt)
        fields.update(output_sha256=digest(actual), rtl_files=len(rtl_hashes), **counters,
                      mismatches=mismatches, bit_mismatches=bit_mismatches, max_abs=max_abs)
        fields["status"] = "PASS" if mismatches == 0 else "FAIL"
        if mismatches:
            fields["diagnostic"] = f"{mismatches}/{r*n} outputs differ"
    except (RuntimeError, ValueError, OSError, StopIteration, subprocess.TimeoutExpired) as error:
        # Keep paths and raw tool output in the private logs. Publication uses a short category.
        fields["status"] = "ERROR"
        fields["diagnostic"] = type(error).__name__
        print(str(error), flush=True)
    print(f"{engine} {fmt} {tag} R{r} {dist}: {fields['status']} {fields.get('cycles','')}", flush=True)
    return fields


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="directory with the elaborated RTL")
    parser.add_argument("--format", choices=["int", "fp32"], required=True)
    parser.add_argument("--engine", action="append", required=True)
    parser.add_argument("--suite", choices=["smoke", "qwen", "sensitivity"], required=True)
    parser.add_argument("--workload", choices=SHAPES, action="append", help="repeat to select Qwen projections")
    parser.add_argument("--csv", type=Path, required=True)
    args = parser.parse_args()
    build = args.out.resolve()
    if args.suite == "smoke":
        cases = [("tail", r, 17, n, dist) for r, n in [(1, 7), (4, 9)]
                 for dist in ["balanced", "zeros", "signs"]]
    else:
        cases = [(shape, r, *dimensions, "balanced") for shape, dimensions in SHAPES.items() for r in (1, 4)]
        if args.suite == "sensitivity":
            cases = [("KV", r, 1024, 1024, "zero_heavy") for r in (1, 4)]
    if args.workload:
        cases = [case for case in cases if case[0] in args.workload]
        if not cases:
            parser.error("The workload filter did not match the selected suite")
    rows = []
    for case in cases:
        for engine in args.engine:
            rows.append(execute(build, case[:4], engine, args.format, case[4]))
        args.csv.parent.mkdir(parents=True, exist_ok=True)
        with args.csv.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(dict.fromkeys(key for row in rows for key in row)))
            writer.writeheader()
            writer.writerows(rows)
    print(dict(Counter(row["status"] for row in rows)), flush=True)
    return int(any(row["status"] != "PASS" for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
