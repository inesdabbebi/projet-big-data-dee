// Body content of the 6 new fusion slides (4.1-4.6), on a 20 x 11.25 in canvas
// like Analyse.pptx. Header (title, subtitle, band, footer) comes from the
// existing slides; splice_fusion.py puts these bodies into them.
// Coordinates below are written for a 13.333 x 7.5 slide and scaled by U.
const pptxgen = require("pptxgenjs");
const path = require("path");
const sharp = require("sharp");
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const fa = require("react-icons/fa");

const U = 1.5;
const FIG = path.join(__dirname, "fig");
const H = { ink: "12263F", muted: "55657A", soft: "EEF4FA", line: "D3DFEA", dark: "0B4A7D", blue: "2B55B0", sky: "1B86D0",
  teal: "0E9C94", green: "6BB043", gold: "E8A322", red: "E5484D", white: "FFFFFF", grey: "9AA8B8" };
const M = { url: H.blue, img: H.sky, lex: H.teal, txt: H.gold };

const pres = new pptxgen();
pres.defineLayout({ name: "G", width: 20, height: 11.25 });
pres.layout = "G";
pres.theme = { headFontFace: "Calibri", bodyFontFace: "Calibri" };

const sc = (o) => {
  const r = Object.assign({}, o);
  for (const k of ["x", "y", "w", "h"]) if (typeof r[k] === "number") r[k] *= U;
  if (r.fontSize) r.fontSize = Math.round(r.fontSize * U * 10) / 10;
  if (r.rectRadius) r.rectRadius *= U;
  if (r.line && r.line.width) r.line = Object.assign({}, r.line, { width: r.line.width * U });
  return r;
};
const cache = {};
async function iconData(I, color) {
  const k = I.name + color;
  if (!cache[k]) {
    const svg = renderToStaticMarkup(React.createElement(I, { size: 256, color: "#" + color }));
    cache[k] = "image/png;base64," + (await sharp(Buffer.from(svg)).resize(256, 256).png().toBuffer()).toString("base64");
  }
  return cache[k];
}
const T = (s, t, o) => s.addText(t, sc(Object.assign({ isTextBox: true, margin: 0, fontSize: 14, color: H.ink, valign: "top", fontFace: "Calibri" }, o)));
const R = (s, o, round = true) => s.addShape(round ? pres.shapes.ROUNDED_RECTANGLE : pres.shapes.RECTANGLE,
  sc(Object.assign(round ? { rectRadius: 0.1 } : {}, o)));
function card(s, x, y, w, h, fill = H.white) {
  const light = fill === H.white || fill === H.soft;
  R(s, { x, y, w, h, fill: { color: fill }, line: { color: light ? H.line : fill, width: 1 },
    shadow: light ? { type: "outer", color: "0B4A7D", opacity: 0.08, blur: 6, offset: 2, angle: 90 } : undefined });
}
async function icon(s, I, x, y, d, circle) {
  s.addShape(pres.shapes.OVAL, sc({ x, y, w: d, h: d, fill: { color: circle }, line: { color: circle } }));
  const p = d * 0.26;
  s.addImage(sc({ data: await iconData(I, "FFFFFF"), x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p }));
}
function arrow(s, x1, y1, x2, y2, color = "8FB0D3", width = 2) {
  s.addShape(pres.shapes.LINE, sc({ x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.max(Math.abs(x2 - x1), 0.001), h: Math.max(Math.abs(y2 - y1), 0.001),
    flipV: (y2 < y1) !== (x2 < x1), line: { color, width, endArrowType: "triangle" } }));
}
const pill = (s, x, y, w, h, t, fill, fs = 16) => { R(s, { x, y, w, h, rectRadius: h / 2, fill: { color: fill }, line: { color: fill } });
  T(s, t, { x, y, w, h, fontSize: fs, bold: true, color: H.white, align: "center", valign: "middle" }); };

const models = [["URL domaine", fa.FaLink, M.url], ["Capture", fa.FaImage, M.img], ["URL lexicale", fa.FaCode, M.lex], ["Texte", fa.FaFileAlt, M.txt]];

