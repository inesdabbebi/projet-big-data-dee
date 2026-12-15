"""Fusion part of 'presentation projet bigdatadeep.pptx' -> 2 slides (19, 20); drop slides 21-24."""
import os, re, sys, zipfile
from lxml import etree
from xml.sax.saxutils import escape
X, NEW = sys.argv[1], sys.argv[2]
NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main", "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
RID = "{%s}embed" % NS["r"]; EMU = 914400
sl = lambda n: os.path.join(X, "ppt", "slides", f"slide{n}.xml")
rl = lambda n: os.path.join(X, "ppt", "slides", "_rels", f"slide{n}.xml.rels")
src = zipfile.ZipFile(NEW)

def off(el):
    for q in ("p:spPr/a:xfrm/a:off", "p:grpSpPr/a:xfrm/a:off", "p:xfrm/a:off"):
        o = el.find(q, NS)
        if o is not None: return int(o.get("x")), int(o.get("y"))
    return None

for i, n in enumerate((19, 20)):
    tree = etree.parse(sl(n)); sp = tree.find(".//p:cSld/p:spTree", NS)
    for el in list(sp):
        o = off(el)
        if o and 2.7 * EMU <= o[1] < 10.3 * EMU: sp.remove(el)
    g = etree.fromstring(src.read(f"ppt/slides/slide{i+1}.xml"))
    gmap = {r.get("Id"): r.get("Target") for r in etree.fromstring(src.read(f"ppt/slides/_rels/slide{i+1}.xml.rels"))}
    ridmap, newrels = {}, []
    for el in g.iter():
        rid = el.get(RID)
        if rid and rid not in ridmap:
            t = gmap[rid]; name = f"fus2_{n}_{os.path.basename(t)}"
            open(os.path.join(X, "ppt", "media", name), "wb").write(src.read("ppt/" + t[3:]))
            ridmap[rid] = f"rIdG{len(ridmap)+1}"
            newrels.append(f'<Relationship Id="{ridmap[rid]}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{name}"/>')
        if rid: el.set(RID, ridmap[rid])
    nid = 6000
    for el in g.iter("{%s}cNvPr" % NS["p"]): el.set("id", str(nid)); nid += 1
    for el in list(g.find(".//p:cSld/p:spTree", NS)):
        if etree.QName(el).localname not in ("nvGrpSpPr", "grpSpPr"): sp.append(el)
    tree.write(sl(n), xml_declaration=True, encoding="UTF-8", standalone=True)
    r = open(rl(n), encoding="utf-8").read()
    s = open(sl(n), encoding="utf-8").read()
    r = re.sub(r'<Relationship [^>]*/>', lambda m: "" if ('/image"' in m.group(0) and f'"{re.search(chr(73)+"d=\"([^\"]+)\"", m.group(0)).group(1)}"' not in s) else m.group(0), r)
    open(rl(n), "w", encoding="utf-8").write(r.replace("</Relationships>", "".join(newrels) + "</Relationships>"))

PARA = re.compile(r"<a:p>.*?</a:p>", re.S); TXT = re.compile(r"<a:t>([^<]*)</a:t>")
un = lambda t: t.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&").replace("&apos;", "'").replace("&quot;", '"')
def set_para(n, old, new, num=None):
    s = open(sl(n), encoding="utf-8").read()
    h = [m for m in PARA.finditer(s) if un("".join(TXT.findall(m.group(0)))).strip() == old]
    assert len(h) == 1, (n, old, len(h))
    m = h[0]; p = m.group(0); runs = TXT.findall(p)
    if num and len(runs) > 1 and un(runs[0]).startswith(num):
        vals = [un(runs[0])] + [new[len(un(runs[0])):]] + [""] * (len(runs) - 2)
    else:
        vals = [new] + [""] * (len(runs) - 1)
    it = iter(vals)
    open(sl(n), "w", encoding="utf-8").write(s[:m.start()] + TXT.sub(lambda _: "<a:t>" + escape(next(it)) + "</a:t>", p) + s[m.end():])

set_para(19, "4.1   L'idée : combiner les avis des modèles", "4.1   Principe de la fusion tardive hiérarchique", "4.1")
set_para(19, "Chaque modèle donne un score de 0 à 1 ; la fusion en fait une seule décision",
         "Chaque modèle donne un score de 0 à 1 ; on les combine en deux branches, puis on compare à un seuil")
set_para(20, "4.2   Le calcul en 3 étapes", "4.2   Valeurs des poids et des seuils", "4.2")
set_para(20, "Deux branches, une par jeu de données, puis une moyenne finale",
         "Choisis sur la validation : 21 valeurs testées de 0 à 1, on garde la meilleure ROC-AUC")
set_para(18, "4.1    L'idée : combiner les avis des modèles", "4.1    Principe de la fusion tardive hiérarchique", "4.1")
set_para(18, "4.2    Le calcul en 3 étapes", "4.2    Valeurs des poids et des seuils", "4.2")
set_para(2, "6 diapositives", "2 diapositives")
set_para(2, "Stratégie, rôle et choix de a, b, α, seuils", "Principe, poids a, b, α et seuils")
# divider: drop list items 4.3-4.6 (left column, below 4.2)
t = etree.parse(sl(18)); sp = t.find(".//p:cSld/p:spTree", NS)
for el in list(sp):
    o = off(el)
    if o and o[0] == 1097280 and o[1] >= 5600000: sp.remove(el)
t.write(sl(18), xml_declaration=True, encoding="UTF-8", standalone=True)
# remove slides 21-24 from the show
pr = os.path.join(X, "ppt", "_rels", "presentation.xml.rels"); prs = open(pr, encoding="utf-8").read()
drop = [re.search(rf'<Relationship [^>]*Target="slides/slide{n}\.xml"[^>]*/>', prs).group(0) for n in (21, 22, 23, 24)]
rids = [re.search(r'Id="([^"]+)"', d).group(1) for d in drop]
p = os.path.join(X, "ppt", "presentation.xml"); ps = open(p, encoding="utf-8").read()
for rid in rids: ps, k = re.subn(rf'<p:sldId id="\d+" r:id="{rid}"/>', "", ps); assert k == 1
open(p, "w", encoding="utf-8").write(ps)
print("done", rids)
