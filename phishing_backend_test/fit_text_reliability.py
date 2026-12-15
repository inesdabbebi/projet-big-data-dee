"""Choose how much a short text should weigh in the URL + text fusion.

The Phish360 text model learned "short text => phishing" (texts under 1,000
characters are ~90 % phishing in training). For a short legitimate page
(JavaScript apps such as ChatGPT), its score is ~0.85 whatever the words.

Rule tested: text weight = (1 - b) * r(n), with
    r(n) = floor + (1 - floor) * min(1, n / full_length)
and the URL weight renormalised. floor / full_length and the url_text
threshold (max recall with validation FPR <= 5 %) are chosen on validation;
test metrics are reported. Writes text_reliability into the fusion config.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from pyspark.sql import SparkSession

BASE = Path("/project")
CFG = BASE / "hierarchical_fusion_output" / "hierarchical_fusion_config.json"
MAX_FPR = 0.05

spark = SparkSession.builder.master("local[2]").appName("rel").getOrCreate()
spark.sparkContext.setLogLevel("ERROR")


def frame(split):
    scores = pd.read_csv(BASE / f"hierarchical_fusion_output/fit_scores/phish360_{split}.csv")
    lengths = spark.read.parquet(str(BASE / f"phish360_output/phish360_{split}.parquet")) \
        .selectExpr("sample_id", "length(coalesce(web_text, '')) as n").collect()
    lengths = pd.DataFrame([r.asDict() for r in lengths])
    return scores.merge(lengths, on="sample_id").dropna(subset=["p_html", "p_url_phish360"])


val, test = frame("validation"), frame("test")
cfg = json.loads(CFG.read_text())
b = cfg["weights"]["b"]
alpha = cfg["weights"]["alpha"]


def fused(df, floor, full):
    r = floor + (1 - floor) * np.minimum(1.0, df["n"].to_numpy() / full)
    wt = (1 - b) * r
    p360 = (b * df["p_url_phish360"].to_numpy() + wt * df["p_html"].to_numpy()) / (b + wt)
    # Same final score as the API: both URL models always run, so the
    # Zenodo branch (URL only here) is fused with weight alpha.
    return alpha * df["p_url_zenodo"].to_numpy() + (1 - alpha) * p360


def pick_threshold(p, y):
    """Max recall at FPR <= 5 %; among thresholds within 0.5 pt of that
    recall, the highest one (fewest false alarms on unusual pages)."""
    rows = []
    for t in np.round(np.arange(0.05, 0.96, 0.01), 2):
        pred = p >= t
        fpr = (pred & (y == 0)).sum() / max(1, (y == 0).sum())
        rec = (pred & (y == 1)).sum() / max(1, (y == 1).sum())
        if fpr <= MAX_FPR:
            rows.append((t, rec))
    best_rec = max(r for _, r in rows)
    return max(t for t, r in rows if r >= best_rec - 0.005)


def metrics(p, y, t):
    pred = p >= t
    tp = (pred & (y == 1)).sum(); fp = (pred & (y == 0)).sum(); fn = (~pred & (y == 1)).sum(); tn = (~pred & (y == 0)).sum()
    prec = tp / max(1, tp + fp); rec = tp / max(1, tp + fn)
    short_legit = (y == 0) & (DF_N < 1000)
    return dict(accuracy=round((tp + tn) / len(y), 4), precision=round(prec, 4), recall=round(rec, 4),
                f1=round(2 * prec * rec / max(1e-9, prec + rec), 4), fpr=round(fp / max(1, fp + tn), 4),
                fpr_short_legit=round((pred & short_legit).sum() / max(1, short_legit.sum()), 4))


yv, yt = val["label"].to_numpy(), test["label"].to_numpy()
rows = []
for floor in [1.0, 0.5, 0.35, 0.25, 0.15]:
    for full in ([1] if floor == 1.0 else [1000, 2000, 3000]):
        pv = fused(val, floor, full)
        t = pick_threshold(pv, yv)
        DF_N = val["n"].to_numpy(); mv = metrics(pv, yv, t)
        DF_N = test["n"].to_numpy(); mt = metrics(fused(test, floor, full), yt, t)
        # ChatGPT-like case: URL p360 0.02, text 0.86, 560 chars
        rr = floor + (1 - floor) * min(1, 560 / full)
        demo = alpha * 0.06 + (1 - alpha) * (b * 0.02 + (1 - b) * rr * 0.86) / (b + (1 - b) * rr)
        rows.append(dict(floor=floor, full=full, thr=t, val_f1=mv["f1"], val_recall=mv["recall"],
                         **{"test_" + k: v for k, v in mt.items()}, chatgpt_branch=round(demo, 3)))
res = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(res.to_string(index=False))

# Choose: best validation F1 among rules that bring the short legit FPR down (floor < 1),
# with validation F1 within 0.01 of the baseline.
base_f1 = res.iloc[0]["val_f1"]
cands = res[(res["floor"] < 1.0) & (res["val_f1"] >= base_f1 - 0.01)]
choice = (cands if len(cands) else res).sort_values(["floor", "val_f1"], ascending=[True, False]).iloc[0]
print("\nchosen:", choice.to_dict())
cfg["text_reliability"] = {"floor": float(choice["floor"]), "full_length": int(choice["full"]),
                           "note": "text weight = (1-b) * (floor + (1-floor) * min(1, chars/full_length)); fitted on validation (fit_text_reliability.py)"}
cfg.setdefault("thresholds_by_mode", {})["url_text"] = float(choice["thr"])
CFG.write_text(json.dumps(cfg, indent=2))
print("config updated:", CFG)
