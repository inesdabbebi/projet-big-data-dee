"""
Retrain the Zenodo URL model on the DOMAIN ONLY (scheme://host).

Why
---
In the Zenodo URL data every legitimate URL is a bare home page
("https://pwc.com"): 0 % of them have a path or a query, while 83 % of
the phishing URLs do. The previous model (url_live_gbt_api) therefore
learned "the URL has a path => phishing" and scored real pages such as
https://github.com/torvalds/linux at about 0.97.

This script computes the same 12 lexical features (zenodo_live_features)
on the origin of each URL only, so both classes are described the same
way, and trains a Spark GBT on the existing domain-grouped splits
(pyspark_output_v2/url_{train,validation,test}.parquet).

Run it inside the Docker image (the project folder must be writable):

    docker compose run --rm -v "<project>:/project" phishguard \
        python /project/phishing_backend_test/train_zenodo_host_model.py

Output: model_results/02_url_network/url_host_gbt_api/ and
        model_results/02_url_network/url_host_gbt_metrics.json
"""

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(HERE))

from zenodo_live_features import FEATURES, origin_url, extract_zenodo_host_features  # noqa: E402

from pyspark.sql import SparkSession  # noqa: E402
from pyspark.ml import Pipeline  # noqa: E402
from pyspark.ml.feature import VectorAssembler  # noqa: E402
from pyspark.ml.classification import GBTClassifier  # noqa: E402
from pyspark.ml.evaluation import BinaryClassificationEvaluator  # noqa: E402

DATA = BASE / "pyspark_output_v2"
OUT_DIR = BASE / "model_results" / "02_url_network"
MODEL_DIR = OUT_DIR / "url_host_gbt_api"
METRICS_FILE = OUT_DIR / "url_host_gbt_metrics.json"
SEED = 42


def featurize(spark, split):
    frame = (
        spark.read.parquet(str(DATA / f"url_{split}.parquet"))
        .select("url", "label_num")
        .toPandas()
    )
    rows = []
    for url, label in zip(frame["url"], frame["label_num"]):
        try:
            features = extract_zenodo_host_features(url)
        except ValueError:
            continue
        features["label"] = float(label)
        features["origin"] = origin_url(url)
        rows.append(features)
    out = pd.DataFrame(rows)
    print(f"{split}: {len(out)} rows, classes {out['label'].value_counts().to_dict()}", flush=True)
    return out


def metrics(predictions, threshold=0.5):
    pdf = predictions.select("label", "p").toPandas()
    y = pdf["label"].astype(int)
    pred = (pdf["p"] >= threshold).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    evaluator = BinaryClassificationEvaluator(labelCol="label", rawPredictionCol="rawPrediction")
    return {
        "samples": len(y),
        "accuracy": (tp + tn) / len(y),
        "precision": precision,
        "recall": recall,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
        "roc_auc": evaluator.evaluate(predictions, {evaluator.metricName: "areaUnderROC"}),
        "pr_auc": evaluator.evaluate(predictions, {evaluator.metricName: "areaUnderPR"}),
        "tn": tn, "fp": fp, "fn": fn, "tp": tp,
    }


def main():
    spark = (
        SparkSession.builder.master("local[2]")
        .appName("zenodo-host-url-training")
        .config("spark.driver.memory", "2g")
        .config("spark.ui.enabled", "false")
        .config("spark.sql.shuffle.partitions", "4")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")

    frames = {split: spark.createDataFrame(featurize(spark, split)) for split in ("train", "validation", "test")}

    pipeline = Pipeline(stages=[
        VectorAssembler(inputCols=FEATURES, outputCol="features"),
        GBTClassifier(labelCol="label", featuresCol="features", maxIter=120,
                      maxDepth=5, stepSize=0.1, subsamplingRate=0.8, seed=SEED),
    ])
    model = pipeline.fit(frames["train"])

    from pyspark.ml.functions import vector_to_array
    from pyspark.sql import functions as F

    results = {}
    for split in ("validation", "test"):
        predictions = model.transform(frames[split]).withColumn(
            "p", vector_to_array(F.col("probability"))[1]
        )
        results[split] = metrics(predictions)
        print(split, json.dumps(results[split], indent=2), flush=True)

    model.write().overwrite().save(str(MODEL_DIR))

    METRICS_FILE.write_text(json.dumps({
        "model": "GBTClassifier on origin-only lexical features",
        "feature_version": "live_lexical_v1_origin",
        "features": FEATURES,
        "input": "scheme://host of the submitted URL (path, query and fragment removed)",
        "reason": ("Zenodo legitimate URLs are all bare home pages, so path-based "
                   "features let the previous model learn a shortcut."),
        "splits": "pyspark_output_v2/url_{train,validation,test}.parquet (grouped by registrable domain)",
        "threshold": 0.5,
        "seed": SEED,
        "validation_metrics": results["validation"],
        "test_metrics": results["test"],
    }, indent=2), encoding="utf-8")

    print("Saved", MODEL_DIR)
    spark.stop()


if __name__ == "__main__":
    main()
