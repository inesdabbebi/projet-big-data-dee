"""
Fit the hierarchical fusion weights (a, b, alpha) and one decision
threshold per analysis mode on VALIDATION data, then report TEST metrics.

The scores are computed with the API's own code (model_engine), so they
are exactly what /predict/final would return.

Data (no aligned URL + screenshot + HTML sample exists, so each weight is
fitted where its two inputs are observed together):
  a      Zenodo URL vs screenshot   pyspark_output_v2/pairs_*.parquet
                                    + image_*_predictions.csv
  b      Phish360 URL vs page text  phish360_output/phish360_*.parquet
  alpha  Zenodo URL vs Phish360 URL Zenodo URLs + Phish360 URLs
                                    (both datasets weighted equally)
Thresholds (max F1 on validation):
  url_only        Zenodo URLs + Phish360 URLs (equal weight)
  url_image       Zenodo URL + screenshot pairs
  url_text        Phish360 URL + text samples
  full_multimodal no aligned data: mean of url_image and url_text (not validated)

Run inside Docker (project mounted writable):
  docker run --rm -v "<project>:/project" -e PHISHGUARD_BASE=/project \
     phishing_backend_test-phishguard \
     python /project/phishing_backend_test/fit_fusion.py
"""

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score, f1_score, precision_score, recall_score,
    roc_auc_score, accuracy_score,
)

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import model_engine as me  # noqa: E402  (loads every model)
from url_reputation import analyse_url, adjust_score  # noqa: E402
from zenodo_live_features import origin_url  # noqa: E402

from pyspark.sql import functions as F  # noqa: E402
from pyspark.ml.functions import vector_to_array  # noqa: E402

BASE = me.BASE
OUT = BASE / "hierarchical_fusion_output"
SCORES_DIR = OUT / "fit_scores"
CONFIG_FILE = OUT / "hierarchical_fusion_config.json"
BACKUP_FILE = OUT / "hierarchical_fusion_config.default.json"
REPORT_FILE = OUT / "fusion_fit_report.json"

GRID = np.round(np.arange(0.0, 1.0001, 0.05), 2)
SPLITS = ("validation", "test")

spark = me.STATE["spark"]
assert all(me.models_status().values()), me.STATE["errors"]


# ---------------------------------------------------------------- scoring

def _p1(frame, model):
    rows = (
        model.transform(frame)
        .select("rid", vector_to_array(F.col("probability"))[1].alias("p"))
        .collect()
    )
    out = dict((r["rid"], float(r["p"])) for r in rows)
    return out


def score_zenodo_url(urls):
    rows = []
    for i, url in enumerate(urls):
        try:
            feats = me.clean_feature_dictionary(me.STATE["zenodo_url_extractor"](url))
        except Exception:
            continue
        feats["rid"] = i
        rows.append(feats)
    probs = _p1(spark.createDataFrame(pd.DataFrame(rows)), me.STATE["zenodo_url_model"])
    return [probs.get(i, np.nan) for i in range(len(urls))]


def score_phish360_url(urls):
    frame = (
        spark.createDataFrame(pd.DataFrame({"rid": range(len(urls)), "raw": list(urls)}))
        .select("rid", F.trim(F.col("raw")).alias("url"))
        .withColumn("host", F.lower(F.regexp_extract(F.col("url"), me.HOST_PATTERN, 1)))
    )
    for name, expression in me.url_feature_expressions().items():
        frame = frame.withColumn(name, expression)
    probs = _p1(frame, me.STATE["phish360_url_model"])
    return [probs.get(i, np.nan) for i in range(len(urls))]


def score_html(texts):
    max_length = int(me.STATE["phish360_html_config"]["max_text_length"])
    raw = F.coalesce(F.col("raw_text"), F.lit(""))
    cleaned = F.substring(F.trim(raw), 1, me.NOTEBOOK_04_TEXT_LIMIT)
    cleaned = F.lower(F.trim(cleaned))
    cleaned = F.regexp_replace(cleaned, r"\s+", " ")
    cleaned = F.substring(cleaned, 1, max_length)
    frame = (
        spark.createDataFrame(pd.DataFrame({"rid": range(len(texts)), "raw_text": list(texts)}))
        .select("rid", cleaned.alias("web_text"))
    )
    probs = _p1(frame, me.STATE["phish360_html_model"])
    return [probs.get(i, np.nan) for i in range(len(texts))]


