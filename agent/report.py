"""Readable Markdown incident report generated from assessment.json + evidence.json."""
import json
from pathlib import Path


def _ids(x):
    return ", ".join(x) if x else "none cited"


def render(run_dir: Path) -> Path:
    run_dir = Path(run_dir)
    A = json.loads((run_dir / "assessment.json").read_text())
    a, u = A["assessment"], A["usage"]
    ev = json.loads((run_dir / "evidence.json").read_text())
    val = json.loads((run_dir / "validation.json").read_text()) if (run_dir / "validation.json").exists() else {}
    L = [f"# Incident report: case {a.get('case_id')}", "",
         f"- Investigation: `{A['investigation_id']}` ({A['label']})",
         f"- **Decision: {a.get('decision')}**" + (f", suspected class **{a['suspected_class']}**" if a.get("suspected_class") else ""),
         f"- Severity: {a.get('severity')}",
         f"- Validation: {'PASSED' if val.get('valid') else 'FAILED or not run'}; investigation {u['status']}",
         "", "## Key findings"]
    L += [f"- {f.get('claim')} [{_ids(f.get('evidence_ids'))}]" for f in a.get("key_findings", [])] or ["- none"]
    me = a.get("model_evidence") or {}
    L += ["", "## Model evidence",
          f"Explained class: {me.get('explained_class')}; output scale: {me.get('output_scale')} [{_ids(me.get('evidence_ids'))}]",
          f"- Supporting features: {', '.join(me.get('supporting_features', []) or []) or 'none'}",
          f"- Opposing features: {', '.join(me.get('opposing_features', []) or []) or 'none'}",
          "", "## Security interpretation"]
    for s in a.get("security_interpretation", []) or []:
        srcs = []
        for e in s.get("evidence_ids", []) or []:
            d = ev.get(e, {}).get("data", {})
            if d.get("passage_id"):
                srcs.append(f"{d['passage_id']}: {d.get('source_title')} ({d.get('url') or d.get('source')})")
        L.append(f"- {s.get('claim')} [{_ids(s.get('evidence_ids'))}; passages {_ids(s.get('passage_ids'))}]")
        L += [f"  - Source {x}" for x in srcs]
    L += ["", "## Alternative explanations"] + [f"- {x}" for x in a.get("alternative_explanations", []) or ["none given"]]
    L += ["", "## Uncertainty and limitations", f"- {a.get('confidence_note', '')}"] + [f"- {x}" for x in a.get("limitations", []) or []]
    L += ["", "## Recommended response", a.get("recommended_response", ""), "",
          "## Execution summary",
          f"Latency {u['latency_s']} s, {u['llm_calls']} LLM calls, {u['tool_calls']} tool calls, "
          f"{u['prompt_tokens']}+{u['completion_tokens']} tokens, peak memory {u['peak_memory_mb']} MB, stop: {u['stop_reason']}."]
    p = run_dir / "incident_report.md"
    p.write_text("\n".join(L), encoding="utf-8")
    return p
