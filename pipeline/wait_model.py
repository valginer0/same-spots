"""Usage: wait_model.py DATA_DIR OUT.json   Which animals wait 31+ days? No rescuer appears in both training and test.
Also writes DATA_DIR/wait.json: for every listing, the chance given by a model that never saw its rescuer."""
import csv, io, json, sys, zipfile
from pathlib import Path
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
D = Path(sys.argv[1])
rows = list(csv.DictReader(io.StringIO(zipfile.ZipFile(D / "sample.zip").read("train.csv").decode())))
F = ["Type", "Age", "Breed1", "Breed2", "Gender", "Color1", "Color2", "Color3", "MaturitySize", "FurLength", "Vaccinated", "Dewormed", "Sterilized", "Health", "Quantity", "Fee", "PhotoAmt", "VideoAmt"]
X = np.array([[float(r[f]) for f in F] + [len(r["Description"])] for r in rows]); y = np.array([int(r["AdoptionSpeed"]) >= 3 for r in rows]).astype(int)
g = np.array([r["RescuerID"] for r in rows])
models = {"logistic": lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=500)), "boosted_trees": lambda: HistGradientBoostingClassifier(max_iter=200, learning_rate=.05, l2_regularization=5, random_state=0)}
auc = {"age_only": [], **{m: [] for m in models}}; oof = np.zeros(len(y)); top = []
for a, b in GroupKFold(5).split(X, y, g):
    auc["age_only"].append(roc_auc_score(y[b], X[b, 1]))
    for m, f in models.items():
        p = f().fit(X[a], y[a]).predict_proba(X[b])[:, 1]; auc[m].append(roc_auc_score(y[b], p))
    oof[b] = p; top.append(y[b][p >= np.quantile(p, .8)].mean())
R = {"listings": len(y), "rescuers": len(set(g)), "wait_31_days_or_more": round(float(y.mean()), 3),
     "auc": {k: {"mean": round(float(np.mean(v)), 3), "sd": round(float(np.std(v)), 3)} for k, v in auc.items()}, "top_20pct_really_wait": round(float(np.mean(top)), 3)}
(D / "wait.json").write_text(json.dumps({r["PetID"]: round(float(p), 3) for r, p in zip(rows, oof)}))
Path(sys.argv[2]).write_text(json.dumps(R, indent=1)); print(json.dumps(R))