def read_parquet(path, columns):
    return spark.read.parquet(str(path)).select(*columns).toPandas()


def build_scores(split):
    SCORES_DIR.mkdir(parents=True, exist_ok=True)

    # Zenodo URL + screenshot pairs
    pairs = read_parquet(BASE / "pyspark_output_v2" / f"pairs_{split}.parquet",
                         ["sample_id", "url", "label_num"])
    images = pd.read_csv(BASE / "model_results" / "03_screenshot_mobilenet"
                         / f"image_{split}_predictions.csv")[["sample_id", "prob_phishing"]]
    pairs = pairs.merge(images, on="sample_id").rename(
        columns={"label_num": "label", "prob_phishing": "p_image"})

    # Zenodo URLs (domain-grouped split)
    zurls = read_parquet(BASE / "pyspark_output_v2" / f"url_{split}.parquet",
                         ["url", "label_num"]).rename(columns={"label_num": "label"})

    # Phish360 URL + page text
    p360 = read_parquet(BASE / "phish360_output" / f"phish360_{split}.parquet",
                        ["sample_id", "url", "label", "web_text"])

    frames = {"zenodo_pairs": pairs, "zenodo_urls": zurls, "phish360": p360}
    for name, frame in frames.items():
        urls = frame["url"].astype(str).tolist()
        frame["p_url_zenodo"] = score_zenodo_url(urls)
        frame["p_url_phish360"] = score_phish360_url(urls)
        if name != "phish360":
            # Every Zenodo legitimate URL is a bare home page, so on Zenodo
            # data the Phish360 URL model is also scored on the origin only
            # ("path-neutral"); otherwise "has a path" separates the classes.
            frame["p_url_phish360_origin"] = score_phish360_url(
                [origin_url(u) for u in urls])
        if name == "phish360":
            has_text = frame["web_text"].fillna("").str.strip().str.len() > 0
            texts = frame["web_text"].fillna("").tolist()
            p_html = score_html(texts)
            frame["p_html"] = [p if ok else np.nan for p, ok in zip(p_html, has_text)]
            frame.drop(columns=["web_text"], inplace=True)
        frame["label"] = frame["label"].astype(int)
        before = len(frame)
        frame.dropna(subset=["p_url_zenodo", "p_url_phish360"], inplace=True)
        print(f"{split} {name}: {len(frame)} rows ({before - len(frame)} dropped)", flush=True)
        frame.to_csv(SCORES_DIR / f"{name}_{split}.csv", index=False)
    return frames


SANITY_LEGIT = [
    "https://github.com/torvalds/linux", "https://www.google.com/search?q=weather",
    "https://www.amazon.fr/dp/B08N5WRWNW", "https://fr.wikipedia.org/wiki/Hame%C3%A7onnage",
    "https://www.facebook.com/login.php", "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    "https://www.lemonde.fr/international/article/2024/05/01/test.html",
    "https://www.esprit.tn/formations", "https://news.ycombinator.com/item?id=1",
    "https://stackoverflow.com/questions/231767/what-does-the-yield-keyword-do",
    "https://www.bbc.com/news/world-europe-12345678", "https://docs.python.org/3/library/json.html",
]
SANITY_PHISH = [
    "http://paypal-secure-login.verify-account.com/signin.php",
    "http://192.168.10.5/bank/login.html", "http://secure-update-appleid.com.verify-user.xyz/",
    "http://amaz0n-account-update.com/login?session=12345&id=99",
    "http://login-microsoftonline-secure.com/common/oauth2",
    "https://netflix-billing-update.top/account/verify.php",
]

# ---------------------------------------------------------------- fitting

def mix(first, second, w):
    return w * first + (1 - w) * second


def best_weight(y, first, second, sample_weight=None):
    aucs = {float(w): roc_auc_score(y, mix(first, second, w), sample_weight=sample_weight)
            for w in GRID}
    w = max(aucs, key=lambda k: (round(aucs[k], 6), -abs(k - 0.5)))
    return w, aucs[w]


MAX_FPR = 0.05


