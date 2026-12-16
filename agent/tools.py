"""The four investigation tools. Each one runs real code on the exported Kaggle artifacts and
returns {"items": [...], ...}. The harness assigns an evidence ID to every item.

Expected files in artifacts/ (produced by kaggle_export_cell.py):
  detector.joblib          fitted sklearn-compatible model (or Pipeline) with predict_proba
  meta.json                {"model_id", "classes", "features", "benign_class", "output_scale"}
  cases.csv                case_id, record_id, <feature columns>   (NO label columns)
  benign_reference.json    per-feature stats computed on TRAINING benign rows only
  labels_hidden.csv        case_id, true_class   (used only by evaluate.py, never by tools)
"""
import json
import re

import joblib
import numpy as np
import pandas as pd

from .config import Config


class ToolError(Exception):
    pass


class Toolbox:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        a = cfg.artifacts_dir
        self.meta = json.loads((a / "meta.json").read_text())
        self.model = joblib.load(a / "detector.joblib")
        self.features = self.meta["features"]
        self.classes = [str(c) for c in self.meta["classes"]]
        cases_path = a / "cases.parquet" if (a / "cases.parquet").exists() else a / "cases.csv"
        self.cases = pd.read_parquet(cases_path) if cases_path.suffix == ".parquet" else pd.read_csv(cases_path)
        forbidden = {c for c in self.cases.columns
                     if re.fullmatch(r"(label|class|target|attack_category|attack_type|traffic_type|uid|src_ip|dst_ip)", c, re.I)}
        if forbidden:
            raise RuntimeError(f"cases file contains label-like columns {forbidden}; remove them")
        for c in self.meta.get("categorical", []):     # keep categories as strings, as in training
            self.cases[c] = self.cases[c].astype(str)
        self.cases["case_id"] = self.cases["case_id"].astype(str)
        self.cases["record_id"] = self.cases["record_id"].astype(str)
        self.ref = json.loads((a / "benign_reference.json").read_text())
        self._explainer = None
        self._kb = None

    # ------------------------------------------------------------------ helpers
    def _rows(self, case_id=None, record_ids=None):
        df = self.cases
        if record_ids:
            out = df[df["record_id"].isin([str(r) for r in record_ids])]
        elif case_id is not None:
            out = df[df["case_id"] == str(case_id)]
        else:
            raise ToolError("give case_id or record_ids")
        if out.empty:
            raise ToolError(f"no records found for case_id={case_id} record_ids={record_ids}")
        return out

    def _proba(self, X: pd.DataFrame):
        return self.model.predict_proba(X[self.features])

    @staticmethod
    def _r(x, n=4):
        try:
            return round(float(x), n)
        except Exception:
            return x

    # ------------------------------------------------------------------ tool 1
    def inspect_traffic(self, case_id: str, features: list | None = None, max_records: int = 5):
        """Observed values of the case's records compared with the benign training reference."""
        rows = self._rows(case_id=case_id)
        feats = [f for f in (features or self.features) if f in self.features]
        unknown = [f for f in (features or []) if f not in self.features]
        if features and not feats:
            raise ToolError(f"none of {features} are dataset features; valid: {self.features}")
        # rank features by how far the case mean is from the benign median (robust z-score)
        stats = []
        for f in feats:
            r = self.ref.get(f)
            if r is None:
                continue
            if r.get("type") == "categorical":
                vc = rows[f].astype(str).value_counts(normalize=True)
                top_val, top_share = vc.index[0], float(vc.iloc[0])
                benign_share = float(r["freq"].get(top_val, 0.0))
                obs = ({"observed_value": top_val} if len(rows) == 1 else
                       {"case_most_common": top_val, "case_share": self._r(top_share, 3)})
                stats.append({"feature": f, "type": "categorical", **obs,
                              "benign_share_of_that_value": self._r(benign_share, 3),
                              "benign_most_common": r["top"],
                              "rare_in_benign": benign_share < 0.05,
                              "deviation_score": self._r(1 - benign_share / max(r["freq"].get(r["top"], 1e-9), 1e-9), 3)})
                continue
            v = pd.to_numeric(rows[f], errors="coerce")
            mean = float(v.mean())
            scale = (r["p95"] - r["p05"]) or r.get("std") or 1.0
            z = (mean - r["median"]) / scale
            obs = ({"observed_value": self._r(mean)} if len(rows) == 1 else
                   {"case_mean": self._r(mean), "case_min": self._r(v.min()), "case_max": self._r(v.max())})
            stats.append({"feature": f, "type": "numeric", **obs,
                          "benign_median": self._r(r["median"]), "benign_p05": self._r(r["p05"]),
                          "benign_p95": self._r(r["p95"]),
                          "outside_benign_p05_p95": bool(mean < r["p05"] or mean > r["p95"]),
                          "position": "below benign p05" if mean < r["p05"] else "above benign p95" if mean > r["p95"] else "within benign p05-p95",
                          "deviation_score": self._r(z, 3)})
        stats.sort(key=lambda s: -abs(s["deviation_score"]) if isinstance(s["deviation_score"], float) else 0)
        top = stats[: (5 if self.cfg.compact_observations else 8)] if not features else stats
        return {
            "summary": {"case_id": case_id, "n_records": int(len(rows)),
                        "record_ids": rows["record_id"].head(max_records).tolist(),
                        **({"ignored_unknown_features": unknown} if unknown else {}),
                        "reference": "benign training rows only. numeric: deviation_score = (value - benign_median)/(p95-p05); "
                             "categorical: deviation_score = 1 - benign share of this value / benign share of the most common value "
                             "(0 = as common as the usual benign value, near 1 = rare or unseen in benign)"},
            "items": [{"kind": "traffic_observation", "case_id": case_id,
                       "record_ids": rows["record_id"].head(max_records).tolist(), **s} for s in top],
        }

    # ------------------------------------------------------------------ tool 2
    def run_detector(self, case_id: str):
        """Run the trained detector on every record of the case."""
        rows = self._rows(case_id=case_id)
        P = self._proba(rows)
        mean_p = P.mean(axis=0)
        per_rec = []
        for rid, p in zip(rows["record_id"], P):
            k = int(np.argmax(p))
            per_rec.append({"record_id": rid, "predicted_class": self.classes[k], "score": self._r(p[k])})
        votes = pd.Series([r["predicted_class"] for r in per_rec]).value_counts().to_dict()
        k = int(np.argmax(mean_p))
        item = {"kind": "detector_prediction", "case_id": case_id, "model_id": self.meta["model_id"],
                "predicted_class": self.classes[k],
                "class_scores": {c: self._r(s) for c, s in zip(self.classes, mean_p)},
                "score_type": "mean predict_proba over the case's records (classifier score, not certainty)",
                "n_records": len(per_rec), "record_votes": votes,
                "top_record_id": per_rec[int(np.argmax(P[:, k]))]["record_id"]}
        if len(per_rec) > 1 and not self.cfg.compact_observations:
            item["per_record"] = per_rec[:10]
        return {"items": [item]}

    # ------------------------------------------------------------------ tool 3
    def _get_explainer(self):
        if self._explainer is None:
            import shap
            est = self.model
            self._pre = None
            if hasattr(est, "steps"):                 # sklearn Pipeline
                self._pre = est[:-1]
                est = est.steps[-1][1]
            self._explainer = shap.TreeExplainer(est)
        return self._explainer

    def explain_prediction(self, record_id: str, target_class: str | None = None, top_k: int = 8):
        """Local TreeSHAP explanation of one record for one class."""
        rows = self._rows(record_ids=[record_id])
        expl = self._get_explainer()
        X = rows[self.features]
        names = list(self.features)
        if self._pre is not None:
            X = self._pre.transform(X)
            if hasattr(X, "toarray"):                 # one-hot output may be sparse
                X = X.toarray()
            try:
                names = [re.sub(r"^[a-z]+__", "", n) for n in self._pre.get_feature_names_out()]
            except Exception:
                names = [f"f{i}" for i in range(np.asarray(X).shape[1])]
        p = self._proba(rows)[0]
        cls = target_class if target_class is not None else self.classes[int(np.argmax(p))]
        if cls not in self.classes:
            raise ToolError(f"unknown class {cls}; valid: {self.classes}")
        ci = self.classes.index(cls)
        sv = expl.shap_values(X)
        if isinstance(sv, list):                      # older shap: list per class
            vals = np.asarray(sv[ci])[0]
        else:
            sv = np.asarray(sv)
            vals = sv[0, :, ci] if sv.ndim == 3 else sv[0]
        base = expl.expected_value
        base = float(np.atleast_1d(base)[ci]) if np.size(base) > 1 else float(np.atleast_1d(base)[0])
        xv = np.asarray(X)[0]
        order = np.argsort(-np.abs(vals))[:top_k]
        contribs = [{"feature": names[i], "value": self._r(xv[i]), "shap": self._r(vals[i], 5),
                     "direction": "supports" if vals[i] > 0 else "opposes"} for i in order]
        return {"items": [{
            "kind": "shap_explanation", "record_id": str(record_id), "explained_class": cls,
            "predicted_score_for_class": self._r(p[ci]),
            "output_scale": self.meta.get("output_scale", "probability"),
            "base_value": self._r(base, 5), "method": "shap.TreeExplainer (interventional=False, tree_path_dependent)",
            "top_contributions": contribs,
            "note": "Attributions describe model behaviour, not the real-world cause of the traffic. "
                    "One-hot features look like conn_state_REJ (value 1 = record has that category).",
        }]}

    # ------------------------------------------------------------------ tool 4
    def _load_kb(self):
        if self._kb is None:
            from sklearn.feature_extraction.text import TfidfVectorizer
            docs = [json.loads(l) for l in open(self.cfg.knowledge_file, encoding="utf-8") if l.strip()]
            vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
            M = vec.fit_transform([d["title"] + " " + d["text"] for d in docs])
            self._kb = (docs, vec, M)
        return self._kb

    def retrieve_knowledge(self, query: str, top_k: int = 3):
        """TF-IDF search over the local knowledge collection."""
        if not query or not query.strip():
            raise ToolError("empty query")
        docs, vec, M = self._load_kb()
        sims = (M @ vec.transform([query]).T).toarray().ravel()
        order = np.argsort(-sims)[:top_k]
        lim = 300 if self.cfg.compact_observations else 600
        items = [{"kind": "knowledge_passage", "passage_id": docs[i]["passage_id"],
                  "source_title": docs[i]["title"], "source": docs[i]["source"], "url": docs[i].get("url"),
                  "score": self._r(sims[i]), "text": docs[i]["text"][:lim]}
                 for i in order if sims[i] > 0]
        if not items:
            raise ToolError(f"no passage matched query '{query}'")
        return {"query": query, "items": items}


TOOL_SPECS = {
    "inspect_traffic": {
        "description": "Return the case's record IDs and its most deviant feature values compared with "
                       "benign training statistics. Optionally restrict to named features.",
        "args": {"case_id": "str (required)", "features": "list[str] (optional)"},
    },
    "run_detector": {
        "description": "Run the trained intrusion detector on the case; returns predicted class, "
                       "class scores, model_id and the record that scored highest.",
        "args": {"case_id": "str (required)"},
    },
    "explain_prediction": {
        "description": "SHAP explanation of one record for a class: features supporting/opposing it.",
        "args": {"record_id": "str (required)", "target_class": "str (optional, default predicted)"},
    },
    "retrieve_knowledge": {
        "description": "Search local security knowledge (MITRE ATT&CK, guidance, papers). Returns passages "
                       "with passage_id and source.",
        "args": {"query": "str (required)", "top_k": "int (optional, default 3)"},
    },
}
