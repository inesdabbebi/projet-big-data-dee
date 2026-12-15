"""Explain the Phish360 TF-IDF + logistic regression text model on one text.

Prints the pipeline stages, the probability for a few texts, and for each word
of the text its contribution (tf-idf weight x coefficient) to the log-odds of phishing.
Run inside the Docker image with PHISHGUARD_BASE=/project.
"""
import math
import os
import sys

os.environ.setdefault("PHISHGUARD_BASE", "/project")
import model_engine as engine  # noqa: E402
from pyspark.ml import PipelineModel  # noqa: E402
from pyspark.ml.feature import CountVectorizerModel, HashingTF, IDFModel  # noqa: E402
from pyspark.ml.classification import LogisticRegressionModel  # noqa: E402

TEXTS = {
    "chatgpt_fr": ("Bienvenue sur ChatGPT ! ChatGPT est un assistant conversationnel développé par OpenAI "
                   "qui vous permet de poser des questions, rédiger des documents, apprendre de nouvelles "
                   "notions et explorer différentes idées. Se connecter Inscription gratuite "
                   "Par quoi commençons-nous ? Envoyer un message à ChatGPT"),
    "chatgpt_en": ("Welcome to ChatGPT! ChatGPT is a conversational assistant developed by OpenAI that lets you "
                   "ask questions, write documents, learn new things and explore ideas. Log in Sign up for free "
                   "Where should we begin? Message ChatGPT"),
    "news_fr": "Le Monde. Actualités en France et dans le monde. Politique, économie, culture, sport et sciences.",
    "news_en": "BBC News. Latest news from the UK and around the world. Politics, business, culture and sport.",
    "phish_en": "Your account has been suspended. Verify your identity now. Enter your password and credit card number.",
}
if len(sys.argv) > 1:
    TEXTS = {"argv": open(sys.argv[1], encoding="utf-8").read()}

engine.load_everything()
spark = engine.STATE["spark"]
model = engine.STATE["phish360_html_model"]
print("stages:", [type(s).__name__ for s in model.stages])

for name, text in TEXTS.items():
    print(f"\n=== {name}: p(phishing) = {engine.predict_html(text):.3f}")

# Contribution of every word for the first text
stages = model.stages
lr = next(s for s in stages if isinstance(s, LogisticRegressionModel))
idf = next((s for s in stages if isinstance(s, IDFModel)), None)
cv = next((s for s in stages if isinstance(s, CountVectorizerModel)), None)
htf = next((s for s in stages if isinstance(s, HashingTF)), None)
coef = lr.coefficients.toArray()
print("\nintercept:", round(lr.intercept, 3), "n_features:", len(coef))

text = next(iter(TEXTS.values())) if len(sys.argv) > 1 else TEXTS["chatgpt_fr"]
frame = spark.createDataFrame([(text.lower(),)], ["web_text"])
# run every stage except LR to get the feature vector
cur = frame
for s in stages:
    if s is lr:
        break
    cur = s.transform(cur)
row = cur.collect()[0].asDict()
feat_col = lr.getFeaturesCol()
vec = row[feat_col]
tok_cols = [k for k, v in row.items() if isinstance(v, list)]
tokens = row[tok_cols[-1]] if tok_cols else []
print("token column:", tok_cols[-1] if tok_cols else None, "| n tokens:", len(tokens))

contrib = {}
if cv is not None:
    vocab = cv.vocabulary
    index = {w: i for i, w in enumerate(vocab)}
    for w in set(tokens):
        i = index.get(w)
        if i is not None and i < len(vec):
            contrib[w] = float(vec[i]) * coef[i]
        else:
            contrib[w] = None
elif htf is not None:
    for w in set(tokens):
        i = htf.indexOf(w)
        contrib[w] = float(vec[i]) * coef[i] if vec[i] else 0.0

known = {w: c for w, c in contrib.items() if c is not None}
unknown = sorted(w for w, c in contrib.items() if c is None)
print("\nwords that push towards PHISHING:")
for w, c in sorted(known.items(), key=lambda x: -x[1])[:15]:
    if c > 0:
        print(f"  {w:20s} +{c:.3f}")
print("\nwords that push towards LEGITIMATE:")
for w, c in sorted(known.items(), key=lambda x: x[1])[:15]:
    if c < 0:
        print(f"  {w:20s} {c:.3f}")
print("\nwords unknown to the model (ignored):", len(unknown), unknown[:40])
print("sum of word contributions:", round(sum(known.values()), 3), "+ intercept", round(lr.intercept, 3),
      "=> p =", round(1 / (1 + math.exp(-(sum(known.values()) + lr.intercept))), 3))