def best_threshold(y, score, sample_weight=None):
    """Highest recall whose validation false-positive rate is <= MAX_FPR.

    Maximising F1 picks extreme thresholds here (flag almost everything),
    because the validation sets contain more phishing than legitimate
    samples. A phishing filter is judged first on its false alarms."""
    y = np.asarray(y)
    score = np.asarray(score, dtype=float)
    w = np.ones(len(y)) if sample_weight is None else np.asarray(sample_weight, dtype=float)
    best = None
    for t in np.round(np.arange(0.05, 0.951, 0.01), 2):
        pred = score >= t
        fpr = w[(y == 0) & pred].sum() / w[y == 0].sum()
        tpr = w[(y == 1) & pred].sum() / w[y == 1].sum()
        if fpr <= MAX_FPR and (best is None or tpr > best[1] + 1e-12):
            best = (float(t), tpr, fpr)
    if best is None:
        return 0.95, float("nan")
    return best[0], best[1]


def equal_dataset_weights(*sizes):
    return np.concatenate([np.full(n, 1.0 / n) for n in sizes]) * sum(sizes) / len(sizes)


def metrics(y, score, threshold, sample_weight=None):
    pred = (score >= threshold).astype(int)
    kw = {"sample_weight": sample_weight}
    return {
        "samples": int(len(y)),
        "accuracy": accuracy_score(y, pred, **kw),
        "precision": precision_score(y, pred, zero_division=0, **kw),
        "recall": recall_score(y, pred, zero_division=0, **kw),
        "f1": f1_score(y, pred, zero_division=0, **kw),
        "roc_auc": roc_auc_score(y, score, **kw),
        "pr_auc": average_precision_score(y, score, **kw),
    }


def mode_scores(frames, a, b, alpha):
    """Fused model scores of each mode on its own evaluation data."""
    zp, zu, ph = frames["zenodo_pairs"], frames["zenodo_urls"], frames["phish360"]
    pt = ph.dropna(subset=["p_html"])

    url_only_y = np.concatenate([zu["label"], ph["label"]])
    url_only_s = np.concatenate([
        mix(zu["p_url_zenodo"], zu["p_url_phish360_origin"], alpha),
        mix(ph["p_url_zenodo"], ph["p_url_phish360"], alpha),
    ])
    return {
        "url_only": (url_only_y, url_only_s, equal_dataset_weights(len(zu), len(ph)),
                     np.concatenate([zu["url"], ph["url"]])),
        "url_image": (zp["label"].to_numpy(),
                      mix(mix(zp["p_url_zenodo"], zp["p_image"], a), zp["p_url_phish360_origin"], alpha).to_numpy(),
                      None, zp["url"].to_numpy()),
        "url_text": (pt["label"].to_numpy(),
                     mix(pt["p_url_zenodo"], mix(pt["p_url_phish360"], pt["p_html"], b), alpha).to_numpy(),
                     None, pt["url"].to_numpy()),
    }


def with_reputation(urls, scores, threshold):
    out = []
    for url, s in zip(urls, scores):
        try:
            out.append(adjust_score(float(s), analyse_url(str(url)), threshold)[0])
        except Exception:
            out.append(float(s))
    return np.asarray(out)


