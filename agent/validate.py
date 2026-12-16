"""Structural validation of one investigation (Part 3.1).

Checks:
  1. every required tool has >= 1 successful call in trace.jsonl
  2. every evidence ID cited in the assessment resolves to a stored result
  3. every passage ID cited was actually returned by retrieve_knowledge
  4. stored result files still match their SHA-256 in the trace (not edited afterwards)
  5. numbers quoted in a claim appear in the evidence that claim cites (automatic
     unsupported-number check; factual support still needs a manual audit)
  6. cached results are flagged with their origin
"""
import hashlib
import json
import re
from pathlib import Path

REQUIRED = ("inspect_traffic", "run_detector", "explain_prediction", "retrieve_knowledge")
NUM = re.compile(r"-?\d+(?:\.\d+)?")


def _claims(a):
    for f in a.get("key_findings", []) or []:
        yield "key_findings", f.get("claim", ""), f.get("evidence_ids", []) or []
    me = a.get("model_evidence") or {}
    if me:
        yield "model_evidence", " ".join(map(str, me.get("supporting_features", []) + me.get("opposing_features", []))), me.get("evidence_ids", []) or []
    for s in a.get("security_interpretation", []) or []:
        yield "security_interpretation", s.get("claim", ""), s.get("evidence_ids", []) or []


def _numbers_in(obj):
    out = set()
    for n in NUM.findall(json.dumps(obj)):
        try:
            out.add(round(float(n), 2))
        except ValueError:
            pass
    return out


def validate(run_dir: Path, required=REQUIRED):
    run_dir = Path(run_dir)
    calls = [json.loads(l) for l in open(run_dir / "trace.jsonl", encoding="utf-8")]
    tool_calls = [c for c in calls if c["type"] == "tool_call"]
    evidence = json.loads((run_dir / "evidence.json").read_text())
    a = json.loads((run_dir / "assessment.json").read_text())["assessment"]
    report = {"run_dir": str(run_dir), "errors": [], "warnings": []}

    ok_tools = {c["tool"] for c in tool_calls if c["status"] == "ok"}
    report["required_tools_completed"] = {t: t in ok_tools for t in required}
    report["all_required_tools_completed"] = all(report["required_tools_completed"].values())
    if not report["all_required_tools_completed"] and a.get("decision") != "insufficient_evidence":
        report["errors"].append("decision given although required tools did not all succeed")

    for c in tool_calls:
        if c.get("result_file"):
            h = hashlib.sha256((run_dir / c["result_file"]).read_bytes()).hexdigest()
            if h != c["result_sha256"]:
                report["errors"].append(f"{c['call_id']}: result file modified after execution")
        if c.get("cached") and not c.get("cache_origin"):
            report["errors"].append(f"{c['call_id']}: cached result without origin")

    cited, unresolved = [], []
    returned_passages = {e["data"].get("passage_id") for e in evidence.values() if e["tool"] == "retrieve_knowledge"}
    n_claims = n_unsupported_num = n_uncited = 0
    claim_rows = []
    for section, text, eids in _claims(a):
        n_claims += 1
        cited += eids
        bad = [e for e in eids if e not in evidence]
        unresolved += bad
        if not eids:
            n_uncited += 1
        nums_claim = {round(float(n), 2) for n in NUM.findall(text)}
        nums_ev = set().union(*[_numbers_in(evidence[e]["data"]) for e in eids if e in evidence]) if eids else set()
        missing_nums = sorted(n for n in nums_claim if n not in nums_ev)
        if missing_nums:
            n_unsupported_num += 1
        claim_rows.append({"section": section, "claim": text, "evidence_ids": eids,
                           "unresolved_ids": bad, "numbers_not_in_cited_evidence": missing_nums})
    for s in a.get("security_interpretation", []) or []:
        for pid in s.get("passage_ids", []) or []:
            if pid not in returned_passages:
                report["errors"].append(f"passage {pid} cited but never retrieved")
    if unresolved:
        report["errors"].append(f"unresolved evidence IDs: {sorted(set(unresolved))}")

    report.update({
        "n_cited_evidence_ids": len(cited),
        "evidence_resolution_rate": round(1 - len(unresolved) / len(cited), 3) if cited else None,
        "n_claims": n_claims, "claims_without_citation": n_uncited,
        "claims_with_numbers_not_in_cited_evidence": n_unsupported_num,
        "auto_unsupported_claim_rate": round((n_uncited + n_unsupported_num) / n_claims, 3) if n_claims else None,
        "claims": claim_rows,
        "valid": not report["errors"],
    })
    (run_dir / "validation.json").write_text(json.dumps(report, indent=2))
    return report
