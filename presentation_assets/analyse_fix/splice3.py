"""Replace the bodies of slides 13-15 (3.1-3.3) with part3_new.pptx and set titles."""
import os, re, sys, zipfile
from lxml import etree
X, NEW = sys.argv[1], sys.argv[2]
NS = {"p": "http://schemas.openxmlformats.org/presentationml/2006/main", "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
      "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
RID = "{%s}embed" % NS["r"]; EMU = 914400
src = zipfile.ZipFile(NEW)
def yoff(el):
    for q in ("p:spPr/a:xfrm/a:off", "p:grpSpPr/a:xfrm/a:off", "p:xfrm/a:off"):
        o = el.find(q, NS)
        if o is not None: return int(o.get("y"))
for i, n in enumerate((13, 14, 15)):
    sl = os.path.join(X, "ppt", "slides", f"slide{n}.xml"); rl = os.path.join(X, "ppt", "slides", "_rels", f"slide{n}.xml.rels")
    tree = etree.parse(sl); sp = tree.find(".//p:cSld/p:spTree", NS); rm = 0
    for el in list(sp):
        y = yoff(el)
        if y is not None and 2.5 * EMU <= y < 10.3 * EMU: sp.remove(el); rm += 1
    g = etree.fromstring(src.read(f"ppt/slides/slide{i+1}.xml"))
    gmap = {r.get("Id"): r.get("Target") for r in etree.fromstring(src.read(f"ppt/slides/_rels/slide{i+1}.xml.rels"))}
    ridmap, newrels = {}, []
    for el in g.iter():
        rid = el.get(RID)
        if rid and rid not in ridmap:
            t = gmap[rid]; name = f"p3_{n}_{os.path.basename(t)}"
            open(os.path.join(X, "ppt", "media", name), "wb").write(src.read("ppt/" + t[3:]))
            ridmap[rid] = f"rIdP{len(ridmap)+1}"
            newrels.append(f'<Relationship Id="{ridmap[rid]}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="../media/{name}"/>')
        if rid: el.set(RID, ridmap[rid])
    nid = 8000
    for el in g.iter("{%s}cNvPr" % NS["p"]): el.set("id", str(nid)); nid += 1
    for el in list(g.find(".//p:cSld/p:spTree", NS)):
        if etree.QName(el).localname not in ("nvGrpSpPr", "grpSpPr"): sp.append(el)
    tree.write(sl, xml_declaration=True, encoding="UTF-8", standalone=True)
    s = open(sl, encoding="utf-8").read(); r = open(rl, encoding="utf-8").read()
    r = re.sub(r'<Relationship Id="rIdP\d+"[^>]*/>', "", r)   # earlier run of this script
    r = re.sub(r'<Relationship [^>]*/>', lambda m: "" if ('/image"' in m.group(0) or '/chart"' in m.group(0)) and '"%s"' % re.search(r'Id="([^"]+)"', m.group(0)).group(1) not in s else m.group(0), r)
    open(rl, "w", encoding="utf-8").write(r.replace("</Relationships>", "".join(newrels) + "</Relationships>"))
    print(n, "removed", rm)
REPL = {"URL (Zenodo) : pourquoi le GBT": "URL (Zenodo) : modèle GBT",
        "URL (Phish360) : même choix, autre jeu": "URL (Phish360) : modèle GBT",
        "Capture : pourquoi MobileNetV3-Small": "Capture : modèle MobileNetV3-Small",
        "Trois algorithmes × deux jeux de variables, comparés sur le F1 de validation": "Il juge le nom de domaine ; résultat mesuré une seule fois sur le test",
        "Comparaison des trois algorithmes en validation, sélection sur la PR-AUC": "Il juge la forme de l'URL complète ; résultat mesuré une seule fois sur le test",
        "Le plus léger des CNN pré-entraînés, pour une API sur CPU": "Il juge l'apparence de la page ; résultat mesuré une seule fois sur le test"}
for n in (12, 13, 14, 15):
    sl = os.path.join(X, "ppt", "slides", f"slide{n}.xml"); s = open(sl, encoding="utf-8").read()
    for a, b in REPL.items(): s = s.replace(">" + a + "<", ">" + b + "<").replace(">    " + a + "<", ">    " + b + "<")
    open(sl, "w", encoding="utf-8").write(s)
print("titles ok")
