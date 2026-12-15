"""Retrain the Phish360 text model without the "short text => phishing" shortcut.

Problem: in Phish360 training data, texts under 1,000 characters are ~90 %
phishing, so the old TF-IDF + logistic regression gives ~86 % to ANY short
text (ChatGPT, Google, a login page...), whatever the words.

Fix:
  1. Length augmentation: every training page also contributes excerpts of
     random length (20 to 1,500 characters, prefix and random window), for
     BOTH classes, so text length no longer predicts the label.
  2. L2 normalisation of the TF-IDF vector, so long texts do not get larger
     feature vectors than short ones.
  3. Balanced class weights, so a text without informative words sits near
     0.5 instead of the phishing prior.
regParam is chosen on validation (PR-AUC on full texts + excerpts).

Outputs: phish360_output/models/html_v2/ and html_model_config.json
(the previous config is kept as html_model_config.v1.json).
"""
import json
import random
import shutil
from pathlib import Path

from pyspark.ml import Pipeline, PipelineModel
from pyspark.ml.classification import LogisticRegression
from pyspark.ml.evaluation import BinaryClassificationEvaluator
from pyspark.ml.feature import HashingTF, IDF, Normalizer, RegexTokenizer
from pyspark.sql import SparkSession, functions as F, types as T

BASE = Path("/project/phish360_output")
OUT_DIR = BASE / "models" / "html_v2"
CONFIG = BASE / "html_model_config.json"
MAX_LEN = 20000
SEED = 42

