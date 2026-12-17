"""Run the agent on a fixed list of held-out cases and compute Part 4 metrics.

  python evaluate.py --cases eval_cases.txt --tag baseline
  python evaluate.py --cases eval_cases.txt --tag efficient --model qwen3:1.7b --compact
  python evaluate.py --cases eval_cases.txt --tag diag_noshap --disable-tool explain_prediction

Labels are read from artifacts/labels_hidden.csv here, AFTER the agent has finished; the agent
and its tools never open that file. Insufficient-evidence decisions are counted as abstentions:
they are reported as coverage and are scored as wrong in the "all cases" accuracy.
"""
import argparse
import csv
import json
import time
from pathlib import Path

import pandas as pd
from sklearn.metrics import accuracy_score, f1_score

from agent.config import Config
from agent.harness import Agent
from agent.report import render
from agent.validate import validate


def energy_summary(df):
    """Per-batch energy from the per-investigation CodeCarbon readings (sum of cases).
    Time between cases (validation, report rendering, tracker start-up) is outside the boundary."""
    if "energy_kwh" not in df or df.energy_kwh.isna().all():
        return {"energy_measurement": "not measured"}
    e = df.energy_kwh.dropna()
    first = df.dropna(subset=["energy_kwh"]).iloc[0]
    return {
        "energy_cases_measured": int(len(e)),
        "energy_kwh_batch_total": round(e.sum(), 9),
        "energy_kwh_per_case_mean": round(e.mean(), 9), "energy_kwh_per_case_std": round(e.std(), 9),
        "energy_kwh_per_case_min": round(e.min(), 9), "energy_kwh_per_case_max": round(e.max(), 9),
        "cpu_energy_kwh_batch": round(df.cpu_energy_kwh.sum(), 9), "ram_energy_kwh_batch": round(df.ram_energy_kwh.sum(), 9),
        "energy_cpu_modes_seen": sorted(df.energy_cpu_mode.dropna().unique().tolist()),
        "energy_measurement": "; ".join(sorted(df.energy_measurement.dropna().unique())),
        "energy_cpu_model": first.energy_cpu_model, "energy_cpu_tdp_w": first.energy_cpu_tdp_w,
        "energy_tracking_mode": first.energy_tracking_mode,
        "energy_method": "CodeCarbon OfflineEmissionsTracker, tracking_mode=machine, one tracker per investigation "
                         "(includes the Ollama LLM process and any other load on the machine)",
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", required=True, help="text file, one case_id per line")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--model"); ap.add_argument("--compact", action="store_true")
    ap.add_argument("--mock", action="store_true"); ap.add_argument("--disable-tool", action="append")
    ap.add_argument("--energy", action="store_true", help="kept for compatibility: energy is now measured per case by default")
    ap.add_argument("--no-energy", action="store_true", help="turn off CodeCarbon energy measurement")
    a = ap.parse_args()

    cfg = Config()
    if a.model: cfg.llm_model = a.model
    if a.compact: cfg.compact_observations = True
    if a.mock: cfg.llm_backend = "mock"
    if a.disable_tool: cfg.disabled_tools = tuple(a.disable_tool)
    if a.no_energy: cfg.measure_energy = False
    label = "diagnostic" if cfg.disabled_tools else "standard"
    case_ids = [l.strip() for l in open(a.cases) if l.strip()]
    agent = Agent(cfg)
    benign = agent.tools.meta.get("benign_class", "Benign")

    t0 = time.perf_counter()
    rows = []
    for cid in case_ids:
        trace, final, usage = agent.investigate(cid, label=label)
        v = validate(trace.dir); render(trace.dir)
        dec = final.get("decision")
        pred = benign if dec == "benign" else (final.get("suspected_class") or "attack-unspecified") if dec == "attack" else "ABSTAIN"
        rows.append({"case_id": cid, "investigation_id": trace.investigation_id, "decision": dec, "pred": pred,
                     "valid": v["valid"], "tools_complete": v["all_required_tools_completed"],
                     "resolution_rate": v["evidence_resolution_rate"], "auto_unsupported_rate": v["auto_unsupported_claim_rate"],
                     **usage})
        e = usage.get("energy_kwh")
        print(cid, dec, pred, usage["latency_s"], "s", f"{e * 1000:.3f} Wh" if e is not None else "energy n/a")
    batch_s = time.perf_counter() - t0

    df = pd.DataFrame(rows)
    labels = pd.read_csv(cfg.artifacts_dir / "labels_hidden.csv", dtype=str)
    df = df.merge(labels, on="case_id", how="left")
    covered = df[df.pred != "ABSTAIN"]
    y_true, y_pred = df.true_class, df.pred
    summary = {
        "tag": a.tag, "model": agent.llm.model, "compact": cfg.compact_observations, "label": label, "n_cases": len(df),
        "coverage": round(len(covered) / len(df), 3),
        "abstention_rate": round(1 - len(covered) / len(df), 3),
        "accuracy_all_cases_abstain_as_wrong": round(accuracy_score(y_true, y_pred), 3),
        "macro_f1_all_cases": round(f1_score(y_true, y_pred, average="macro", labels=sorted(labels.true_class.unique())), 3),
        "accuracy_on_covered": round(accuracy_score(covered.true_class, covered.pred), 3) if len(covered) else None,
        "false_positive_rate": round(((df.true_class == benign) & (df.decision == "attack")).sum() / max((df.true_class == benign).sum(), 1), 3),
        "tools_complete_rate": round(df.tools_complete.mean(), 3),
        "mean_evidence_resolution": round(df.resolution_rate.dropna().mean(), 3),
        "mean_auto_unsupported_claim_rate": round(df.auto_unsupported_rate.dropna().mean(), 3),
        "mean_latency_s": round(df.latency_s.mean(), 2), "std_latency_s": round(df.latency_s.std(), 2),
        "mean_prompt_tokens": round(df.prompt_tokens.mean(), 1), "mean_completion_tokens": round(df.completion_tokens.mean(), 1),
        "mean_llm_calls": round(df.llm_calls.mean(), 2), "mean_tool_calls": round(df.tool_calls.mean(), 2),
        "max_peak_memory_mb": df.peak_memory_mb.max(), "batch_seconds": round(batch_s, 1),
        **energy_summary(df),
    }
    out = Path(cfg.runs_dir) / f"eval_{a.tag}"
    out.mkdir(parents=True, exist_ok=True)
    df.to_csv(out / "per_case.csv", index=False)
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str))
    print(json.dumps(summary, indent=2, default=str))


if __name__ == "__main__":
    main()
