"""Execution trace and evidence store.

Every tool call is written to trace.jsonl the moment it finishes (not reconstructed afterwards).
Each returned observation gets an evidence ID like "E2.1" (call 2, item 1) and the full result
is saved under results/<call_id>.json so it can be inspected later.
"""
import hashlib
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Trace:
    def __init__(self, runs_dir: Path, case_id: str, investigation_id: str | None = None, label: str = "standard"):
        self.investigation_id = investigation_id or f"INV-{datetime.now():%Y%m%d-%H%M%S}-{uuid.uuid4().hex[:6]}"
        self.case_id = case_id
        self.label = label  # "standard" or "diagnostic:<what was removed>"
        self.dir = Path(runs_dir) / self.investigation_id
        (self.dir / "results").mkdir(parents=True, exist_ok=True)
        self.trace_path = self.dir / "trace.jsonl"
        self.evidence: dict[str, dict] = {}   # evidence_id -> {"call_id", "tool", "data"}
        self.calls: list[dict] = []
        self._n = 0

    # ---------- low level ----------
    def write(self, record: dict):
        record = {"investigation_id": self.investigation_id, "case_id": self.case_id,
                  "timestamp": _now(), **record}
        with open(self.trace_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, default=str) + "\n")

    # ---------- tool calls ----------
    def record_tool_call(self, tool: str, args: dict, status: str, started: float, result=None,
                         error: str | None = None, cached_from: str | None = None):
        """Register one tool execution. `result` must be {"items": [ {...}, ... ], ...extra}."""
        self._n += 1
        call_id = f"C{self._n}"
        duration = round(time.perf_counter() - started, 4)
        evidence_ids = []
        result_file = None
        if status == "ok" and result is not None:
            for k, item in enumerate(result.get("items", []), start=1):
                eid = f"E{self._n}.{k}"
                item["evidence_id"] = eid
                self.evidence[eid] = {"call_id": call_id, "tool": tool, "data": item}
                evidence_ids.append(eid)
            result_file = self.dir / "results" / f"{call_id}.json"
            payload = json.dumps(result, default=str, indent=1)
            result_file.write_text(payload, encoding="utf-8")
        rec = {
            "type": "tool_call", "call_id": call_id, "tool": tool, "arguments": args,
            "status": status, "duration_s": duration, "error": error,
            "evidence_ids": evidence_ids,
            "result_file": str(result_file.relative_to(self.dir)) if result_file else None,
            "result_sha256": hashlib.sha256(result_file.read_bytes()).hexdigest() if result_file else None,
            "cached": cached_from is not None, "cache_origin": cached_from,
        }
        self.calls.append(rec)
        self.write(rec)
        return call_id, evidence_ids

    def record_llm_call(self, step: int, prompt_tokens: int, completion_tokens: int, duration: float,
                        raw_output: str, parsed_ok: bool):
        self.write({"type": "llm_call", "step": step, "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens, "duration_s": round(duration, 3),
                    "parsed_ok": parsed_ok, "raw_output": raw_output})

    def record_event(self, kind: str, **data):
        self.write({"type": kind, **data})

    def save_json(self, name: str, obj):
        p = self.dir / name
        p.write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")
        return p
