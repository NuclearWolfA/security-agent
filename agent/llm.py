"""LLM backends. The submitted system must use OllamaLLM with an open-weight model.
MockLLM is a scripted policy used ONLY to smoke-test the harness without a model."""
import json
import time
import urllib.error
import urllib.request


class LLMResponse:
    def __init__(self, text, prompt_tokens, completion_tokens, duration):
        self.text, self.prompt_tokens, self.completion_tokens, self.duration = text, prompt_tokens, completion_tokens, duration


class OllamaLLM:
    def __init__(self, model, url="http://localhost:11434", temperature=0.7, seed=42, num_ctx=6144,
                 top_p=0.8, top_k=20, num_predict=1536):
        self.model, self.url = model, url.rstrip("/")
        self.options = {"temperature": temperature, "top_p": top_p, "top_k": top_k, "seed": seed,
                        "num_ctx": num_ctx, "num_predict": num_predict}

    def info(self):
        """Model identifier, digest, quantisation and parameter count, for the report."""
        req = urllib.request.Request(f"{self.url}/api/show", data=json.dumps({"model": self.model}).encode(),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            d = json.loads(r.read())
        det = d.get("details", {})
        return {"model": self.model, "family": det.get("family"), "parameter_size": det.get("parameter_size"),
                "quantization": det.get("quantization_level"), "format": det.get("format"),
                "license_head": (d.get("license") or "")[:200]}

    def chat(self, messages, attempt=0):
        # On a retry the seed changes, otherwise the same seed would reproduce the same failed output.
        opts = {**self.options, "seed": self.options["seed"] + attempt}
        body = {"model": self.model, "messages": messages, "stream": False, "format": "json",
                "think": False, "options": opts, "keep_alive": "30m"}
        req = urllib.request.Request(f"{self.url}/api/chat", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        t = time.perf_counter()
        try:
            with urllib.request.urlopen(req, timeout=1200) as r:
                d = json.loads(r.read())
        except urllib.error.HTTPError as e:      # Ollama explains the problem in the response body
            body = e.read().decode("utf-8", "replace")[:500]
            raise RuntimeError(f"Ollama HTTP {e.code}: {body}") from None
        except urllib.error.URLError as e:
            raise RuntimeError(f"cannot reach Ollama at {self.url}: {e.reason}. Is Ollama running?") from None
        if "error" in d:
            raise RuntimeError(f"Ollama error: {d['error']}")
        if d.get("done_reason") == "length":
            raise RuntimeError(f"reply cut off at num_predict={opts['num_predict']} tokens")
        return LLMResponse(d["message"]["content"], d.get("prompt_eval_count", 0), d.get("eval_count", 0),
                           time.perf_counter() - t)


class MockLLM:
    """Deterministic stand-in that follows the same JSON protocol. NOT a submission component."""

    def __init__(self):
        self.model = "mock-policy"

    def info(self):
        return {"model": "mock-policy", "note": "scripted test policy, not an LLM"}

    def chat(self, messages, attempt=0):
        obs = [json.loads(m["content"][len("OBSERVATION "):]) for m in messages
               if m["role"] == "user" and m["content"].startswith("OBSERVATION ")]
        case_id = json.loads(messages[1]["content"][len("TASK "):])["case_id"]
        done = {o["tool"] for o in obs if o["status"] == "ok"}
        failed = [o["tool"] for o in obs if o["status"] != "ok"]
        ev = {o["tool"]: o.get("result", {}).get("items", []) for o in obs if o["status"] == "ok"}

        def act(tool, args):
            return json.dumps({"thought": f"Need {tool}.", "action": tool, "args": args})

        if "inspect_traffic" not in done and failed.count("inspect_traffic") < 2:
            out = act("inspect_traffic", {"case_id": case_id})
        elif "run_detector" not in done and failed.count("run_detector") < 2:
            out = act("run_detector", {"case_id": case_id})
        elif "explain_prediction" not in done and "run_detector" in done and failed.count("explain_prediction") < 2:
            d = ev["run_detector"][0]
            out = act("explain_prediction", {"case_id": case_id, "target_class": d["predicted_class"]})
        elif "retrieve_knowledge" not in done and failed.count("retrieve_knowledge") < 2:
            cls = ev["run_detector"][0]["predicted_class"] if "run_detector" in done else "network attack"
            out = act("retrieve_knowledge", {"query": f"{cls} denial of service flooding traffic"})
        else:
            out = json.dumps({"thought": "Enough evidence.", "final": self._final(case_id, ev)})
        return LLMResponse(out, sum(len(m["content"]) // 4 for m in messages), len(out) // 4, 0.0)

    @staticmethod
    def _final(case_id, ev):
        det = ev.get("run_detector", [None])[0]
        tr = ev.get("inspect_traffic", [])
        sh = ev.get("explain_prediction", [None])[0]
        kb = ev.get("retrieve_knowledge", [])
        missing = [t for t in ("inspect_traffic", "run_detector", "explain_prediction", "retrieve_knowledge") if t not in ev]
        if det is None or missing:
            decision, cls = "insufficient_evidence", None
        else:
            cls = det["predicted_class"]
            decision = "benign" if cls.lower() in ("benign", "normal") else "attack"
        findings = []
        if tr:
            t = tr[0]
            val = t.get("observed_value", t.get("case_mean", t.get("case_most_common")))
            txt = (f"{t['feature']} = {val} vs benign median {t['benign_median']}." if t.get("type") != "categorical"
                   else f"{t['feature']} = {val}, seen in {t['benign_share_of_that_value']} of benign records.")
            findings.append({"claim": txt,
                             "evidence_ids": [t["evidence_id"]]})
        if det:
            findings.append({"claim": f"Detector predicted {det['predicted_class']} with score {det['class_scores'][det['predicted_class']]}.",
                             "evidence_ids": [det["evidence_id"]]})
        sup = [c["feature"] for c in sh["top_contributions"] if c["direction"] == "supports"][:3] if sh else []
        opp = [c["feature"] for c in sh["top_contributions"] if c["direction"] == "opposes"][:3] if sh else []
        return {
            "case_id": case_id, "decision": decision, "suspected_class": cls if decision == "attack" else None,
            "severity": "high" if decision == "attack" else ("none" if decision == "benign" else "unknown"),
            "key_findings": findings,
            "model_evidence": {"explained_class": sh["explained_class"] if sh else None,
                               "output_scale": sh["output_scale"] if sh else None,
                               "supporting_features": sup, "opposing_features": opp,
                               "evidence_ids": [sh["evidence_id"]] if sh else []},
            "security_interpretation": [{"claim": "Observed pattern is consistent with the retrieved attack description.",
                                         "passage_ids": [k["passage_id"] for k in kb[:1]],
                                         "evidence_ids": [k["evidence_id"] for k in kb[:1]]}] if kb else [],
            "alternative_explanations": ["Legitimate traffic burst (e.g. flash crowd)."],
            "limitations": [f"Missing evidence from: {', '.join(missing)}"] if missing else ["Single traffic window only."],
            "confidence_note": "Classifier score is not the certainty of this assessment.",
            "recommended_response": "Escalate for human review." if decision != "benign" else "No action.",
        }
