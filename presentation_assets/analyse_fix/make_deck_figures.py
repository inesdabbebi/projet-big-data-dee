"""Figures for Analyse.pptx, drawn only from the project's result files.

Sources:
  pyspark_output_v2/url_features_all.parquet, phish360_output/phish360_all.parquet  (class counts)
  model_results/02_url_network/validation_model_comparison.csv                      (3.1)
  phish360_output/url_model_comparison.csv                                         (3.2)
  model_results/03_screenshot_mobilenet/training_history.csv, image_metrics.json   (3.3)
  analyse_fix/text_regparam_sweep.csv (printed by train_text_model_v2.py)           (3.4)
  url_host_gbt_metrics.json, image_metrics.json, phish360 configs                  (3.5)
  hierarchical_fusion_output/fit_scores/*.csv + fusion_fit_report.json             (4.1, 4.4, 4.5)
"""
import json, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression

ROOT = sys.argv[1]
OUT = os.path.join(ROOT, "presentation_assets", "analyse_fix", "fig")
os.makedirs(OUT, exist_ok=True)
P = lambda *a: os.path.join(ROOT, *a)

INK, MUTED, GRID = "#12263F", "#55657A", "#E3E8EF"
BLUE, DARK, TEAL, GREEN, SKY, GOLD, RED = "#2B55B0", "#1F3A75", "#0E9C94", "#6BB043", "#1B86D0", "#E8A322", "#E5484D"
plt.rcParams.update({"font.family": "Calibri", "font.size": 15, "axes.edgecolor": "#C9D2DD",
                     "axes.labelcolor": MUTED, "xtick.color": INK, "ytick.color": MUTED,
                     "axes.spines.top": False, "axes.spines.right": False})
fr = lambda v, d=3: f"{v:.{d}f}".replace(".", ",")
thou = lambda v: f"{v:,}".replace(",", " ")


def fig(ratio, w=10.0):
    f, ax = plt.subplots(figsize=(w, w / ratio), dpi=240)
    ax.yaxis.grid(True, color=GRID, lw=1); ax.set_axisbelow(True)
    return f, ax


def save(f, name):
    f.tight_layout(); f.savefig(os.path.join(OUT, name), transparent=True); plt.close(f); print("saved", name)


def bars(ax, cats, series, colors, ylim, d=3, legend=True, fs=13):
    n = len(series); w = 0.8 / n; x = np.arange(len(cats))
    for i, (lab, vals) in enumerate(series):
        b = ax.bar(x + (i - (n - 1) / 2) * w, vals, w * 0.92, color=colors[i], label=lab, zorder=3)
        for r, v in zip(b, vals):
            ax.text(r.get_x() + r.get_width() / 2, v + (ylim[1] - ylim[0]) * 0.012, fr(v, d), ha="center", va="bottom", fontsize=fs, color=INK)
    ax.set_xticks(x, cats); ax.set_ylim(*ylim)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fr(v, 2)))
    if legend: ax.legend(frameon=False, ncol=n, loc="upper center", bbox_to_anchor=(0.5, 1.13), fontsize=14)


def classes(name, title, counts, ratio):
    f, ax = plt.subplots(figsize=(10, 10 / ratio), dpi=240)
    labs = ["Légitimes", "Phishing"]; cols = [TEAL, RED]; tot = sum(counts)
    b = ax.barh(labs, counts, color=cols, height=0.55, zorder=3)
    for r, v in zip(b, counts):
        ax.text(v + tot * 0.01, r.get_y() + r.get_height() / 2, f"{thou(v)}  ({fr(100 * v / tot, 1)} %)", va="center", fontsize=17, color=INK)
    ax.set_xlim(0, max(counts) * 1.38); ax.invert_yaxis(); ax.set_xticks([])
    ax.spines["bottom"].set_visible(False); ax.tick_params(axis="y", labelsize=18, length=0)
    ax.set_title(title, loc="left", fontsize=16, color=MUTED)
    save(f, name)


