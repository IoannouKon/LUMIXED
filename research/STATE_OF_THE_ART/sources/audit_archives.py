"""Verify archive summaries against raw evidence and regenerate local data tables."""
import csv
import hashlib
import io
import json
import re
import sys
import tarfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HARDWARE = ROOT / "Hardware_Estimation"
VERIFY = ROOT / "verification"
SWEEPS = [
    ("Rounded_Pipelined_ID8_Sweep", "OFF", "c1d7d78e43f8d46fd08f0ad29afcbe26eb1ca2f9"),
    ("Rounded_Scaled_ID8_Sweep", "ON", "a6c24594e8198d00558e76a66256ac9cecf23bf1"),
    ("Gemmini_Baseline_ID8", "OFF", "See archive source_sha256.json"),
]


def read_csv(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def csv_text(rows):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue()


def member(archive, name):
    with archive.extractfile(name) as stream:
        return stream.read().decode("utf-8", errors="replace")


def field(report, name):
    pattern = r"^\s*\|\s*" + re.escape(name) + r"\s*\|\s*([^|]+)"
    return re.search(pattern, report, re.M).group(1).strip()


def full_results():
    performance, scale, audit = [], [], {}
    input_hashes = {}
    for setting, suffix in [("OFF", "UNSCALED"), ("ON", "GROUP_SCALED")]:
        directory = VERIFY / f"QWEN_RESULTS_{suffix}"
        with tarfile.open(directory / "logs/provenance.tar.gz") as archive:
            metadata = json.loads(member(archive, "provenance.json"))
        source = f"verification/{directory.name}"
        stages = read_csv(directory / "matmul_stage_cycles.csv")
        totals = read_csv(directory / "total_cycles.csv")
        audit[setting] = {
            "revision": metadata["commit"],
            "jar_sha256": metadata["current_jar_sha256"],
            "tests": len(stages),
            "exact_matches": sum(int(row["exact_matches"]) for row in stages),
        }
        for row in stages:
            assert row["result"] == "PASS" and row["bit_mismatches"] == "0", row
        cases = {row["configuration"] for row in stages}
        for case in cases:
            with tarfile.open(directory / "logs" / case / "evidence.tar.gz") as archive:
                for row in (r for r in stages if r["configuration"] == case):
                    prefix = f'W{row["weight_bits"]}_{row["projection"]}'
                    raw = json.loads(member(archive, f"{prefix}/result.json"))
                    assert raw["guards"] == "PASS" and raw["result"] == "PASS"
                    assert raw["simulator_exit"] == 0 and raw["bit_mismatches"] == 0
                    for col in ["elements", "exact_matches", "input_sha256", "weights_sha256",
                                "expected_sha256", "output_sha256"]:
                        assert str(raw[col]) == row[col], (case, prefix, col)
                    for name, value in raw["cycles"].items():
                        assert str(value) == row[name], (case, prefix, name)
                    for kind in ["output", "expected"]:
                        with archive.extractfile(f"{prefix}/{kind}.bin") as payload:
                            assert hashlib.sha256(payload.read()).hexdigest() == raw[f"{kind}_sha256"]
                    inputs = (raw["input_sha256"], raw["weights_sha256"])
                    assert input_hashes.setdefault((case, prefix), inputs) == inputs
        audit[setting]["raw_cases_checked"] = len(stages)
        for row in totals:
            subset = [r for r in stages if (r["configuration"], r["weight_bits"]) ==
                      (row["configuration"], row["weight_bits"])]
            assert len(subset) == 5
            assert sum(int(r["occurrences"]) for r in subset) == 196
            operations = sum(
                int(r["occurrences"]) * int(r["R"]) * int(r["K"]) * int(r["N"]) for r in subset
            )
            for col in ["load_x", "generate_brams", "load_w_and_select", "store_o", "total"]:
                summary_key = "estimated_cycles" if col == "total" else col
                assert sum(int(r[col]) * int(r["occurrences"]) for r in subset) == int(row[summary_key]), row
            assert sum(int(row[k]) for k in ["load_x", "generate_brams", "load_w_and_select", "store_o"]) == int(row["estimated_cycles"])
            cycles = int(row["estimated_cycles"])
            performance.append(dict(
                design="LUMIXED", configuration=row["configuration"], scaling=setting,
                dma_id=row["DMA_ID"], arithmetic="Exact", weights_bits=row["weight_bits"],
                active_cycles=cycles, invocation_cycles="Not Reported",
                logical_macs=operations, logical_macs_per_active_cycle=round(operations / cycles, 6),
                build_share_pct=round(100 * int(row["generate_brams"]) / cycles, 4),
                weight_select_share_pct=round(100 * int(row["load_w_and_select"]) / cycles, 4),
                boundary="196 weighted projection calls; Verilator active FSM",
                source_revision=metadata["commit"], source=f"{source}/total_cycles.csv; matmul_stage_cycles.csv",
            ))
    assert audit["ON"] == audit["OFF"]
    for a, b in zip(
        sorted((p for p in performance if p["scaling"] == "OFF"), key=lambda p: (p["configuration"], p["weights_bits"])),
        sorted((p for p in performance if p["scaling"] == "ON"), key=lambda p: (p["configuration"], p["weights_bits"])),
    ):
        assert (a["configuration"], a["weights_bits"]) == (b["configuration"], b["weights_bits"])
        scale.append(dict(configuration=a["configuration"], weight_bits=a["weights_bits"],
                          off_cycles=a["active_cycles"], on_cycles=b["active_cycles"],
                          delta_pct=round(100 * (b["active_cycles"] / a["active_cycles"] - 1), 4)))
    operations = performance[0]["logical_macs"]
    gem_path = "verification/GEMMINI_EDITED_QWEN_W8/projection_estimates.csv"
    for row in read_csv(ROOT / gem_path):
        cycles = int(row["estimated_196_projection_active_cycles"])
        performance.append(dict(
            design="Edited Gemmini", configuration=row["configuration"], scaling="OFF",
            dma_id=16, arithmetic="Tiled FP32", weights_bits=8, active_cycles=cycles,
            invocation_cycles=row["estimated_196_projection_invocation_cycles"],
            logical_macs=operations, logical_macs_per_active_cycle=round(operations / cycles, 6),
            build_share_pct="N/A", weight_select_share_pct="N/A",
            boundary="196 weighted projection calls; Verilator union of controller busy states",
            source_revision="See verification/GEMMINI_EDITED_QWEN_W8/build_provenance.json", source=gem_path,
        ))
    return performance, scale, audit


def ppa_results():
    resources, power = [], []
    for suite, scaling, revision in SWEEPS:
        directory = HARDWARE / suite
        with tarfile.open(directory / "reports.tar.gz") as archive:
            for row in read_csv(directory / "results.csv"):
                design = row.get("case") or row["design"]
                base = next(n.rsplit("/", 1)[0] for n in archive.getnames()
                            if f"/{design}/" in f"/{n}" and n.endswith("/utilization_post_route.rpt"))
                util = member(archive, f"{base}/utilization_post_route.rpt")
                watts = member(archive, f"{base}/power_post_route_vectorless.rpt")
                timing = member(archive, f"{base}/timing_post_route.rpt")
                units = {key: int(field(util, label)) for key, label in [
                    ("lut_total", "CLB LUTs"), ("ff", "CLB Registers"), ("dsp", "DSPs"),
                    ("bram36", "RAMB36/FIFO*"), ("bram18", "RAMB18"), ("uram", "URAM"),
                ]}
                assert all(units[key] == int(row[key]) for key in units), (design, units)
                wo = {}
                for key, label in [("dynamic", "Dynamic (W)"), ("static", "Device Static (W)"),
                                   ("total", "Total On-Chip Power (W)")]:
                    wo[key + "_w"] = float(field(watts, label))
                    assert wo[key + "_w"] == float(row.get(key + "_w") or row[key + "_power_w"]), design
                summary = re.search(r"Design Timing Summary", timing)
                wns, _, _, _, whs = re.search(
                    r"^\s*(-?\d+\.\d+)\s+(-?\d+\.\d+)\s+(\d+)\s+(\d+)\s+(-?\d+\.\d+)",
                    timing[summary.end():], re.M
                ).groups()
                assert float(wns) == float(row.get("worst_setup_slack_ns") or row["setup_slack_ns"]), design
                assert float(whs) == float(row.get("worst_hold_slack_ns") or row["hold_slack_ns"]), design
                gemmini = suite.startswith("Gemmini")
                archive_path = f"Hardware_Estimation/{suite}/reports.tar.gz"
                common = dict(design="Edited Gemmini" if gemmini else "LUMIXED", configuration=design,
                              scaling=scaling, dma_id=8, part="xcu250-figd2104-2-e",
                              tool="Vivado 2023.2", clock_constraint_mhz=50, status=row["status"],
                              source_revision=revision)
                resources.append(dict(
                    **common, scope="OOC core and different boundary" if gemmini else "Registered wrapper",
                    **units, setup_slack_ns=wns, hold_slack_ns=whs,
                    setup_estimate_mhz=round(1000 / (20 - float(wns)), 3), source=archive_path,
                    utilization_member=f"{base}/utilization_post_route.rpt",
                    timing_member=f"{base}/timing_post_route.rpt",
                ))
                power.append(dict(
                    **common, **wo, confidence=field(watts, "Confidence Level"),
                    power_method="Post-route vectorless estimate", workload_energy_j="Not Reported",
                    source=archive_path, member=f"{base}/power_post_route_vectorless.rpt",
                ))
    return resources, power


def main():
    performance, scale, audit = full_results()
    resources, power = ppa_results()
    generated = {
        "tables/performance.csv": csv_text(performance),
        "tables/scaling_overhead.csv": csv_text(scale),
        "tables/hardware_resources.csv": csv_text(resources),
        "tables/power_and_energy.csv": csv_text(power),
        "sources/archive_audit.json": json.dumps(audit, indent=2) + "\n",
    }
    if "--stdout" in sys.argv:
        print(json.dumps(generated))
    else:
        for relative, contents in generated.items():
            (HERE.parent / relative).write_text(contents, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