spark = (SparkSession.builder.master("local[2]").appName("text_v2")
         .config("spark.driver.memory", "3g").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")

old = PipelineModel.load(str(BASE / "models" / "html"))
tok_old = old.stages[0]
print("old tokenizer pattern:", repr(tok_old.getPattern()), "gaps:", tok_old.getGaps(),
      "minTokenLength:", tok_old.getMinTokenLength())


def clean(col):
    """Same cleaning as the API (Notebook 04 + 06)."""
    c = F.substring(F.trim(F.coalesce(col, F.lit(""))), 1, 100000)
    c = F.lower(F.trim(c))
    c = F.regexp_replace(c, r"\s+", " ")
    return F.substring(c, 1, MAX_LEN)


def load(split):
    df = spark.read.parquet(str(BASE / f"phish360_{split}.parquet"))
    return (df.select("sample_id", F.col("label").cast("double").alias("label"), clean(F.col("web_text")).alias("web_text"))
            .filter(F.length("web_text") > 0))


def excerpts(text, n, rng):
    """n excerpts of random length, cut on word boundaries."""
    out = []
    for i in range(n):
        size = int(round(10 ** rng.uniform(1.3, 3.18)))  # ~20 .. 1,500 chars
        if size >= len(text):
            continue
        start = 0 if i % 2 == 0 else rng.randint(0, len(text) - size)
        piece = text[start:start + size]
        if start > 0 and " " in piece:
            piece = piece[piece.index(" ") + 1:]
        if " " in piece:
            piece = piece[:piece.rindex(" ")]
        piece = piece.strip()
        if len(piece) >= 8:
            out.append(piece)
    return out


def augment(df, n, seed):
    def fn(rows):
        rng = random.Random(seed)
        for r in rows:
            yield (r.sample_id, r.label, r.web_text)
            for j, e in enumerate(excerpts(r.web_text, n, rng)):
                yield (f"{r.sample_id}#x{j}", r.label, e)
    schema = T.StructType([T.StructField("sample_id", T.StringType()), T.StructField("label", T.DoubleType()),
                           T.StructField("web_text", T.StringType())])
    return spark.createDataFrame(df.rdd.mapPartitions(fn), schema)


def excerpts_only(df, seed):
    aug = augment(df, 2, seed)
    return aug.filter(F.col("sample_id").contains("#x"))


train, val, test = load("train"), load("validation"), load("test")
train_aug = augment(train, 4, SEED).cache()
counts = {int(r["label"]): r["count"] for r in train_aug.groupBy("label").count().collect()}
w1 = (counts[0] + counts[1]) / (2.0 * counts[1])
w0 = (counts[0] + counts[1]) / (2.0 * counts[0])
train_aug = train_aug.withColumn("w", F.when(F.col("label") == 1, w1).otherwise(w0))
print("train rows:", train.count(), "augmented:", train_aug.count(), "by label:", counts)

val_x = excerpts_only(val, SEED + 1).cache()
test_x = excerpts_only(test, SEED + 2).cache()

pr = BinaryClassificationEvaluator(labelCol="label", rawPredictionCol="rawPrediction", metricName="areaUnderPR")
roc = BinaryClassificationEvaluator(labelCol="label", rawPredictionCol="rawPrediction", metricName="areaUnderROC")


def build(reg):
    return Pipeline(stages=[
        RegexTokenizer(inputCol="web_text", outputCol="tokens", pattern=tok_old.getPattern(),
                       gaps=tok_old.getGaps(), minTokenLength=tok_old.getMinTokenLength(), toLowercase=True),
        HashingTF(inputCol="tokens", outputCol="tf", numFeatures=65536),
        IDF(inputCol="tf", outputCol="tfidf", minDocFreq=2),
        Normalizer(inputCol="tfidf", outputCol="features", p=2.0),
        LogisticRegression(featuresCol="features", labelCol="label", weightCol="w", regParam=reg,
                           elasticNetParam=0.0, maxIter=200),
    ])


best = None
for reg in [0.001, 0.003, 0.01, 0.03]:
    m = build(reg).fit(train_aug)
    full_pr = pr.evaluate(m.transform(val))
    short_pr = pr.evaluate(m.transform(val_x))
    score = (full_pr + short_pr) / 2
    print(f"reg={reg}: val PR-AUC full={full_pr:.4f} excerpts={short_pr:.4f}")
    if best is None or score > best[0]:
        best = (score, reg, m)

_, reg, model = best
print("chosen regParam:", reg)


from pyspark.ml.functions import vector_to_array  # noqa: E402


def scored(df):
    return model.transform(df).select("label", vector_to_array("probability")[1].alias("p"), F.length("web_text").alias("n"))


def choose_threshold(df):
    rows = scored(df).collect()
    best_t = None
    for t in [x / 100 for x in range(10, 96)]:
        tp = sum(1 for r in rows if r.p >= t and r.label == 1); fp = sum(1 for r in rows if r.p >= t and r.label == 0)
        fn = sum(1 for r in rows if r.p < t and r.label == 1)
        prec = tp / max(1, tp + fp); rec = tp / max(1, tp + fn); f1 = 2 * prec * rec / max(1e-9, prec + rec)
        if best_t is None or f1 > best_t[1]:
            best_t = (t, f1)
    return best_t[0]


def report(df, thr):
    rows = scored(df).collect()
    tp = sum(1 for r in rows if r.p >= thr and r.label == 1); fp = sum(1 for r in rows if r.p >= thr and r.label == 0)
    fn = sum(1 for r in rows if r.p < thr and r.label == 1); tn = len(rows) - tp - fp - fn
    prec = tp / max(1, tp + fp); rec = tp / max(1, tp + fn)
    short_legit = [r for r in rows if r.label == 0 and r.n < 1000]
    t = model.transform(df)
    return {"accuracy": (tp + tn) / len(rows), "precision": prec, "recall": rec,
            "f1": 2 * prec * rec / max(1e-9, prec + rec), "roc_auc": roc.evaluate(t), "pr_auc": pr.evaluate(t),
            "fpr_short_legit": sum(1 for r in short_legit if r.p >= thr) / max(1, len(short_legit)), "rows": len(rows)}


thr = choose_threshold(val)
test_full = report(test, thr)
test_short = report(test_x, thr)
print("threshold (validation F1):", thr)
print("test full texts:", json.dumps({k: round(v, 4) for k, v in test_full.items()}))
print("test excerpts  :", json.dumps({k: round(v, 4) for k, v in test_short.items()}))

# old model on the same excerpts, for comparison
old_t = old.transform(test_x)
print("OLD model test excerpts: PR-AUC", round(pr.evaluate(old_t), 4), "ROC-AUC", round(roc.evaluate(old_t), 4))

demo = ["bienvenue sur chatgpt !",
        "bienvenue sur chatgpt ! chatgpt est un assistant conversationnel développé par openai qui vous permet de poser des questions, rédiger des documents, apprendre de nouvelles notions et explorer différentes idées. se connecter inscription gratuite",
        "welcome back log in to continue to chatgpt email address password continue don't have an account? sign up",
        "bbc news. latest news from the uk and around the world. politics, business, culture and sport.",
        "google search images gmail sign in",
        "your account has been suspended. verify your identity now. enter your password and credit card number.",
        "paypal: we noticed unusual activity. confirm your billing information within 24 hours or your account will be limited.",
        "apple id locked. sign in to unlock your account and update your payment details."]
for t, r in zip(demo, scored(spark.createDataFrame([(0.0, t) for t in demo], ["label", "web_text"])).collect()):
    print(f"  {r.p:.3f}  {t[:70]}")

if OUT_DIR.exists():
    shutil.rmtree(OUT_DIR)
model.write().overwrite().save(str(OUT_DIR))
if not (BASE / "html_model_config.v1.json").exists():
    shutil.copy(CONFIG, BASE / "html_model_config.v1.json")
cfg = {
    "model": "TF-IDF (L2) + Logistic Regression, length-augmented v2",
    "text_column": "web_text",
    "max_text_length": MAX_LEN,
    "num_features": 65536,
    "best_reg_param": reg,
    "threshold": thr,
    "selection_metric": "validation PR-AUC (full texts + excerpts)",
    "test_metrics": {k: test_full[k] for k in ["accuracy", "precision", "recall", "f1", "roc_auc", "pr_auc"]},
    "test_metrics_excerpts": test_short,
    "note": "Retrained with random-length excerpts of both classes, L2-normalised TF-IDF and balanced class weights "
            "so that text length no longer predicts phishing (train_text_model_v2.py).",
}
CONFIG.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
print("saved", OUT_DIR)