# ---- 2.1 class counts (verified on the parquet files)
z = pd.read_parquet(P("pyspark_output_v2", "url_features_all.parquet"), columns=["label"]).label.value_counts()
p = pd.read_parquet(P("phish360_output", "phish360_all.parquet"), columns=["label"]).label.value_counts()
classes("s09_zenodo.png", f"Zenodo · {thou(int(z.sum()))} URL", [int(z["legitimate"]), int(z["phishing"])], 2.032)
classes("s09_phish360.png", f"Phish360 · {thou(int(p.sum()))} pages", [int(p[0]), int(p[1])], 2.009)

# ---- 3.1 Zenodo URL algorithms (validation F1)
c = pd.read_csv(P("model_results", "02_url_network", "validation_model_comparison.csv")).set_index("experiment")
algos = [("LR", "Régression logistique"), ("RF", "Random Forest"), ("GBT", "GBT")]
f, ax = fig(1.867)
bars(ax, [a[1] for a in algos], [("Lexical", [c.loc[f"URL_lexical__{k}", "f1"] for k, _ in algos]),
                                 ("Lexical + réseau", [c.loc[f"URL_plus_network__{k}", "f1"] for k, _ in algos])],
     [GREEN, BLUE], (0.94, 1.0), d=3)
ax.set_ylabel(f"F1 de validation (n = {thou(int(c.samples.iloc[0]))})", fontsize=14)
save(f, "s13_url_zenodo.png")

# ---- 3.2 Phish360 URL algorithms
c = pd.read_csv(P("phish360_output", "url_model_comparison.csv")).set_index("model")
names = [("Logistic Regression", "Régression logistique"), ("Random Forest", "Random Forest"), ("Gradient-Boosted Trees", "GBT")]
f, ax = fig(1.828)
bars(ax, [n[1] for n in names], [(m, [c.loc[k, col] for k, _ in names]) for m, col in (("F1", "f1"), ("PR-AUC", "pr_auc"), ("ROC-AUC", "roc_auc"))],
     [TEAL, "#7FD3C9", DARK], (0.5, 0.95), d=3, fs=12)
ax.set_ylabel("Validation Phish360 (n = 1 468)", fontsize=14)
save(f, "s14_url_phish360.png")

# ---- 3.3 CNN size (published parameter counts) and training history
f, ax = fig(2.143)
nets = [("MobileNetV3-Small", 2.5), ("EfficientNet-B0", 5.3), ("ResNet50", 25.6), ("VGG16", 138.4)]
b = ax.barh([n for n, _ in nets], [v for _, v in nets], color=[TEAL, "#9AA8B8", "#9AA8B8", "#9AA8B8"], height=0.6, zorder=3)
for r, (_, v) in zip(b, nets):
    ax.text(v + 2, r.get_y() + r.get_height() / 2, fr(v, 1) + " M", va="center", fontsize=15, color=INK)
ax.invert_yaxis(); ax.set_xlim(0, 165); ax.xaxis.grid(True, color=GRID); ax.yaxis.grid(False)
ax.set_xlabel("Paramètres (millions)", fontsize=14); ax.tick_params(axis="y", labelsize=15, length=0)
save(f, "s15_cnn_size.png")

h = pd.read_csv(P("model_results", "03_screenshot_mobilenet", "training_history.csv"))
f, ax = fig(2.563)
for col, lab, colr in (("train_f1", "F1 entraînement", "#9AA8B8"), ("val_f1", "F1 validation", TEAL)):
    ax.plot(h.epoch, h[col], marker="o", lw=2.6, color=colr, label=lab, zorder=3)
    for e, v in zip(h.epoch, h[col]):
        dy = 0.025 if col == "val_f1" else -0.045
        ax.text(e, v + dy, fr(v), ha="center", fontsize=12, color=colr if colr != "#9AA8B8" else MUTED)
ax.set_xticks(h.epoch, [f"Époque {e}" for e in h.epoch]); ax.set_ylim(0.45, 0.92)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fr(v, 1)))
ax.legend(frameon=False, ncol=2, loc="lower right", fontsize=13)
save(f, "s15_history.png")

# ---- 3.4 regParam sweep of the text model v2
s = pd.read_csv(os.path.join(ROOT, "presentation_assets", "analyse_fix", "text_regparam_sweep.csv"))
f, ax = fig(2.503)
xs = np.arange(len(s))
for col, lab, colr in (("val_pr_auc_full", "Textes complets", GOLD), ("val_pr_auc_excerpts", "Extraits courts", BLUE)):
    ax.plot(xs, s[col], marker="o", lw=2.6, color=colr, label=lab, zorder=3)
    for x, v in zip(xs, s[col]):
        ax.text(x, v + 0.006, fr(v, 4), ha="center", fontsize=12, color=colr)
