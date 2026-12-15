"""Assemble le rapport (style LaTeX) et l'imprime en PDF avec Edge, en deux passes
pour remplir la table des matières et les listes avec les vrais numéros de page.

Usage : python build.py <sortie.pdf>
"""
import html, os, re, subprocess, sys, unicodedata
import pypdfium2 as pdfium

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(sys.argv[1])
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PROFILE = os.path.join(os.environ.get("TEMP", HERE), "edge_rapport_profile")

CSS = r"""
@page { size: A4; margin: 27mm 24mm 26mm 24mm;
  @top-left { content: "PhishGuard AI"; font: italic 9pt Cambria, serif; color: #333;
              border-bottom: 0.4pt solid #000; vertical-align: bottom; padding-bottom: 1.5mm; }
  @top-right { content: "Rapport de projet"; font: italic 9pt Cambria, serif; color: #333;
              border-bottom: 0.4pt solid #000; vertical-align: bottom; padding-bottom: 1.5mm; }
  @bottom-center { content: counter(page); font: 10pt Cambria, serif; } }
@page :first { margin: 0; @top-left { content: none; border: none; } @top-right { content: none; border: none; } @bottom-center { content: none; } }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; }
body { font-family: Cambria, "Cambria Math", "Times New Roman", serif; font-size: 11pt; line-height: 1.42;
       color: #000; margin: 0; text-align: justify; hyphens: auto; -webkit-hyphens: auto; }
p { margin: 0 0 2.6mm; text-indent: 0; }
p + p { text-indent: 0; }
b { font-weight: 700; }
code, pre { font-family: Consolas, "Courier New", monospace; }
code { font-size: 9.2pt; hyphens: none; }
pre { font-size: 8.8pt; background: #f4f4f4; border: 0.4pt solid #bbb; padding: 2.5mm 3.5mm; margin: 2mm 0 3.5mm;
      white-space: pre-wrap; text-align: left; break-inside: avoid; line-height: 1.35; }
ul, ol { margin: 0 0 2.8mm; padding-left: 7mm; } li { margin-bottom: 1mm; }
h1, h2, h3 { hyphens: none; -webkit-hyphens: none; text-align: left; font-weight: 700; break-after: avoid; }
/* chapitres façon \chapter */
h1.chap { break-before: page; margin: 18mm 0 12mm; font-size: 24pt; line-height: 1.2; }
h1.chap .chapnum { display: block; font-size: 17pt; margin-bottom: 5mm; }
h1.chap.nonum { margin-top: 18mm; }
h1.chap.abstract { break-before: auto; margin-top: 14mm; }
h2 { font-size: 14pt; margin: 7mm 0 2.5mm; }
h3 { font-size: 11.5pt; margin: 5mm 0 2mm; }
h2 .num, h3 .num { display: inline-block; min-width: 11mm; }
h3 .num { min-width: 14mm; }
.chapintro { font-style: italic; margin-bottom: 5mm; }
/* tableaux façon booktabs */
table.bt { border-collapse: collapse; margin: 1mm auto 5mm; font-size: 9.8pt; width: 100%;
           border-top: 1.1pt solid #000; border-bottom: 1.1pt solid #000; break-inside: avoid; line-height: 1.3; }
table.bt caption { caption-side: top; font-size: 10pt; padding-bottom: 2mm; text-align: center; }
table.bt th { font-weight: 700; text-align: left; padding: 1.4mm 2mm; border-bottom: 0.6pt solid #000; vertical-align: bottom; }
table.bt td { padding: 1.1mm 2mm; vertical-align: top; text-align: left; }
table.bt .num, table.bt th.num { text-align: right; white-space: nowrap; }
table.bt td.num[colspan] { text-align: center; white-space: normal; }
.cap-label { font-weight: 700; }
/* figures */
figure { margin: 3mm auto 5mm; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; }
figure.w100 img { width: 100%; } figure.w90 img { width: 90%; } figure.w80 img { width: 80%; }
figure.w75 img { width: 75%; } figure.w62 img { width: 62%; }
figcaption { font-size: 10pt; margin-top: 2mm; text-align: center; }
figcaption.sub { font-size: 9.5pt; }
.fig2-wrap { break-inside: avoid; margin: 3mm 0 5mm; }
.fig2 { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; align-items: end; }
.fig2 figure { margin: 0; } .fig2 img { width: 100%; border: 0.4pt solid #999; }
.fig2cap figcaption { margin-top: 3mm; }
/* équations */
.eq { display: flex; align-items: center; margin: 3mm 0 3.5mm; font-family: "Cambria Math", Cambria, serif; font-size: 11.5pt; }
.eq .eqbody { flex: 1; text-align: center; }
.eq .eqnum { width: 16mm; text-align: right; font-family: Cambria, serif; font-size: 11pt; }
/* encadrés */
.framed { border: 0.6pt solid #000; padding: 3mm 5mm; margin: 2mm 0 4mm; break-inside: avoid; }
.framed p { margin: 0; font-style: italic; }
.remark { margin: 2mm 0 4mm; padding: 2.5mm 4mm; border-left: 1.2pt solid #000; background: #f6f6f6; break-inside: avoid; }
.keywords { margin-top: 4mm; }
/* page de titre */
.titlepage { height: 297mm; width: 210mm; padding: 34mm 26mm 26mm; text-align: center; position: relative; }
.tp-top { font-size: 15pt; font-variant: small-caps; letter-spacing: 0.5px; }
.tp-top span { font-size: 13pt; }
.tp-rule-thick { border: 0; border-top: 1.6pt solid #000; margin: 20mm 0 7mm; }
.tp-rule-thin { border: 0; border-top: 0.6pt solid #000; margin: 7mm 0 0; }
.tp-title { font-size: 34pt; font-weight: 700; margin-bottom: 5mm; }
.tp-subtitle { font-size: 15pt; line-height: 1.35; }
.tp-kind { margin-top: 16mm; font-size: 17pt; font-variant: small-caps; letter-spacing: 1px; }
.tp-people { width: 100%; margin-top: 34mm; font-size: 12.5pt; line-height: 1.6; }
.tp-people td { vertical-align: top; width: 50%; }
.tp-people td:first-child { text-align: left; } .tp-people td:last-child { text-align: right; }
.sc { font-variant: small-caps; }
.tp-date { position: absolute; bottom: 28mm; left: 0; right: 0; font-size: 13pt; }
/* listes */
.toc-line { hyphens: none; -webkit-hyphens: none; display: flex; align-items: baseline; margin: 0; line-height: 1.55; }
.toc-line .t { flex: 0 1 auto; padding-right: 1.5mm; }
.toc-line .dots { flex: 1; border-bottom: 1px dotted #000; margin: 0 1.5mm 1.2mm; min-width: 6mm; }
.toc-line .p { flex: 0 0 auto; min-width: 7mm; text-align: right; }
.toc-line.l1 { font-weight: 700; margin-top: 2.6mm; }
.toc-line.l1 .dots { border-bottom-color: transparent; }
.toc-line.l2 { padding-left: 8mm; }
.toc-line .n { display: inline-block; min-width: 10mm; }
.toc-line.l1 .n { min-width: 8mm; }
.toc-line.fig .n { min-width: 12mm; }
table.abbr td { padding: 0.9mm 0; vertical-align: top; } table.abbr td:first-child { width: 26mm; font-weight: 700; }
ol.biblio { list-style: none; counter-reset: bib; padding-left: 10mm; }
ol.biblio li { counter-increment: bib; position: relative; margin-bottom: 2.2mm; text-align: left; }
ol.biblio li::before { content: "[" counter(bib) "]"; position: absolute; left: -10mm; }
section.front { }
"""

