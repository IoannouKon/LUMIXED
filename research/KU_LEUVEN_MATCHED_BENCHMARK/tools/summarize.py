"""Join only matched Qwen-shaped cases with complete reference verification."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

OCCURRENCES = {"Q": 28, "KV": 56, "O": 28, "GateUp": 56, "Down": 28}
PAIRS = [
    ("int-qwen.csv", "ku2", "lumixed-compact-1"),
    ("int-qwen.csv", "ku4", "lumixed-wide-1"),
    ("fp32-qwen.csv", "ku2", "lumixed-compact-1"),
]


def load(path):
    if not path.is_file():
        return []
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def write(path, rows):
    if not rows:
        raise ValueError(f"No valid rows for {path.name}")
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, required=True)
    args = parser.parse_args()
    pairs, weighted, failures = [], [], []
    for name, ku, lm in PAIRS:
        rows = load(args.results / name)
        index = {(r["engine"], r["workload"], r["r"]): r for r in rows}
        assert len(index) == len(rows)
        for r in ("1", "4"):
            group = []
            for shape, count in OCCURRENCES.items():
                a = index.get((ku, shape, r), {})
                b = index.get((lm, shape, r), {})
                if a.get("status") != "PASS" or b.get("status") != "PASS":
                    failures.append([name, ku, lm, r, shape, a.get("status"), b.get("status")])
                    continue
                for field in ("format", "r", "k", "n", "distribution", "x_sha256",
                              "ternary_sha256", "expected_sha256", "logical_macs"):
                    assert a[field] == b[field], field
                macs = int(a["logical_macs"])
                ku_ticks, lm_ticks = int(a["cycles"]), int(b["cycles"])
                lm_peak, ku_peak = int(b["peak_scalar_terms"]), int(a["peak_scalar_terms"])
                nonselect = int(b["window_without_selection"])
                ku_nonretire = int(a["core_cycles"]) - int(a["retire_cycles"])
                assert ku_nonretire >= 0 and nonselect >= 0
                row = dict(
                    format=a["format"], workload=shape, r=r, k=a["k"], n=a["n"], occurrences=count,
                    ku=ku, lumixed=lm, logical_macs=macs, ku_ticks=ku_ticks, lumixed_ticks=lm_ticks,
                    resident_cycle_ratio_lumixed_over_ku=round(lm_ticks/ku_ticks, 6),
                    ku_peak_terms=ku_peak, lumixed_active_peak_terms=lm_peak,
                    ku_resident_utilization_pct=round(100*macs/(ku_peak*ku_ticks), 4),
                    lumixed_resident_utilization_pct=round(100*macs/(lm_peak*lm_ticks), 4),
                    ku_build_serialized="overlapped", ku_reset_cycles=a["reset_cycles"],
                    ku_nonretiring_core_cycles=ku_nonretire, ku_readout_cycles=a["readout_cycles"],
                    ku_presented_input_bytes=int(a["activation_port_bytes"])+int(a["key_port_bits"])//8,
                    lumixed_reset_config_cycles=b["setup_cycles"], lumixed_controller_residue=b["unclassified_active"],
                    lumixed_load_x=b["load_x"], lumixed_build=b["generate"],
                    lumixed_select_with_pipe=b["select_with_pipe"], lumixed_no_selection_window=nonselect,
                    lumixed_store_output=b["store_output"],
                    lumixed_dma_beat_bytes=8*sum(int(b[key]) for key in ("dma_x_beats", "dma_w_beats", "dma_o_beats")),
                )
                group.append(row)
                pairs.append(row)
            if len(group) == len(OCCURRENCES):
                subtotal = lambda key: sum(x["occurrences"]*x[key] for x in group)
                ku_total, lm_total = subtotal("ku_ticks"), subtotal("lumixed_ticks")
                weighted.append(dict(format=group[0]["format"], r=r, ku=ku, lumixed=lm,
                                     logical_macs=subtotal("logical_macs"), ku_ticks=ku_total,
                                     lumixed_ticks=lm_total,
                                     resident_cycle_ratio_lumixed_over_ku=round(lm_total/ku_total, 6)))
    if pairs:
        write(args.results / "paired.csv", pairs)
    if weighted:
        write(args.results / "weighted.csv", weighted)
    coverage = {p.name: dict(Counter(r["status"] for r in load(p))) for p in sorted(args.results.glob("*.csv"))
                if p.stem not in ("weighted", "paired")}
    (args.results / "coverage.json").write_text(json.dumps({
        "verified_pair_rows": len(pairs), "complete_weighted_comparisons": len(weighted),
        "data": coverage, "excluded_pairs": failures,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
