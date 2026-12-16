"""Smoke-test only: SYNTHETIC data with the same columns and the same Pipeline as the Kaggle
notebook, pushed through kaggle_export_cell.py. Never use these artifacts in the report.
  python tests/make_fake_artifacts.py"""
import os, tempfile
from pathlib import Path
import joblib, numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parent.parent
rng = np.random.default_rng(0)
num = ["duration", "src_bytes", "dst_bytes", "missed_bytes", "src_pkts", "src_ip_bytes", "dst_pkts", "dst_ip_bytes",
       "http_trans_depth", "files_total_bytes", "is_GET_mthd", "http_status_error", "is_file_transfered"]
cat = ["proto", "service", "conn_state", "history"]
n = 6000
y = pd.Series(rng.choice(["benign", "ddos", "probe", "bruteforce"], n))
X = pd.DataFrame({c: rng.lognormal(3, 1, n) for c in num})
X[["missed_bytes", "is_GET_mthd", "http_status_error", "is_file_transfered", "http_trans_depth"]] = 0
X["proto"] = "tcp"; X["service"] = rng.choice(["-", "http", "ssh"], n); X["conn_state"] = "SF"; X["history"] = "ShADadFf"
m = y == "ddos";  X.loc[m, "conn_state"] = rng.choice(["S0", "RSTRH"], m.sum()); X.loc[m, "history"] = "S"; X.loc[m, ["src_bytes", "dst_bytes"]] = 0
m = y == "probe"; X.loc[m, "conn_state"] = rng.choice(["REJ", "S0"], m.sum()); X.loc[m, "history"] = "Sr"; X.loc[m, "duration"] /= 100
m = y == "bruteforce"; X.loc[m, "service"] = "ssh"; X.loc[m, "src_pkts"] = rng.integers(10, 25, m.sum())
hard = rng.random(n) < .15; X.loc[hard & (y == "probe"), "conn_state"] = "S0"; X.loc[hard & (y == "probe"), "history"] = "S"
groups = pd.util.hash_pandas_object(X, index=False)
train, rest = next(GroupShuffleSplit(1, test_size=.3, random_state=42).split(X, y, groups))
a, b = next(GroupShuffleSplit(1, test_size=.5, random_state=42).split(X.iloc[rest], y.iloc[rest], groups.iloc[rest]))
val, test = rest[a], rest[b]
pre = ColumnTransformer([("num", SimpleImputer(strategy="median"), num),
                         ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=20), cat)])
model = Pipeline([("pre", pre), ("rf", RandomForestClassifier(50, max_depth=20, random_state=42, n_jobs=-1))])
model.fit(X.iloc[train], y.iloc[train])
work = Path(tempfile.mkdtemp())
os.chdir(work)
joblib.dump(model, "rf_model.joblib")
joblib.dump({"X": X, "y": y, "train": train, "val": val, "test": test}, "splits.joblib")
os.environ["ARTIFACTS_OUT"] = str(ROOT / "artifacts")
exec(open(ROOT / "kaggle_export_cell.py").read(), {"__name__": "export"})
