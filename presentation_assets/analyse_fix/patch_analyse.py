import os, re, sys, shutil
X = sys.argv[1]; FIG = sys.argv[2]
sl = lambda n: os.path.join(X, "ppt", "slides", f"slide{n}.xml")
rl = lambda n: os.path.join(X, "ppt", "slides", "_rels", f"slide{n}.xml.rels")
md = lambda f: os.path.join(X, "ppt", "media", f)
rd = lambda p: open(p, encoding="utf-8").read()
def wr(p, s): open(p, "w", encoding="utf-8").write(s)

def rid_of(n, media):
    return re.search(r'Id="(rId\d+)"[^>]*Target="\.\./media/' + re.escape(media) + '"', rd(rl(n))).group(1)

def zero_fill(n, rid):
    s = rd(sl(n))
    pat = re.compile(r'(r:embed="' + rid + r'"(?:/>|>.*?</a:blip>)\s*<a:stretch>)<a:fillRect[^>]*/>', re.S)
    s, k = pat.subn(r'\1<a:fillRect/>', s); assert k >= 1, (n, rid); wr(sl(n), s)

# 1) chart images (each used on one slide only) -> overwrite with real-data figures
charts = {"image33.png": "s09_zenodo.png", "image34.png": "s09_phish360.png", "image44.png": "s13_url_zenodo.png",
          "image46.png": "s14_url_phish360.png", "image47.png": "s15_cnn_size.png", "image48.png": "s15_history.png",
          "image52.png": "s16_regparam.png", "image53.png": "s17_synthesis.png", "image55.png": "s19_strategies.png",
          "image57.png": "s22_curve_a.png", "image58.png": "s22_curve_b.png", "image59.png": "s22_curve_alpha.png",
          "image60.png": "s23_thresholds.png"}
used = {}
for n in range(1, 40):
    if os.path.exists(rl(n)):
        for m in re.findall(r'media/([^"]+)"', rd(rl(n))): used.setdefault(m, []).append(n)
for m, f in charts.items():
    assert len(used[m]) == 1, (m, used[m])
    shutil.copy(os.path.join(FIG, f), md(m)); zero_fill(used[m][0], rid_of(used[m][0], m))

# 2) case 2 (slide 30): new real captures of the deployed system
shutil.copy(os.path.join(FIG, "case2_form.png"), md("image73.png")); zero_fill(30, rid_of(30, "image73.png"))
shutil.copy(os.path.join(FIG, "case2_pipeline.png"), md("image74.png")); zero_fill(30, rid_of(30, "image74.png"))
shutil.copy(os.path.join(FIG, "case2_result.png"), md("image77.png"))
r30 = rid_of(30, "image71.png"); wr(rl(30), rd(rl(30)).replace('../media/image71.png', '../media/image77.png')); zero_fill(30, r30)
# 3) case 1 (slide 29): the result slot showed case 2's result -> real calculation card
shutil.copy(os.path.join(FIG, "case1_calc.png"), md("image78.png"))
r29 = rid_of(29, "image71.png"); wr(rl(29), rd(rl(29)).replace('../media/image71.png', '../media/image78.png')); zero_fill(29, r29)

# 4) text corrections
def rep(n, old, new, count=1, nth=None):
    s = rd(sl(n)); k = s.count(old)
    assert k >= 1, (n, old)
    if nth is None:
        assert k == count, (n, old, k); s = s.replace(old, new)
    else:
        i = -1
        for _ in range(nth): i = s.index(old, i + 1)
        s = s[:i] + new + s[i + len(old):]
    wr(sl(n), s)

rep(15, "AUC 0,935 · F1 0,823", "AUC 0,935 · F1 0,753")
rep(15, "au seuil 0,275", "seuil 0,5 (déployé)")
rep(17, "<a:t>0,757</a:t>", "<a:t>0,844</a:t>")
rep(17, "<a:t>0,900</a:t>", "<a:t>0,680</a:t>")
rep(21, "URL seule AUC 0,948, capture seule 0,925 : niveaux proches mais erreurs différentes. Presque 50/50, les deux se complètent.",
        "URL seule AUC 0,948, capture seule 0,925, les deux mélangées 0,979 (+0,031) : erreurs différentes, presque 50/50.")
rep(21, "Texte seul AUC 0,989, URL lexicale 0,889 : le texte décide à 95 %, l'URL ne corrige qu'à la marge.",
        "Texte 0,989 contre URL 0,889 : seulement dans sa branche. Score final : texte ≈ 47 %, URL ≈ 53 %.")
rep(21, "0,08 × 0,49 + 0,92 × 0,94 = 0,90", "0,08 × 0,05 + 0,92 × 0,94 = 0,87")
rep(21, "0,50 × 0,77 + 0,50 × 0,90 = 0,84", "0,50 × 0,77 + 0,50 × 0,87 = 0,82")
rep(21, "0,84 > seuil 0,36", "0,82 > seuil 0,36")
rep(21, "URL domaine 78 % · capture 76 %", "URL domaine 78 % · capture 76 % (capture 6.2)")
rep(22, "image seule 0,925 · URL seule 0,948", "+0,031 sur l'URL seule · plateau 0,40–0,65")
rep(22, "texte seul 0,989 · URL seule 0,889", "+0,002 sur le texte seul · plateau 0,05–0,35")
rep(22, "URL Zenodo + Phish360, jeux à poids égal", "+0,032 sur la meilleure URL · jeux à poids égal")
rep(24, "Accueil ChatGPT", "Faux ChatGPT (6.2)")
rep(24, "<a:t>877</a:t>", "<a:t>528</a:t>")
rep(24, "<a:t>47 %</a:t>", "<a:t>60 %</a:t>")
# part 6: slide "6.3 Même marque" is not in the deck any more -> renumber
rep(28, "    Même marque, deux verdicts opposés", "    Démonstration vidéo")
s = rd(sl(28))
s = re.sub(r'(<a:t>6\.4</a:t></a:r><a:r>(?:<a:rPr.*?</a:rPr>|<a:rPr[^>]*/>)?<a:t>)[^<]*', r'\1    Conclusion, limites et perspectives', s, count=1, flags=re.S)
s = re.sub(r'<a:t>6\.4</a:t>', '<a:t>6.3</a:t>', s, count=1)
s = re.sub(r'(<a:t>6\.5</a:t></a:r><a:r>(?:<a:rPr.*?</a:rPr>|<a:rPr[^>]*/>)?<a:t>)[^<]*', r'\1', s, count=1, flags=re.S)
s = re.sub(r'<a:t>6\.5</a:t>', '<a:t>6.4</a:t>', s, count=1)
wr(sl(28), s)
rep(31, "<a:t>6.4   </a:t>", "<a:t>6.3   </a:t>")
rep(32, "<a:t>6.5   </a:t>", "<a:t>6.4   </a:t>")
rep(2, "<a:t>5 diapositives</a:t>", "<a:t>4 diapositives</a:t>", nth=2)
print("patched")
