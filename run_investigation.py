"""Command-line entry point.

  python run_investigation.py --list-cases
  python run_investigation.py --case-id C0007                      # baseline qwen3:4b
  python run_investigation.py --case-id C0007 --model qwen3:1.7b --compact   # efficient config
  python run_investigation.py --case-id C0007 --disable-tool explain_prediction   # diagnostic
  python run_investigation.py --rerun runs/INV-...                 # rerun a saved investigation
  python run_investigation.py --case-id C0007 --mock               # harness smoke test, no LLM
"""
import argparse
import json
from pathlib import Path

from agent.config import Config
from agent.harness import Agent
from agent.report import render
from agent.validate import validate


def build_config(a) -> Config:
    cfg = Config()
    if a.model: cfg.llm_model = a.model
    if a.mock: cfg.llm_backend = "mock"
    if a.compact: cfg.compact_observations = True
    if a.disable_tool: cfg.disabled_tools = tuple(a.disable_tool)
    if a.no_energy: cfg.measure_energy = False
    return cfg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case-id")
    ap.add_argument("--model")
    ap.add_argument("--mock", action="store_true")
    ap.add_argument("--compact", action="store_true")
    ap.add_argument("--disable-tool", action="append")
    ap.add_argument("--rerun")
    ap.add_argument("--no-energy", action="store_true", help="turn off CodeCarbon energy measurement")
    ap.add_argument("--list-cases", action="store_true")
    a = ap.parse_args()

    if a.rerun:
        start = json.loads(open(Path(a.rerun) / "trace.jsonl", encoding="utf-8").readline())
        c = start["config"]
        a.case_id = start["case_id"]
        a.model = c["llm_model"]; a.mock = c["llm_backend"] == "mock"
        a.compact = c["compact_observations"]; a.disable_tool = c["disabled_tools"] or None
        print(f"Rerunning {start['investigation_id']} (case {a.case_id}, model {a.model})")

    cfg = build_config(a)
    if a.list_cases:
        import pandas as pd
        from agent.tools import Toolbox
        tb = Toolbox(cfg)
        print(tb.cases.groupby("case_id").size().rename("n_records").to_string())
        return
    if not a.case_id:
        ap.error("--case-id or --rerun required")

    label = "diagnostic:disabled=" + ",".join(cfg.disabled_tools) if cfg.disabled_tools else "standard"
    agent = Agent(cfg)
    trace, final, usage = agent.investigate(a.case_id, label=label)
    for c in trace.calls:
        print(f"  {c['call_id']:>4} {c['tool']:<20} {c['status']:<12} {c['duration_s']:>7}s  evidence={c['evidence_ids']}")
    v = validate(trace.dir)
    render(trace.dir)
    print(json.dumps({"decision": final.get("decision"), "suspected_class": final.get("suspected_class"),
                      "validation_valid": v["valid"], "errors": v["errors"], **usage}, indent=2))
    print(f"Outputs in {trace.dir}")


if __name__ == "__main__":
    main()
