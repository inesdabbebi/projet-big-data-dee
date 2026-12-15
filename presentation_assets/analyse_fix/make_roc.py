"""Test ROC curves of the URL (Zenodo), URL (Phish360) and capture models, from the saved test scores."""
import sys, os, pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from sklearn.metrics import roc_curve, roc_auc_score
root = sys.argv[1]; fs = os.path.join(root, "hierarchical_fusion_output", "fit_scores")
plt.rcParams.update({"font.family": "Calibri", "font.size": 17})
specs = [("zenodo_urls_test.csv", "p_url_zenodo", 0.5, "#2B55B0", "roc_url_zenodo.png"),
         ("phish360_test.csv", "p_url_phish360", 0.4, "#0E9C94", "roc_url_phish360.png"),
         ("zenodo_pairs_test.csv", "p_image", 0.5, "#1B86D0", "roc_capture.png")]
fr = lambda v, d=3: f"{v:.{d}f}".replace(".", ",")
for f, col, thr, c, out in specs:
    d = pd.read_csv(os.path.join(fs, f)); y, p = d.label.values, d[col].values
    fpr, tpr, _ = roc_curve(y, p); auc = roc_auc_score(y, p)
    yh = p >= thr; op_t = (yh & (y == 1)).sum() / (y == 1).sum(); op_f = (yh & (y == 0)).sum() / (y == 0).sum()
    fig, ax = plt.subplots(figsize=(9.45, 6.8), dpi=200)
    ax.fill_between(fpr, tpr, color=c, alpha=0.10, lw=0)
    ax.plot(fpr, tpr, color=c, lw=3.2, label=f"Modèle (AUC = {fr(auc)})")
    ax.plot([0, 1], [0, 1], ls="--", color="#9AA8B8", lw=1.6, label="Hasard (AUC = 0,5)")
    ax.scatter([op_f], [op_t], s=110, color=c, edgecolor="white", lw=2, zorder=5)
    ax.annotate(f"seuil {fr(thr, 2 if thr != 0.5 else 1)}\n{round(op_t*100)} % du phishing détecté\n{round(op_f*100)} % de fausses alertes", (op_f, op_t),
                xytext=(op_f + 0.1, op_t - 0.3), fontsize=15, color="#12263F",
                arrowprops=dict(arrowstyle="-", color="#55657A", lw=1.2))
    ax.set_xlabel("Taux de faux positifs (légitimes signalés à tort)", color="#55657A")
    ax.set_ylabel("Taux de vrais positifs (phishing détecté)", color="#55657A")
    ax.set_xlim(-0.01, 1.01); ax.set_ylim(-0.01, 1.02)
    ax.set_xticks(np.arange(0, 1.01, 0.2)); ax.set_yticks(np.arange(0, 1.01, 0.2))
    ax.xaxis.set_major_formatter(lambda v, _: fr(v, 1)); ax.yaxis.set_major_formatter(lambda v, _: fr(v, 1))
    ax.grid(color="#E3EAF2", lw=1); ax.set_axisbelow(True)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
    for s in ("left", "bottom"): ax.spines[s].set_color("#C5D2DF")
    ax.tick_params(colors="#55657A")
    ax.legend(loc="lower right", frameon=False, fontsize=16)
    ax.set_title(f"Courbe ROC sur le test (n = {len(d):,})".replace(",", " "), fontsize=18, color="#12263F", loc="left", fontweight="bold")
    fig.tight_layout(); fig.savefig(os.path.join("fig", out), transparent=True); plt.close(fig)
    print(out, round(auc, 4), round(op_t, 3), round(op_f, 3))