def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()

def build(pages=None):
    body = "".join(open(os.path.join(HERE, f), encoding="utf-8").read() for f in ("part1.html", "part2.html", "part3.html"))
    chap, app, sec, sub, fig, tab, eq = 0, 0, 0, 0, 0, 0, 0
    label = ""          # "3" ou "A"
    toc, lof, lot = [], [], []

    pat = re.compile(r'<h1 class="([^"]*)">(.*?)</h1>|<h2( class="nonum")?>(.*?)</h2>|<h3>(.*?)</h3>'
                     r'|<figcaption>(.*?)</figcaption>|<caption>(.*?)</caption>|<div class="eq">(.*?)</div>', re.S)

    def sub_fn(m):
        nonlocal chap, app, sec, sub, fig, tab, eq, label
        if m.group(1) is not None:
            cls, title = m.group(1), m.group(2)
            sec = sub = fig = tab = eq = 0
            if "notoc" in cls:
                return m.group(0)
            if "nonum" in cls:
                label = ""
                toc.append(("l1", "", strip_tags(title), strip_tags(title)))
                return m.group(0)
            if "appendix" in cls:
                app += 1; label = chr(64 + app)
                toc.append(("l1", label, strip_tags(title), f"Annexe {label}"))
                return f'<h1 class="{cls}"><span class="chapnum">Annexe {label}</span>{title}</h1>'
            chap += 1; label = str(chap)
            toc.append(("l1", label, strip_tags(title), f"Chapitre {label}"))
            return f'<h1 class="{cls}"><span class="chapnum">Chapitre {label}</span>{title}</h1>'
        if m.group(4) is not None:
            title = m.group(4)
            if m.group(3) or not label:
                return m.group(0)
            sec += 1; sub = 0; n = f"{label}.{sec}"
            first = strip_tags(title).split()[0]
            toc.append(("l2", n, strip_tags(title), f"{n} {first}"))
            return f'<h2><span class="num">{n}</span>{title}</h2>'
        if m.group(5) is not None:
            if not label:
                return m.group(0)
            sub += 1
            return f'<h3><span class="num">{label}.{sec}.{sub}</span>{m.group(5)}</h3>'
        if m.group(6) is not None:
            fig += 1; n = f"{label}.{fig}"
            lof.append((n, strip_tags(m.group(6)), f"Figure {n} –"))
            return f'<figcaption><span class="cap-label">Figure {n}</span> – {m.group(6)}</figcaption>'
        if m.group(7) is not None:
            tab += 1; n = f"{label}.{tab}"
            lot.append((n, strip_tags(m.group(7)), f"Tableau {n} –"))
            return f'<caption><span class="cap-label">Tableau {n}</span> – {m.group(7)}</caption>'
        if m.group(8) is not None:
            eq += 1
            return f'<div class="eq"><span class="eqnum"></span><span class="eqbody">{m.group(8)}</span><span class="eqnum">({label}.{eq})</span></div>'
        return m.group(0)

    body = pat.sub(sub_fn, body)

    def pg(key):
        return str(pages.get(key, "")) if pages else "00"

    def line(cls, n, t, key):
        nhtml = f'<span class="n">{n}</span>' if n else ""
        return f'<div class="toc-line {cls}"><span class="t">{nhtml}{html.escape(t)}</span><span class="dots"></span><span class="p">{pg(key)}</span></div>'

    toc_html = "".join(line(c, n, t, k) for c, n, t, k in toc)
    lof_html = "".join(line("l2 fig", n, t, k) for n, t, k in lof)
    lot_html = "".join(line("l2 fig", n, t, k) for n, t, k in lot)
    body = body.replace('<div id="TOC"></div>', toc_html).replace('<div id="LOF"></div>', lof_html).replace('<div id="LOT"></div>', lot_html)
    keys = [k for _, _, _, k in toc] + [k for _, _, k in lof] + [k for _, _, k in lot]
    doc = f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>PhishGuard AI — Rapport de projet</title><style>{CSS}</style></head><body>{body}</body></html>'
    path = os.path.join(HERE, "rapport_projet.html")
    open(path, "w", encoding="utf-8").write(doc)
    return path, keys

