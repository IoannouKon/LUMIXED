"""Audit completed rounded Rocket cross-checks against archived exact cycles."""
import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXACT = HERE.parents[2] / "verification" / "QWEN_RESULTS_UNSCALED" / "matmul_stage_cycles.csv"
STAGES = ["total", "load_x", "generate_brams", "load_w", "select_accumulate",
          "store_o", "load_w_and_select"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("accuracy_root", type=Path)
    args = parser.parse_args()
    root = args.accuracy_root
    scope = json.loads((root / "SIMULATION_SCOPE.json").read_text())
    with EXACT.open(newline="") as stream:
        baseline = {(row["configuration"], row["weight_bits"], row["projection"]): row
                    for row in csv.DictReader(stream)}
    out = []
    for case in sorted(scope["full_soc_supplementary_completed"]):
        directory = root / "runs" / "soc_crosscheck" / case
        raw_result = (directory / "result.json").read_bytes()
        result = json.loads(raw_result)
        assert result["result"] == "COMPLETE" and result["simulator_exit"] == 0
        assert result["mode"] == "unscaled" and result["DMA_ID"] == 8
        cfg = json.loads((directory / "configuration.json").read_text())
        assert cfg["ROUNDED_ACCUMULATION"] is True
        config = f'B{result["B"]}_RF{result["RF"]}_YS{result["YS"]}_ID8_R4'
        row = baseline[config, str(result["precision"]), result["case"]]
        for field in ["R", "K", "N", "input_sha256", "weights_sha256", "expected_sha256"]:
            assert str(result["metadata"][field]) == row[field], (case, field)
        command = (directory / "simulation.command.json").read_bytes()
        assert b"+dramsim" not in command
        log = (directory / "verilator.raw.log").read_bytes()
        counters = re.findall(rb"BENCH_CYCLES ([\x20-\x7e]+)", log)
        assert len(counters) == 1 and b"BENCH_GUARDS PASS" in log and b"BENCH_END" in log
        counter_line = counters[0].decode("ascii").strip()
        values = {key: int(value) for key, value in re.findall(r"(\w+)=(\d+)", counter_line)}
        assert set(values) == set(STAGES)
        comparison = {key: values[key] - int(row[key]) for key in STAGES}
        out.append(dict(
            case=case, occurrences=row["occurrences"], R=row["R"], K=row["K"], N=row["N"],
            exact_total=row["total"], rounded_total=values["total"],
            delta_total=comparison["total"], all_stages_equal=all(n == 0 for n in comparison.values()),
            **{f"delta_{key}": comparison[key] for key in STAGES if key != "total"},
            input_sha256=row["input_sha256"], weights_sha256=row["weights_sha256"],
            exact_reference_sha256=row["expected_sha256"], rounded_sim_sha256=result["cache_key"]["sim"],
            harness_sha256=result["cache_key"]["harness"],
            rounded_counters=counter_line,
            rounded_raw_log_sha256=hashlib.sha256(log).hexdigest(),
            rounded_result_json_sha256=hashlib.sha256(raw_result).hexdigest(),
            rounded_command_json_sha256=hashlib.sha256(command).hexdigest(),
        ))
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(out[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(out)
    print(stream.getvalue(), end="")


if __name__ == "__main__":
    main()
