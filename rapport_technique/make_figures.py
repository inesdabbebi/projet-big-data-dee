"""Figures du rapport technique PhishGuard AI (valeurs issues des rapports JSON du projet)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

NAVY, BLUE, TEAL, GREEN, MUST, RED, GRID = "#0B4A7D", "#2B55B0", "#0E9C94", "#6BB043", "#E8A322", "#E5484D", "#D3DFEA"
plt.rcParams.update({"font.family": "Calibri", "font.size": 10, "axes.edgecolor": "#8FA3B8", "axes.labelcolor": "#12263F",
                     "xtick.color": "#55657A", "ytick.color": "#55657A", "axes.spines.top": False, "axes.spines.right": False})
def save(fig, name):
    fig.tight_layout(); fig.savefig(f"fig/{name}.png", dpi=200); plt.close(fig)
def bars(ax, groups, series, colors, fmt="{:.3f}", ylim=None):
    x = np.arange(len(groups)); w = 0.8 / len(series)
    for i, (lab, vals) in enumerate(series):
        b = ax.bar(x + (i - (len(series) - 1) / 2) * w, vals, w, label=lab, color=colors[i])
        for r in b: ax.text(r.get_x() + r.get_width() / 2, r.get_height(), fmt.format(r.get_height()), ha="center", va="bottom", fontsize=7.5)
    ax.set_xticks(x, groups); ax.yaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    if ylim: ax.set_ylim(*ylim)

# 1. Zenodo URL comparison (validation F1)
fig, ax = plt.subplots(figsize=(6.2, 3.0))
bars(ax, ["Régression logistique", "Random Forest", "GBT"], [("Lexical", [0.9683, 0.9670, 0.9912]), ("Lexical + réseau", [0.9628, 0.9857, 0.9933])], [GREEN, BLUE], ylim=(0.94, 1.0))
ax.set_ylabel("F1 (validation, n = 7 191)"); ax.legend(frameon=False, fontsize=8); save(fig, "url_zenodo_cmp")

# 2. Phish360 URL comparison
fig, ax = plt.subplots(figsize=(6.2, 3.0))
bars(ax, ["Régression logistique", "Random Forest", "GBT"], [("F1", [0.6619, 0.7273, 0.7353]), ("PR-AUC", [0.7593, 0.8151, 0.8229]), ("ROC-AUC", [0.8384, 0.8852, 0.8886])], [TEAL, "#8ED9C8", "#1B7F6B"], fmt="{:.2f}", ylim=(0.5, 1.0))
ax.set_ylabel("Validation (n = 1 468)"); ax.legend(frameon=False, fontsize=8, ncol=3); save(fig, "url_p360_cmp")

# 3. MobileNet training history
ep = [1, 2, 3, 4]; tl = [0.3874, 0.2932, 0.2627, 0.2437]; vl = [0.4167, 0.3416, 0.3384, 0.3420]; vf = [0.503, 0.787, 0.787, 0.807]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.4, 2.6))
a1.plot(ep, tl, "o-", color=BLUE, label="train"); a1.plot(ep, vl, "o-", color=MUST, label="validation"); a1.set_title("Perte (cross-entropy)", fontsize=10); a1.set_xticks(ep); a1.legend(frameon=False, fontsize=8); a1.yaxis.grid(True, color=GRID, lw=0.6)
a2.plot(ep, vf, "o-", color=RED); [a2.text(e, v + 0.015, f"{v:.2f}", ha="center", fontsize=8) for e, v in zip(ep, vf)]; a2.set_title("F1 en validation", fontsize=10); a2.set_xticks(ep); a2.set_ylim(0.4, 0.9); a2.yaxis.grid(True, color=GRID, lw=0.6)
for a in (a1, a2): a.set_xlabel("Époque")
save(fig, "mobilenet_history")

# 4. CNN size
fig, ax = plt.subplots(figsize=(6.0, 2.2))
names = ["MobileNetV3-Small", "EfficientNet-B0", "ResNet50", "VGG16"]; vals = [2.5, 5.3, 25.6, 138.4]
b = ax.barh(names[::-1], vals[::-1], color=["#A9C4E0"] * 3 + [RED])
for r in b: ax.text(r.get_width() + 1.5, r.get_y() + r.get_height() / 2, f"{r.get_width():.1f} M", va="center", fontsize=8)
ax.set_xlabel("Millions de paramètres (valeurs publiques torchvision)"); ax.set_xlim(0, 160); save(fig, "cnn_size")

# 5. Text regParam
fig, ax = plt.subplots(figsize=(6.0, 2.6))
rp = ["0,001", "0,003", "0,01", "0,03"]
ax.plot(rp, [0.974, 0.9738, 0.9728, 0.9726], "o-", color=MUST, label="Textes complets"); ax.plot(rp, [0.8569, 0.8649, 0.8734, 0.8785], "o-", color=RED, label="Extraits courts")
ax.set_xlabel("regParam"); ax.set_ylabel("PR-AUC (validation)"); ax.legend(frameon=False, fontsize=8); ax.yaxis.grid(True, color=GRID, lw=0.6); save(fig, "text_regparam")

# 6. Models synthesis
fig, ax = plt.subplots(figsize=(6.2, 2.9))
bars(ax, ["URL domaine", "Capture", "URL lexicale", "Texte"], [("ROC-AUC", [0.941, 0.935, 0.887, 0.991]), ("F1", [0.824, 0.823, 0.772, 0.957])], [NAVY, "#1B86D0"], fmt="{:.2f}", ylim=(0.5, 1.02))
ax.set_ylabel("Jeu de test"); ax.legend(frameon=False, fontsize=8); save(fig, "models_synthesis")

# 7. Fusion strategies
fig, ax = plt.subplots(figsize=(6.4, 2.9))
bars(ax, ["URL seule", "Modèle 2 seul", "Moyenne", "Maximum", "Stacking", "Pondérée"], [("URL + capture", [0.8991, 0.9353, 0.9624, 0.9495, 0.9624, 0.9633]), ("URL + texte", [0.8869, 0.9905, 0.9885, 0.9824, 0.9907, 0.9933])], ["#1B86D0", MUST], fmt="{:.3f}", ylim=(0.85, 1.005))
ax.set_ylabel("ROC-AUC (test)"); ax.legend(frameon=False, fontsize=8); ax.tick_params(axis="x", labelsize=8.5); save(fig, "fusion_strategies")

# 8. a, b, alpha curves
G = np.round(np.arange(0, 1.01, 0.1), 1)
C = [("a (branche Zenodo)", [0.9247, 0.9496, 0.9641, 0.9725, 0.9777, 0.9791, 0.9777, 0.9753, 0.9705, 0.9625, 0.9476], BLUE, 0.45, 0.9792),
     ("b (branche Phish360)", [0.9893, 0.9913, 0.9906, 0.9901, 0.9891, 0.9879, 0.9836, 0.9716, 0.9515, 0.9249, 0.8886], TEAL, 0.05, 0.9914),
     ("α (fusion finale)", [0.7514, 0.7615, 0.7694, 0.7791, 0.7839, 0.7846, 0.7772, 0.7706, 0.7669, 0.7618, 0.7526], RED, 0.50, 0.7846)]
plt.rcParams.update({"xtick.labelsize": 8, "ytick.labelsize": 8})
fig, axs = plt.subplots(1, 3, figsize=(6.8, 2.7))
for ax, (t, v, c, best, auc) in zip(axs, C):
    ax.plot(G, v, "o-", color=c, ms=3.5); ax.axvline(best, color=c, ls="--", lw=0.8)
    ax.set_title(t + "\n" + f"optimum {best:.2f} · AUC {auc:.3f}".replace(".", ","), fontsize=9, color="#12263F")
    ax.set_xlabel("valeur du poids", fontsize=8); ax.yaxis.grid(True, color=GRID, lw=0.6)
    xt = [0, 0.25, 0.5, 0.75, 1.0]; ax.set_xticks(xt); ax.set_xticklabels([f"{x:g}".replace(".", ",") for x in xt])
    lo, hi = min(v), max(v); yt = np.round(np.linspace(lo, hi, 5), 3); ax.set_yticks(yt); ax.set_yticklabels([f"{y:.3f}".replace(".", ",") for y in yt])
axs[0].set_ylabel("ROC-AUC validation", fontsize=8); save(fig, "weights_curves")

# 9. thresholds effect
fig, ax = plt.subplots(figsize=(6.4, 2.7))
bars(ax, ["URL seule", "URL + capture", "URL + texte"], [("Seuil 0,5", [0.7003, 0.2759, 0.8228]), ("Seuil ajusté", [0.4941, 0.7896, 0.9365]), ("Seuil ajusté + réputation", [0.5574, 0.8836, 0.9443])], ["#A9C4E0", BLUE, TEAL], fmt="{:.2f}", ylim=(0, 1.05))
ax.set_ylabel("F1 (test)"); ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper left"); save(fig, "thresholds_f1")

# 10. ChatGPT cases
fig, ax = plt.subplots(figsize=(6.4, 2.7))
bars(ax, ["URL domaine", "Capture", "URL lexicale", "Texte", "Score final"], [("chatgpt.com (légitime)", [0.06, 0.05, 0.02, 0.37, 0.21]), ("clone nxcli.io (phishing)", [0.78, 0.76, 0.05, 0.94, 0.82])], [TEAL, RED], fmt="{:.2f}", ylim=(0, 1.05))
ax.axhline(0.36, color=NAVY, ls="--", lw=0.9); ax.text(4.45, 0.38, "seuil 0,36", fontsize=7.5, color=NAVY, ha="right")
ax.set_ylabel("Score de phishing"); ax.legend(frameon=False, fontsize=8, loc="upper left"); save(fig, "chatgpt_cases")
print("ok")