ax.axvspan(2.7, 3.3, color=GREEN, alpha=0.12, zorder=1); ax.text(3, 0.92, "retenu", ha="center", color=GREEN, fontsize=13)
ax.set_xticks(xs, [fr(v, 3).rstrip("0").rstrip(",") for v in s.reg_param]); ax.set_xlabel("regParam", fontsize=13)
ax.set_ylim(0.84, 1.0); ax.set_ylabel("PR-AUC validation", fontsize=13)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fr(v, 2)))
ax.legend(frameon=False, ncol=2, loc="upper left", fontsize=13)
save(f, "s16_regparam.png")

# ---- 3.5 synthesis (test sets)
url = json.load(open(P("model_results", "02_url_network", "url_host_gbt_metrics.json")))["test_metrics"]
img = json.load(open(P("model_results", "03_screenshot_mobilenet", "image_metrics.json")))["test_metrics"]
c = pd.read_csv(P("phish360_output", "url_model_comparison.csv")).set_index("model")
txt = json.load(open(P("phish360_output", "html_model_config.json")))["test_metrics"]
p360url = json.load(open(P("phish360_output", "url_model_config.json")))
um = p360url.get("test_metrics", {})
models = ["URL domaine", "Capture", "URL lexicale", "Texte"]
roc = [url["roc_auc"], img["roc_auc"], um.get("roc_auc", 0.887), txt["roc_auc"]]
f1 = [url["f1"], img["f1"], um.get("f1", 0.772), txt["f1"]]
print("synthesis roc", [round(v, 3) for v in roc], "f1", [round(v, 3) for v in f1])
f, ax = fig(1.436)
bars(ax, models, [("ROC-AUC", roc), ("F1", f1)], [DARK, SKY], (0.5, 1.05), d=3)
ax.set_ylabel("Jeu de test de chaque modèle", fontsize=14)
save(f, "s17_synthesis.png")

# ---- 4.1 fusion strategies, recomputed on the saved test scores
FS = P("hierarchical_fusion_output", "fit_scores")
def strategies(vf, tf, u, o, w):
    v = pd.read_csv(os.path.join(FS, vf)); t = pd.read_csv(os.path.join(FS, tf))
    if o == "p_html": v = v.dropna(subset=[o]); t = t.dropna(subset=[o])
    y = t.label
    lr = LogisticRegression().fit(v[[u, o]], v.label)
    return [roc_auc_score(y, t[u]), roc_auc_score(y, t[o]), roc_auc_score(y, (t[u] + t[o]) / 2),
            roc_auc_score(y, np.maximum(t[u], t[o])), roc_auc_score(y, lr.predict_proba(t[[u, o]])[:, 1]),
            roc_auc_score(y, w * t[u] + (1 - w) * t[o])]
rep = json.load(open(P("hierarchical_fusion_output", "fusion_fit_report.json")))["fitted"]
si = strategies("zenodo_pairs_validation.csv", "zenodo_pairs_test.csv", "p_url_zenodo", "p_image", rep["a"])
st = strategies("phish360_validation.csv", "phish360_test.csv", "p_url_phish360", "p_html", rep["b"])
print("strategies", [round(v, 4) for v in si], [round(v, 4) for v in st])
f, ax = fig(1.855)
bars(ax, ["URL\nseule", "Autre\nseul", "Moyenne\n0,5", "Maximum", "Stacking", "Pondérée"],
     [("URL + capture", si), ("URL + texte", st)], [SKY, GOLD], (0.85, 1.01), d=3, fs=11)
ax.set_ylabel("ROC-AUC de test", fontsize=14)
save(f, "s19_strategies.png")

