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

const S3 = [
  { fig: "roc_url_zenodo.png", c: H.blue, I: fa.FaLink, model: "GBT (Gradient Boosted Trees)", lib: "Zenodo · Spark MLlib",
    rows: [["Entrée", "Le domaine de l'URL : 12 variables (entropie, longueur, chiffres, tirets…)"],
           ["Paramètres", "120 arbres · profondeur 5 · pas 0,1 · 80 % des données par arbre"],
           ["Pourquoi", "Meilleur F1 en validation (0,991), devant la régression logistique et le Random Forest"]],
    n: "15 380", thr: "0,5", m: ["0,941", "0,824", "0,969", "0,717"] },
  { fig: "roc_url_phish360.png", c: H.teal, I: fa.FaCode, model: "GBT (Gradient Boosted Trees)", lib: "Phish360 · Spark MLlib",
    rows: [["Entrée", "L'URL complète : 10 variables (longueur, points, /, @, ?, =, HTTPS…)"],
           ["Paramètres", "60 arbres · profondeur 5 · pas 0,1 · seuil 0,40"],
           ["Pourquoi", "Meilleur en validation (PR-AUC 0,823) ; il voit le chemin que le modèle Zenodo ignore"]],
    n: "1 487", thr: "0,40", m: ["0,887", "0,772", "0,748", "0,798"] },
  { fig: "roc_capture.png", c: H.sky, I: fa.FaImage, model: "MobileNetV3-Small", lib: "Zenodo · PyTorch",
    rows: [["Entrée", "La capture d'écran de la page, en 224 × 224 pixels"],
           ["Paramètres", "Poids ImageNet, base gelée · AdamW, lr 3e-4 · 4 époques"],
           ["Pourquoi", "CNN pré-entraîné (ImageNet) le plus léger : 2,5 M de paramètres, rapide sur CPU"]],
    n: "2 558", thr: "0,5", m: ["0,935", "0,753", "0,844", "0,680"] }];

(async () => {
  for (const d of S3) {
    const s = pres.addSlide();
    card(s, 0.6, 1.95, 6.55, 4.85);
    s.addImage(sc({ path: path.join(FIG, d.fig), x: 0.75, y: 2.05, w: 6.25, h: 6.25 * 6.8 / 9.45 }));
    // model card
    card(s, 7.4, 1.95, 5.33, 3.0);
    await icon(s, d.I, 7.6, 2.12, 0.62, d.c);
    T(s, d.model, { x: 8.4, y: 2.1, w: 4.2, h: 0.38, fontSize: 17, bold: true, color: d.c });
    T(s, d.lib, { x: 8.4, y: 2.47, w: 4.2, h: 0.3, fontSize: 13, color: H.muted });
    for (let i = 0; i < 3; i++) {
      const y = 2.98 + i * 0.64;
      T(s, d.rows[i][0], { x: 7.6, y, w: 1.15, h: 0.58, fontSize: 13, bold: true, color: H.dark });
      T(s, d.rows[i][1], { x: 8.75, y, w: 3.85, h: 0.6, fontSize: 13 });
    }
    // results
    card(s, 7.4, 5.1, 5.33, 1.7);
    T(s, `Résultat sur le test · n = ${d.n} · seuil ${d.thr}`, { x: 7.6, y: 5.18, w: 5.0, h: 0.34, fontSize: 14, bold: true, color: H.dark });
    const lab = ["ROC-AUC", "F1", "Précision", "Rappel"];
    for (let j = 0; j < 4; j++) {
      const x = 7.6 + j * 1.25;
      R(s, { x, y: 5.58, w: 1.15, h: 1.07, fill: { color: j === 0 ? d.c : H.soft }, line: { color: j === 0 ? d.c : H.line, width: 1 } });
      T(s, d.m[j], { x, y: 5.62, w: 1.15, h: 0.55, fontSize: 20, bold: true, color: j === 0 ? H.white : d.c, align: "center", valign: "middle" });
      T(s, lab[j], { x, y: 6.2, w: 1.15, h: 0.35, fontSize: 12, color: j === 0 ? "E8F1FA" : H.muted, align: "center" });
    }
  }
  await pres.writeFile({ fileName: path.join(__dirname, "part3_new.pptx") });
  console.log("written");
})();
