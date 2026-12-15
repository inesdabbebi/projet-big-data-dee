"""Put the bodies of fusion_new.pptx into slides 19-24 of the unpacked deck,
keep each slide's header/footer, and set the new titles and subtitles."""
import os, re, sys, zipfile
from lxml import etree
from xml.sax.saxutils import escape

X, NEW = sys.argv[1], sys.argv[2]
NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main",
      "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
RID = "{%s}embed" % NS["r"]
EMU = 914400
TOP, BOTTOM = 2.7 * EMU, 10.3 * EMU          # body band of the 20 x 11.25 in slides
sl = lambda n: os.path.join(X, "ppt", "slides", f"slide{n}.xml")
rl = lambda n: os.path.join(X, "ppt", "slides", "_rels", f"slide{n}.xml.rels")
src = zipfile.ZipFile(NEW)


def offset_y(el):
    for q in ("p:spPr/a:xfrm/a:off", "p:grpSpPr/a:xfrm/a:off", "p:xfrm/a:off"):
        o = el.find(q, NS)
        if o is not None:
            return int(o.get("y"))
    return None


for i in range(6):
    n = 19 + i
    tree = etree.parse(sl(n)); spTree = tree.find(".//p:cSld/p:spTree", NS)
    removed = 0
    for el in list(spTree):
        tag = etree.QName(el).localname
        if tag in ("nvGrpSpPr", "grpSpPr"):
            continue
        y = offset_y(el)
        if y is not None and (TOP <= y < BOTTOM or (tag == "pic" and 1.9 * EMU <= y < BOTTOM)):   # body charts start a bit higher
            spTree.remove(el); removed += 1
    # new body
    g = etree.fromstring(src.read(f"ppt/slides/slide{i + 1}.xml"))
    grels = etree.fromstring(src.read(f"ppt/slides/_rels/slide{i + 1}.xml.rels"))
    gmap = {r.get("Id"): r.get("Target") for r in grels}
    rels = open(rl(n), encoding="utf-8").read()
    newrels, ridmap = [], {}
    for el in g.iter():
        rid = el.get(RID)
        if rid and rid not in ridmap:
            target = gmap[rid]; name = f"fusion{n}_{os.path.basename(target)}"
            with open(os.path.join(X, "ppt", "media", name), "wb") as f:
                f.write(src.read("ppt/slides/" + target.replace("../", "") if not target.startswith("../") else "ppt/" + target[3:]))
            ridmap[rid] = f"rIdF{len(ridmap) + 1}"
            newrels.append(f'<Relationship Id="{ridmap[rid]}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{name}"/>')
    for el in g.iter():
        if el.get(RID):
            el.set(RID, ridmap[el.get(RID)])
    nid = 5000
    for el in g.iter("{%s}cNvPr" % NS["p"]):
        el.set("id", str(nid)); nid += 1
    body = g.find(".//p:cSld/p:spTree", NS)
    added = 0
    for el in list(body):
        if etree.QName(el).localname in ("nvGrpSpPr", "grpSpPr"):
            continue
        spTree.append(el); added += 1
    tree.write(sl(n), xml_declaration=True, encoding="UTF-8", standalone=True)
    open(rl(n), "w", encoding="utf-8").write(rels.replace("</Relationships>", "".join(newrels) + "</Relationships>"))
    print(f"slide {n}: removed {removed}, added {added}, images {len(ridmap)}")

# ---- titles and subtitles
PARA = re.compile(r"<a:p>.*?</a:p>", re.S); TXT = re.compile(r"<a:t>([^<]*)</a:t>")
un = lambda t: t.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def set_para(n, old, new):
    s = open(sl(n), encoding="utf-8").read()
    h = [m for m in PARA.finditer(s) if un("".join(TXT.findall(m.group(0)))) == old]
    assert len(h) == 1, (n, old, len(h))
    m = h[0]; p = m.group(0); runs = TXT.findall(p); first = un(runs[0])
    vals = ([first, new[len(first):]] + [""] * (len(runs) - 2)) if (len(runs) > 1 and new.startswith(first) and old.startswith(first)) else [new] + [""] * (len(runs) - 1)
    it = iter(vals)
    open(sl(n), "w", encoding="utf-8").write(s[:m.start()] + TXT.sub(lambda _: "<a:t>" + escape(next(it)) + "</a:t>", p) + s[m.end():])


TITLES = [("4.1", "Comment combiner les modèles ?", "L'idée : combiner les avis des modèles",
           "Trois façons de mélanger les avis des modèles : on garde la plus simple qui marche le mieux",
           "Chaque modèle donne un score de 0 à 1 ; la fusion en fait une seule décision"),
          ("4.2", "Le principe : 3 moyennes pondérées", "Le calcul en 3 étapes",
           "Chaque jeu de données donne un avis, puis on fait la moyenne des deux avis",
           "Deux branches, une par jeu de données, puis une moyenne finale"),
          ("4.3", "a, b, α : qui pèse combien ?", "a, b, α : qui pèse combien ?",
           "Chaque poids dit combien on fait confiance au premier modèle par rapport au second",
           "Chaque poids partage la confiance entre deux modèles"),
          ("4.4", "Comment a, b et α sont choisis", "Comment a, b et α sont choisis",
           "On essaie toutes les valeurs de 0 à 1 et on garde celle qui sépare le mieux phishing et légitime",
           "On essaie toutes les valeurs de 0 à 1 et on garde celle qui sépare le mieux phishing et légitime"),
          ("4.5", "Quand dire « phishing » ?", "Quand dire « phishing » ?",
           "Le seuil est le score à partir duquel on dit « phishing » : il change selon les sources",
           "Score final ≥ seuil → phishing ; le seuil dépend des sources disponibles"),
          ("4.6", "Deux règles de sécurité en plus", "Exemple réel : le faux ChatGPT",
           "Ajoutées après des erreurs observées sur de vrais sites",
           "Les vrais scores donnés par l'API pour la page clonée (cas 6.2)")]
for i, (k, old, new, osub, nsub) in enumerate(TITLES):
    n = 19 + i
    if old != new:
        set_para(n, f"{k}   {old}", f"{k}   {new}")
        set_para(18, f"{k}    {old}", f"{k}    {new}")
    if osub != nsub:
        set_para(n, osub, nsub)
print("titles set")

# ---- drop image relationships the new slides no longer use, then orphan media
for n in range(19, 25):
    s = open(sl(n), encoding="utf-8").read(); r = open(rl(n), encoding="utf-8").read()
    def keep(m):
        rid = m.group(1)
        return m.group(0) if ('/image"' not in m.group(0) or f'"{rid}"' in s) else ""
    open(rl(n), "w", encoding="utf-8").write(re.sub(r'<Relationship Id="([^"]+)"[^>]*/>', keep, r))
used = set()
for root, _, fs in os.walk(os.path.join(X, "ppt")):
    for f in fs:
        if f.endswith(".rels"):
            used |= {os.path.basename(t) for t in re.findall(r'Target="[^"]*media/([^"]+)"', open(os.path.join(root, f), encoding="utf-8").read())}
for f in os.listdir(os.path.join(X, "ppt", "media")):
    if f not in used:
        os.remove(os.path.join(X, "ppt", "media", f)); print("removed orphan", f)
