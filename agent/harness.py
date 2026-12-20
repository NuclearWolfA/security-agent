"""ReAct-style harness (Yao et al., 2023): the LLM alternates thought -> action -> observation
and chooses tool order and arguments itself. The harness executes tools, enforces budgets,
logs everything to the trace, and refuses a final answer until required tools have succeeded
(or the budget is exhausted, in which case the outcome is marked incomplete)."""
import json
import threading
import time

import psutil

from .config import Config
from .llm import MockLLM, OllamaLLM
from .tools import TOOL_SPECS, Toolbox, ToolError
from .energy import EnergyMeter
from .trace import Trace

FINAL_SCHEMA = {
    "case_id": "str",
    "decision": "attack | benign | insufficient_evidence",
    "suspected_class": "str or null (only if supported)",
    "severity": "none | low | medium | high | unknown",
    "key_findings": [{"claim": "str with the exact numbers from evidence", "evidence_ids": ["E1.1"]}],
    "model_evidence": {"explained_class": "str", "output_scale": "str", "supporting_features": ["str"],
                       "opposing_features": ["str"], "evidence_ids": ["E3.1"]},
    "security_interpretation": [{"claim": "str", "passage_ids": ["KB-.."], "evidence_ids": ["E4.1"]}],
    "alternative_explanations": ["str"],
    "limitations": ["str"],
    "confidence_note": "str (classifier score is not certainty of the assessment)",
    "recommended_response": "str (proportionate)",
}

SYSTEM_PROMPT = """You are a network security analyst agent investigating one intrusion case.
Data: Zeek conn.log style flow records from a 5G O-RAN testbed (duration, bytes, packets,
proto, service, conn_state, history...). Possible classes: {classes}.
Feature names: {features}.
Objective: decide whether the case is benign, an attack (and which class), or insufficient_evidence,
and justify the decision ONLY with evidence returned by tools.

Tools:
{tools}

Protocol: reply with ONE JSON object per turn, nothing else.
To call a tool: {{"thought": "<one sentence, max 20 words>", "action": "<tool name>", "args": {{...}}}}
To finish:      {{"thought": "<one sentence, max 20 words>", "final": <assessment>}}
Assessment format:
{schema}

Rules:
1. Before finishing you must have at least one successful call of: {required}.
2. Use earlier results to pick arguments (e.g. explain the class the detector returned, or the runner-up class).
3. Every claim must cite evidence_ids that appeared in observations. Never invent IDs or numbers.
4. Conflict rule: if the detector's top class score is below 0.6, or SHAP's top supporting features
   disagree with what inspect_traffic shows (e.g. attack predicted but values are inside benign
   ranges), make an extra call to check (e.g. explain the runner-up class, or inspect specific
   features), and if still unresolved decide insufficient_evidence.
5. If a tool fails you may retry once; if essential evidence is still missing, say so in limitations.
6. SHAP shows model behaviour, not the real cause. Knowledge passages describe attacks in general;
   they do not prove this case is an attack.
7. Keep the final assessment short: at most 3 key findings, 2 alternatives and 2 limitations.
"""


class ResourceMonitor:
    """Samples peak RSS of this process plus any running Ollama processes (the LLM runs there)."""

    def __init__(self, interval=0.2):
        self.interval, self.peak_mb, self._stop = interval, 0.0, threading.Event()

    def _sample(self):
        total = psutil.Process().memory_info().rss
        for p in psutil.process_iter(["name", "memory_info"]):
            try:
                if p.info["name"] and "ollama" in p.info["name"].lower():
                    total += p.info["memory_info"].rss
            except (psutil.NoSuchProcess, psutil.AccessDenied, TypeError):
                pass
        self.peak_mb = max(self.peak_mb, total / 2**20)

    def _run(self):
        while not self._stop.is_set():
            self._sample()
            self._stop.wait(self.interval)

    def __enter__(self):
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()
        return self

    def __exit__(self, *a):
        self._stop.set()
        self._t.join()


def _parse(text):
    text = text.strip()
    if text.startswith("```"):
        text = text.strip("`").split("\n", 1)[-1]
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start:end + 1])