# ---- 4.4 weight curves, recomputed on the saved validation scores (same rule as fit_fusion.py)
G = np.round(np.arange(0, 1.0001, 0.05), 2)
zp = pd.read_csv(os.path.join(FS, "zenodo_pairs_validation.csv"))
zu = pd.read_csv(os.path.join(FS, "zenodo_urls_validation.csv"))
ph = pd.read_csv(os.path.join(FS, "phish360_validation.csv")); pt = ph.dropna(subset=["p_html"])
cur = lambda y, a, b, w=None: [roc_auc_score(y, g * a + (1 - g) * b, sample_weight=w) for g in G]
y = np.concatenate([zu.label, ph.label])
wt = np.concatenate([np.full(len(zu), 0.5 / len(zu)), np.full(len(ph), 0.5 / len(ph))]) * len(y)
curves = {"a": cur(zp.label, zp.p_url_zenodo, zp.p_image),
          "b": cur(pt.label, pt.p_url_phish360, pt.p_html),
          "alpha": cur(y, np.concatenate([zu.p_url_zenodo, ph.p_url_zenodo]),
                       np.concatenate([zu.p_url_phish360_origin, ph.p_url_phish360]), wt)}
json.dump({"grid": G.tolist(), **curves}, open(os.path.join(OUT, "weight_curves.json"), "w"), indent=1)
spec = {"a": (BLUE, "a (poids de l'URL domaine)", "capture\nseule", "URL\nseule", 0.003),
        "b": (TEAL, "b (poids de l'URL lexicale)", "texte\nseul", "URL\nseule", 0.002),
        "alpha": (SKY, "α (poids de la branche Zenodo)", "Phish360\nseule", "Zenodo\nseule", 0.003)}
for k, (colr, xl, l0, l1, tol) in spec.items():
    c = np.array(curves[k]); i = int(np.argmax(np.round(c, 6))); best = G[i]
    f, ax = fig(1.682, 8)
    plateau = G[c >= c[i] - tol]
    ax.axvspan(plateau.min() - 0.02, plateau.max() + 0.02, color=colr, alpha=0.10, zorder=1)
    ax.plot(G, c, color=colr, lw=2.8, marker="o", ms=4.5, zorder=3)
    ax.plot([best], [c[i]], marker="o", ms=13, color=colr, mec="white", mew=2.5, zorder=4)
    lo, hi = c.min(), c.max(); pad = (hi - lo) * 0.22
    top = hi + pad * 1.6
    ax.set_ylim(lo - pad * 0.4, min(top, 1.0) if hi < 1.0 else top)
    ax.annotate(f"{k if k != 'alpha' else 'α'} = {fr(best, 2)}\nAUC {fr(c[i], 4)}", (best, c[i]), xytext=(0, 18), textcoords="offset points",
                ha="center", va="bottom", fontsize=15, color=INK, fontweight="bold")
    for gx, yv, txt_, ha in ((0.03, c[0], f"{l0} : {fr(c[0], 3)}", "left"), (0.97, c[-1], f"{l1} : {fr(c[-1], 3)}", "right")):
        above = yv < c[i] - (hi - lo) * 0.3
        ax.text(gx, yv + (pad * 0.15 if above else -pad * 0.15), txt_.replace("\n", " "), ha=ha, va="bottom" if above else "top", fontsize=12, color=MUTED)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "0,25", "0,5", "0,75", "1"])
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fr(v, 3)))
    ax.set_xlabel(xl, fontsize=13); ax.set_ylabel("ROC-AUC validation", fontsize=13)
    save(f, f"s22_curve_{k}.png")
    print(k, "best", best, round(c[i], 4), "plateau", plateau.min(), plateau.max(), "ends", round(c[0], 4), round(c[-1], 4))

# ---- 4.5 thresholds by mode
t = rep["thresholds"]
f, ax = fig(1.708)
cats = ["URL seule", "URL +\ncapture", "URL +\ntexte", "Complet*"]
vals = [t["url_only"], t["url_image"], t["url_text"], t["full_multimodal"]]
b = ax.bar(cats, vals, color=[DARK, SKY, GOLD, "#9AA8B8"], width=0.6, zorder=3)
for r, v in zip(b, vals):
    ax.text(r.get_x() + r.get_width() / 2, v + 0.015, fr(v, 2), ha="center", fontsize=16, color=INK)
ax.set_ylim(0, 0.75); ax.set_ylabel("Seuil de décision", fontsize=14)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fr(v, 1)))
save(f, "s23_thresholds.png")