def to_pdf(path):
    url = "file:///" + path.replace("\\", "/").replace(" ", "%20")
    subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={PROFILE}",
                    f"--print-to-pdf={OUT}", url], check=True, capture_output=True)

def norm(s):
    s = unicodedata.normalize("NFC", s).replace("\r", " ").replace("\n", " ").replace("\u00a0", " ").replace("\u202f", " ")
    s = s.replace("\ufffe", "").replace("\u00ad", "").replace("\x02", "")
    return re.sub(r"\s+", "", s)

def find_pages(keys):
    doc = pdfium.PdfDocument(OUT)
    texts = [norm(doc[i].get_textpage().get_text_range()) for i in range(len(doc))]
    start = next(i for i, t in enumerate(texts) if "Listedesabréviations" in t) + 1
    out, missing, chap_pages = {}, [], {}
    for k in keys:
        nk = norm(k)
        # cherche à partir de la page du chapitre correspondant (évite "3.4.1" pour "4.1")
        lo = start
        m = re.match(r"(?:Figure |Tableau )?([0-9A-Z]+)\.", k)
        if m and m.group(1) in chap_pages:
            lo = chap_pages[m.group(1)] - 1
        hit = next((i for i in range(lo, len(texts)) if re.search(r"(?<![0-9][.])" + re.escape(nk), texts[i])), None)
        if hit is None:  # le caractère précédent peut être la fin d'un nombre
            hit = next((i for i in range(lo, len(texts)) if nk in texts[i]), None)
        if hit is not None and re.fullmatch(r"(Chapitre|Annexe) ([0-9A-Z]+)", k):
            chap_pages[k.split()[1]] = hit + 1
        if hit is None:
            missing.append(k)
        else:
            out[k] = hit + 1
    return out, missing, len(doc)

path, keys = build()
to_pdf(path)
pages, missing, n1 = find_pages(keys)
path, _ = build(pages)
to_pdf(path)
_, missing2, n2 = find_pages(keys)
print(f"pages: {n1} -> {n2}; entrées: {len(keys)}; introuvables: {missing2}")
