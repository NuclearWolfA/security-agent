"""PASTE THIS AS THE LAST CELL OF YOUR KAGGLE NOTEBOOK, then download /kaggle/working/artifacts.zip
and unzip it into security-agent/artifacts/.

It reloads rf_model.joblib and splits.joblib that your training cell saved.
It writes:
  detector.joblib, meta.json, cases.csv, benign_reference.json,   (read by the agent's tools)
  labels_hidden.csv, eval_cases.txt, test_predictions.csv          (evaluation only, never shown to the agent)
"""
import json, os, shutil
import joblib
import numpy as np
import pandas as pd

# ---------------------------------------------------- matched to your notebook (cell with the RF)
# Works right after your training cell, or in a fresh session because it reloads your saved files.
model = joblib.load("rf_model.joblib")                     # Pipeline(pre -> rf)
_s = joblib.load("splits.joblib")
X, y = _s["X"], _s["y"].astype(str)
X_train, y_train = X.iloc[_s["train"]], y.iloc[_s["train"]]
X_test, y_test = X.iloc[_s["test"]], y.iloc[_s["test"]]    # TEST split, not validation
BENIGN = "benign"
CATEGORICAL = ["proto", "service", "conn_state", "history"]
ORDER_COL = None              # no timestamp column in the data, so no time windows
RECORDS_PER_CASE = 1          # one case = one real connection record (Zeek flow) from the TEST split
CASES_PER_CLASS = 100         # cases exported per class (the agent can investigate any of them)
SEED = 42
# ----------------------------------------------------------------------------------------------

out = os.environ.get("ARTIFACTS_OUT", "/kaggle/working/artifacts")
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(SEED)
features = list(X_train.columns)
classes = [str(c) for c in model.classes_] if hasattr(model, "classes_") else sorted(map(str, set(y_train)))
y_train, y_test = pd.Series(y_train, index=X_train.index).astype(str), pd.Series(y_test, index=X_test.index).astype(str)

# 1. model + metadata ------------------------------------------------------------------------
joblib.dump(model, f"{out}/detector.joblib")
final_est = model.steps[-1][1] if hasattr(model, "steps") else model
name = type(final_est).__name__
scale = "probability" if "Forest" in name or "Tree" in name else "log-odds (raw margin before softmax)"
import sklearn
meta = {"model_id": f"{name}-netslab5goran-v1", "sklearn_version": sklearn.__version__, "categorical": CATEGORICAL, "classes": classes, "features": features,
        "benign_class": BENIGN, "output_scale": scale, "n_train": int(len(X_train)),
        "sklearn_params": {k: str(v) for k, v in final_est.get_params().items()} if hasattr(final_est, "get_params") else {}}
json.dump(meta, open(f"{out}/meta.json", "w"), indent=2)

# 2. benign reference from TRAINING data only -----------------------------------------------
Xb = X_train[y_train == BENIGN]
ref = {}
for f in features:
    if f in CATEGORICAL:
        vc = Xb[f].astype(str).value_counts(normalize=True)
        ref[f] = {"type": "categorical", "top": vc.index[0], "freq": {k: round(float(v), 4) for k, v in vc.head(30).items()},
                  "n": int(Xb[f].count())}
    else:
        v = pd.to_numeric(Xb[f], errors="coerce")
        ref[f] = {"type": "numeric", "mean": float(v.mean()), "std": float(v.std()), "median": float(v.median()),
                  "p05": float(v.quantile(.05)), "p95": float(v.quantile(.95)), "n": int(v.count())}
json.dump(ref, open(f"{out}/benign_reference.json", "w"), indent=2)

# 3. cases from the TEST split (neutral IDs, no label columns) --------------------------------
case_rows, labels = [], []
for cls in sorted(y_test.unique()):
    idx = y_test.index[y_test == cls]
    if ORDER_COL:
        idx = X_test.loc[idx].sort_values(ORDER_COL).index
        starts = rng.choice(max(len(idx) - RECORDS_PER_CASE, 1), size=min(CASES_PER_CLASS, len(idx) // RECORDS_PER_CASE), replace=False)
        groups = [idx[s:s + RECORDS_PER_CASE] for s in starts]
    else:
        pick = rng.permutation(idx)[: CASES_PER_CLASS * RECORDS_PER_CASE]
        groups = [pick[i:i + RECORDS_PER_CASE] for i in range(0, len(pick), RECORDS_PER_CASE)]
    for g in groups:
        labels.append(cls); case_rows.append(g)
perm = rng.permutation(len(case_rows))           # shuffle so case number does not reveal class
rows, lab_rows, rid = [], [], 0
for n, i in enumerate(perm, start=1):
    cid = f"C{n:04d}"
    lab_rows.append({"case_id": cid, "true_class": labels[i]})
    for ix in case_rows[i]:
        rid += 1
        rows.append({"case_id": cid, "record_id": f"R{rid:06d}", **X_test.loc[ix, features].to_dict()})
cases = pd.DataFrame(rows)
cases.to_csv(f"{out}/cases.csv", index=False)
labels_df = pd.DataFrame(lab_rows)
labels_df.to_csv(f"{out}/labels_hidden.csv", index=False)

# 4. detector predictions per case + a fixed evaluation subset with difficult cases -----------
P = model.predict_proba(cases[features])
cases_pred = pd.DataFrame(P, columns=classes).assign(case_id=cases.case_id).groupby("case_id").mean()
cases_pred["pred"] = cases_pred[classes].idxmax(axis=1)
cases_pred["max_score"] = cases_pred[classes].max(axis=1)
cases_pred = cases_pred.join(labels_df.set_index("case_id"))
cases_pred.to_csv(f"{out}/test_predictions.csv")
print("Case-level detector accuracy on exported cases:", round((cases_pred.pred == cases_pred.true_class).mean(), 4))
sel = []
for cls in classes:                                    # 4 ordinary cases per class
    c = cases_pred[(cases_pred.true_class == cls) & (cases_pred.pred == cls)]
    sel += list(c.sample(min(4, len(c)), random_state=SEED).index)
wrong = cases_pred[cases_pred.pred != cases_pred.true_class]                    # misclassified
low = cases_pred[(cases_pred.pred == cases_pred.true_class)].nsmallest(3, "max_score")  # low-confidence
sel += list(wrong.sample(min(4, len(wrong)), random_state=SEED).index) + list(low.index)
sel = list(dict.fromkeys(sel))
rest = [c for c in cases_pred.index if c not in sel]           # pad to at least 20 cases
sel += list(rng.choice(rest, size=max(0, 20 - len(sel)), replace=False))
open(f"{out}/eval_cases.txt", "w").write("\n".join(sel))
print(f"{len(sel)} evaluation cases; {len(wrong)} misclassified cases available")
print(cases_pred.loc[sel, ["true_class", "pred", "max_score"]])

shutil.make_archive(out, "zip", out)
print(f"Download {out}.zip (Kaggle: Output panel)")