class Agent:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.tools = Toolbox(cfg)
        self.llm = MockLLM() if cfg.llm_backend == "mock" else OllamaLLM(
            cfg.llm_model, cfg.ollama_url, cfg.temperature, cfg.seed, cfg.num_ctx,
            top_p=cfg.top_p, top_k=cfg.top_k, num_predict=cfg.num_predict)

    def _system(self):
        tools = "\n".join(f"- {n}: {s['description']} args={json.dumps(s['args'])}"
                          for n, s in TOOL_SPECS.items())
        return SYSTEM_PROMPT.format(tools=tools, classes=", ".join(self.tools.classes), features=", ".join(self.tools.features), schema=json.dumps(FINAL_SCHEMA),
                                    required=", ".join(self._required()))

    def _required(self):
        # Disabled tools stay required: a diagnostic run must show the agent noticing missing evidence.
        return list(self.cfg.required_tools)

    def _scope_error(self, case_id, name, args):
        """Tools may only touch the case under investigation (invalid-input guard)."""
        if not isinstance(args, dict):
            return "args must be a JSON object"
        if "case_id" in args and str(args["case_id"]) != str(case_id):
            return f"invalid case_id {args['case_id']!r}: this investigation is for case_id {case_id!r}"
        return None

    def _exec_tool(self, trace: Trace, name, args, case_id=None):
        t0 = time.perf_counter()
        err = self._scope_error(case_id, name, args) if case_id is not None and name in TOOL_SPECS else None
        if err:
            call_id, _ = trace.record_tool_call(name, args, "invalid_input", t0, error=err)
            return {"tool": name, "call_id": call_id, "status": "error", "error": err}
        if name not in TOOL_SPECS:
            trace.record_tool_call(name, args, "invalid_tool", t0, error=f"unknown tool {name}")
            return {"tool": name, "status": "error", "error": f"Unknown tool. Valid: {list(TOOL_SPECS)}"}
        if name in self.cfg.disabled_tools:
            trace.record_tool_call(name, args, "unavailable", t0, error="tool disabled (diagnostic run)")
            return {"tool": name, "status": "error", "error": "Tool unavailable in this run."}
        try:
            result = getattr(self.tools, name)(**(args or {}))
            call_id, eids = trace.record_tool_call(name, args, "ok", t0, result=result)
            return {"tool": name, "call_id": call_id, "status": "ok", "result": result}
        except (ToolError, TypeError, ValueError, KeyError) as e:
            call_id, _ = trace.record_tool_call(name, args, "error", t0, error=f"{type(e).__name__}: {e}")
            return {"tool": name, "call_id": call_id, "status": "error", "error": str(e)}
        except Exception as e:  # unexpected failure: still logged, investigation continues
            call_id, _ = trace.record_tool_call(name, args, "error", t0, error=f"{type(e).__name__}: {e}")
            return {"tool": name, "call_id": call_id, "status": "error", "error": f"internal error: {e}"}

    def investigate(self, case_id: str, investigation_id=None, label="standard"):
        cfg, B = self.cfg, self.cfg.budget
        trace = Trace(cfg.runs_dir, case_id, investigation_id, label)
        try:
            llm_info = self.llm.info()
        except Exception as e:
            llm_info = {"model": getattr(self.llm, "model", "?"), "info_error": str(e)}
        trace.record_event("start", label=label, config=cfg.to_dict(), llm=llm_info,
                           detector_model_id=self.tools.meta["model_id"])
        messages = [{"role": "system", "content": self._system()},
                    {"role": "user", "content": "TASK " + json.dumps({"case_id": case_id})}]
        tokens = {"prompt": 0, "completion": 0}
        n_llm = n_tool = 0
        final, stop_reason = None, None
        llm_failures = 0
        fail_counts: dict[str, int] = {}
        # CodeCarbon start-up (hardware detection) happens before t_start so it does not inflate latency
        meter = EnergyMeter(cfg, project_name=trace.investigation_id, output_dir=trace.dir).start()
        t_start = time.perf_counter()

        print(f"Investigation {trace.investigation_id} on case {case_id} with {llm_info.get('model')}; "
              f"live trace: {trace.trace_path}", flush=True)
        with ResourceMonitor() as mon:
            while True:
                # ---- budget checks ----
                elapsed = time.perf_counter() - t_start
                if n_llm >= B.max_llm_calls: stop_reason = "llm_call_budget"
                elif tokens["prompt"] + tokens["completion"] >= B.max_total_tokens: stop_reason = "token_budget"
                elif elapsed >= B.max_seconds: stop_reason = "time_budget"
                if stop_reason:
                    break
                # ---- LLM step ----
                n_llm += 1
                try:
                    resp = self.llm.chat(messages, attempt=llm_failures)
                except Exception as e:
                    err = f"{type(e).__name__}: {e}"
                    print(f"  [LLM {n_llm}] FAILED: {err}", flush=True)
                    trace.record_event("llm_error", step=n_llm, error=err)
                    if llm_failures < 2:              # two retries, each with a new seed (repetition loops, model loading)
                        llm_failures += 1
                        print(f"  retry {llm_failures}/2 in 10 s with seed +{llm_failures} ...", flush=True)
                        time.sleep(10)
                        continue
                    stop_reason = "llm_failure"
                    break
                tokens["prompt"] += resp.prompt_tokens
                tokens["completion"] += resp.completion_tokens
                try:
                    msg = _parse(resp.text)
                    ok = True
                except Exception:
                    msg, ok = None, False
                trace.record_llm_call(n_llm, resp.prompt_tokens, resp.completion_tokens, resp.duration, resp.text, ok)
                nxt = (msg.get("action") or ("FINAL" if "final" in msg else "?")) if ok else "unparseable output"
                print(f"  [LLM {n_llm}] {resp.duration:.1f}s, {resp.prompt_tokens}+{resp.completion_tokens} tokens -> {nxt}", flush=True)
                messages.append({"role": "assistant", "content": resp.text})
                if not ok:
                    messages.append({"role": "user", "content": "FORMAT ERROR: reply with one valid JSON object."})
                    continue
                if msg.get("action") == "final":
                    msg = {"final": msg.get("args", {})}
                # ---- final answer ----
                if "final" in msg:
                    done = {c["tool"] for c in trace.calls if c["status"] == "ok"}
                    missing = [t for t in self._required() if t not in done]
                    if missing and msg["final"].get("decision") != "insufficient_evidence":
                        messages.append({"role": "user", "content":
                                         f"REJECTED: required tools not yet successful: {missing}. "
                                         "Call them, or finish with decision insufficient_evidence."})
                        trace.record_event("final_rejected", missing=missing)
                        continue
                    final, stop_reason = msg["final"], "final_answer"
                    break
                if msg.get("action") in (None, "none", "final"):
                    if msg.get("action") == "final":
                        msg = {"final": msg.get("args", {})}
                    else:
                        messages.append({"role": "user", "content": "No tool named. If done, reply with {\"final\": {...}} only."})
                        continue
                # ---- tool action ----
                name, args = msg.get("action"), msg.get("args", {})
                if n_tool >= B.max_tool_calls:
                    messages.append({"role": "user", "content": "BUDGET: no tool calls left. Give your final assessment now."})
                    continue
                if fail_counts.get(name, 0) > B.max_retries_per_tool:
                    messages.append({"role": "user", "content": f"Tool {name} already failed too often; continue without it and note this in limitations."})
                    continue
                n_tool += 1
                obs = self._exec_tool(trace, name, args, case_id)
                print(f"  [tool] {name}({json.dumps(args)}) -> {obs['status']}", flush=True)
                if obs["status"] != "ok":
                    fail_counts[name] = fail_counts.get(name, 0) + 1
                messages.append({"role": "user", "content": "OBSERVATION " + json.dumps(obs, default=str, separators=(",", ":"))})

            # ---- budget exhausted: one forced final turn, then deterministic fallback ----
            if final is None and stop_reason not in ("llm_failure",):
                messages.append({"role": "user", "content": "BUDGET EXHAUSTED. Reply now with {\"final\": ...} only."})
                try:
                    resp = self.llm.chat(messages)
                    tokens["prompt"] += resp.prompt_tokens; tokens["completion"] += resp.completion_tokens
                    n_llm += 1
                    final = _parse(resp.text).get("final")
                    trace.record_llm_call(n_llm, resp.prompt_tokens, resp.completion_tokens, resp.duration, resp.text, final is not None)
                except Exception as e:
                    trace.record_event("forced_final_failed", error=str(e))
            if final is None:
                final = {"case_id": case_id, "decision": "insufficient_evidence", "suspected_class": None,
                         "severity": "unknown", "key_findings": [], "model_evidence": {}, "security_interpretation": [],
                         "alternative_explanations": [], "limitations": [f"Investigation stopped: {stop_reason}"],
                         "confidence_note": "No assessment could be produced.",
                         "recommended_response": "Human review required.", "generated_by": "harness_fallback"}

        energy = meter.stop()
        done = {c["tool"] for c in trace.calls if c["status"] == "ok"}
        status = "complete" if all(t in done for t in self._required()) else "incomplete"
        usage = {"stop_reason": stop_reason, "status": status, "latency_s": round(time.perf_counter() - t_start, 2),
                 "llm_calls": n_llm, "tool_calls": n_tool, "prompt_tokens": tokens["prompt"],
                 "completion_tokens": tokens["completion"], "peak_memory_mb": round(mon.peak_mb, 1), **energy}
        final["case_id"] = case_id
        trace.record_event("end", **usage)
        trace.save_json("assessment.json", {"investigation_id": trace.investigation_id, "label": label,
                                            "assessment": final, "usage": usage})
        trace.save_json("evidence.json", trace.evidence)
        return trace, final, usage