const D = [
  { c: H.sky, I: fa.FaImage, model: "MobileNetV3-Small", lib: "CNN pré-entraîné · PyTorch · données Zenodo",
    input: "La capture d'écran de la page (224 × 224 pixels)",
    why: ["Pré-entraîné sur ImageNet : apprend bien avec peu de captures",
          "Le plus léger des CNN comparés : 2,5 M de paramètres (ResNet50 : 25,6 M, VGG16 : 138,4 M)",
          "Rapide sur CPU : adapté à une API sans GPU"],
    rows: [["ROC-AUC", "0,935"], ["F1", "0,753"], ["Précision", "0,844"], ["Rappel", "0,680"], ["Test", "2 558 captures · seuil 0,5"]] },
  { c: "C98A10", I: fa.FaFileAlt, model: "TF-IDF + régression logistique", lib: "Spark MLlib · données Phish360",
    input: "Le texte visible de la page , en TF-IDF (65 536 dimensions)",
    why: ["Très efficace sur le texte : meilleur modèle des quatre (ROC-AUC 0,991)",
          "Interprétable : on voit quels mots poussent vers le phishing",
          "Version 2 réentraînée : un texte court n'est plus jugé suspect"],
    rows: [["ROC-AUC", "0,991"], ["F1", "0,957"], ["Précision", "0,971"], ["Rappel", "0,942"], ["Test", "1 482 pages · seuil 0,26"]] }];

(async () => {
  for (const d of D) {
    const s = pres.addSlide();
    card(s, 0.6, 1.95, 6.85, 4.85);
    await icon(s, d.I, 0.85, 2.15, 0.75, d.c);
    T(s, d.model, { x: 1.8, y: 2.15, w: 5.5, h: 0.42, fontSize: 20, bold: true, color: d.c });
    T(s, d.lib, { x: 1.8, y: 2.57, w: 5.5, h: 0.32, fontSize: 13, color: H.muted });
    R(s, { x: 0.85, y: 3.15, w: 6.35, h: 0.55, fill: { color: H.soft }, line: { color: H.line, width: 1 } });
    T(s, [{ text: "Entrée : ", options: { bold: true, color: H.dark } }, { text: d.input }], { x: 1.0, y: 3.15, w: 6.1, h: 0.55, fontSize: 14, valign: "middle" });
    T(s, "Pourquoi ce modèle ?", { x: 0.85, y: 3.95, w: 6, h: 0.4, fontSize: 16, bold: true, color: H.dark });
    for (let i = 0; i < 3; i++) {
      const y = 4.45 + i * 0.75;
      await icon(s, fa.FaCheck, 0.88, y + 0.04, 0.4, H.teal);
      T(s, d.why[i], { x: 1.45, y, w: 5.8, h: 0.6, fontSize: 14, valign: "middle" });
    }
    T(s, "Résultats sur le test", { x: 7.75, y: 1.95, w: 5, h: 0.42, fontSize: 17, bold: true, color: H.dark });
    const hdr = { bold: true, color: "FFFFFF", fill: { color: H.dark }, fontSize: 15 * U };
    const tbl = [[{ text: "Métrique", options: hdr }, { text: "Valeur", options: Object.assign({}, hdr, { align: "center" }) }]];
    d.rows.forEach(([k, v], i) => {
      const last = i === d.rows.length - 1, fill = { color: i % 2 ? "FFFFFF" : H.soft };
      tbl.push([{ text: k, options: { bold: true, color: H.ink, fill, fontSize: (last ? 13 : 15) * U } },
                { text: v, options: { bold: !last, color: last ? H.muted : d.c, fill, align: "center", fontSize: (last ? 13 : 20) * U } }]);
    });
    s.addTable(tbl, { x: 7.75 * U, y: 2.5 * U, w: 4.98 * U, colW: [1.7 * U, 3.28 * U], rowH: 0.72 * U, valign: "middle",
      fontFace: "Calibri", border: { type: "solid", pt: 1, color: H.line }, margin: [0, 0.22, 0, 0.22] });
  }
  await pres.writeFile({ fileName: path.join(__dirname, "part3b_new.pptx") });
  console.log("written");
})();