def main():
    data = {split: build_scores(split) for split in SPLITS}
    val = data["validation"]

    zp, zu, ph = val["zenodo_pairs"], val["zenodo_urls"], val["phish360"]
    pt = ph.dropna(subset=["p_html"])

    a, auc_a = best_weight(zp["label"], zp["p_url_zenodo"], zp["p_image"])
    b, auc_b = best_weight(pt["label"], pt["p_url_phish360"], pt["p_html"])
    alpha_y = np.concatenate([zu["label"], ph["label"]])
    alpha_w = equal_dataset_weights(len(zu), len(ph))
    alpha, auc_alpha = best_weight(
        alpha_y,
        np.concatenate([zu["p_url_zenodo"], ph["p_url_zenodo"]]),
        np.concatenate([zu["p_url_phish360_origin"], ph["p_url_phish360"]]),
        sample_weight=alpha_w,
    )
    print(f"a={a} (val AUC {auc_a:.4f}), b={b} (val AUC {auc_b:.4f}), "
          f"alpha={alpha} (val AUC {auc_alpha:.4f})", flush=True)

    thresholds = {}
    for mode, (y, s, w, _urls) in mode_scores(val, a, b, alpha).items():
        thresholds[mode], f1 = best_threshold(y, s, w)
        print(f"threshold {mode} = {thresholds[mode]} (val recall {f1:.4f} at FPR <= {MAX_FPR})", flush=True)
    thresholds["full_multimodal"] = round(
        (thresholds["url_image"] + thresholds["url_text"]) / 2, 2)

    report = {"fitted": {"a": a, "b": b, "alpha": alpha, "thresholds": thresholds},
              "validation_auc": {"a": auc_a, "b": auc_b, "alpha": auc_alpha},
              "test": {}}

    default = {"a": 0.5, "b": 0.5, "alpha": 0.5}
    for name, params, thr in (("default_0.5", default, None),
                              ("fitted", {"a": a, "b": b, "alpha": alpha}, thresholds)):
        for mode, (y, s, w, urls) in mode_scores(data["test"], **params).items():
            t = 0.5 if thr is None else thr[mode]
            report["test"].setdefault(mode, {})[name] = metrics(y, s, t, w)
            report["test"][mode][name + "+reputation"] = metrics(
                y, with_reputation(urls, s, t), t, w)

    for mode, rows in report["test"].items():
        print(f"\nTEST {mode}")
        for name, m in rows.items():
            print(f"  {name:24s} acc={m['accuracy']:.3f} prec={m['precision']:.3f} "
                  f"rec={m['recall']:.3f} f1={m['f1']:.3f} auc={m['roc_auc']:.3f}")

    # Sanity check: real legitimate pages WITH a path (absent from the
    # Zenodo legitimate data) and typical phishing URLs, URL-only mode,
    # model score only (no reputation rules).
    sanity = SANITY_LEGIT + SANITY_PHISH
    zs, ps = score_zenodo_url(sanity), score_phish360_url(sanity)
    thr = thresholds["url_only"]
    report["sanity_url_only"] = []
    print(f"\nSANITY url_only (threshold {thr})")
    for i, url in enumerate(sanity):
        fused = mix(zs[i], ps[i], alpha)
        expected = int(url in SANITY_PHISH)
        report["sanity_url_only"].append(
            {"url": url, "expected": expected, "score": fused, "ok": int(fused >= thr) == expected})
        print(f"  {'OK ' if int(fused >= thr) == expected else 'BAD'} {fused:.2f} {url}")

    REPORT_FILE.write_text(json.dumps(report, indent=2), encoding="utf-8")

    if not BACKUP_FILE.exists():
        shutil.copy2(CONFIG_FILE, BACKUP_FILE)

    config = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    # The v2 text model is length-robust: the short-text down-weighting
    # fitted for the old model (fit_text_reliability.py) no longer applies.
    if (PHISH360_DIR := BASE / "phish360_output" / "models" / "html_v2").exists():
        config.pop("text_reliability", None)
    config.update({
        "version": "2.1.0",
        "weights": {"a": a, "b": b, "alpha": alpha},
        "threshold": thresholds["url_only"],
        "thresholds_by_mode": thresholds,
        "validated_modes": ["url_only", "url_image", "url_text"],
        "status": "validation_fitted",
        "selection_metric": "validation_roc_auc (weights, grid step 0.05)",
        "threshold_selection_metric": f"max validation recall with false-positive rate <= {MAX_FPR} (per analysis mode)",
        "fit_report": "fusion_fit_report.json",
        "fit_notes": [
            "a fitted on Zenodo URL + screenshot validation pairs.",
            "b fitted on Phish360 URL + page-text validation samples.",
            "alpha fitted on Zenodo and Phish360 validation URLs, each dataset weighted equally.",
            "On Zenodo data the Phish360 URL model is scored on scheme://host only "
            "(path-neutral), because every Zenodo legitimate URL is a bare home page.",
            "full_multimodal threshold = mean of url_image and url_text: "
            "no aligned URL + screenshot + text sample exists, so it is not validated.",
            "The screenshot model selected its checkpoint on the same validation split "
            "(best F1), so 'a' may be slightly optimistic.",
        ],
    })
    CONFIG_FILE.write_text(json.dumps(config, indent=2), encoding="utf-8")
    print("\nWrote", CONFIG_FILE, "and", REPORT_FILE)


if __name__ == "__main__":
    main()
