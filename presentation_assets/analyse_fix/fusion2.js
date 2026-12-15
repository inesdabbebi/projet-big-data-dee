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

(async () => {
  // ---------- 4.1 Principe de la fusion ----------
  let s = pres.addSlide();
  const ym = [2.0, 2.66, 3.62, 4.28];
  for (let i = 0; i < 4; i++) {
    const [n, I, c] = models[i];
    card(s, 0.6, ym[i], 2.45, 0.56);
    await icon(s, I, 0.7, ym[i] + 0.08, 0.4, c);
    T(s, n, { x: 1.22, y: ym[i], w: 1.8, h: 0.56, fontSize: 15, bold: true, valign: "middle" });
  }
  const br = [["Branche Zenodo", "a = 0,45", "0,45 × URL domaine + 0,55 × capture", H.blue, 2.11],
    ["Branche Phish360", "b = 0,05", "0,05 × URL lexicale + 0,95 × texte", H.teal, 3.73]];
  for (const [t, w, f, c, y] of br) {
    card(s, 3.45, y, 3.8, 1.0);
    T(s, t, { x: 3.65, y: y + 0.12, w: 2.3, h: 0.36, fontSize: 15, bold: true, color: c });
    pill(s, 5.85, y + 0.11, 1.2, 0.38, w, c, 14);
    T(s, f, { x: 3.65, y: y + 0.56, w: 3.5, h: 0.36, fontSize: 14 });
  }
  arrow(s, 3.1, 2.28, 3.4, 2.5); arrow(s, 3.1, 2.94, 3.4, 2.72);
  arrow(s, 3.1, 3.9, 3.4, 4.12); arrow(s, 3.1, 4.56, 3.4, 4.34);
  card(s, 7.65, 2.67, 2.75, 1.5, H.dark);
  T(s, "Score final", { x: 7.85, y: 2.8, w: 1.4, h: 0.36, fontSize: 15, bold: true, color: "9BE3D8" });
  pill(s, 9.05, 2.79, 1.2, 0.38, "α = 0,50", H.sky, 14);
  T(s, "0,50 × Zenodo\n+ 0,50 × Phish360", { x: 7.85, y: 3.3, w: 2.45, h: 0.75, fontSize: 15, bold: true, color: H.white });
  arrow(s, 7.3, 2.61, 7.6, 3.2); arrow(s, 7.3, 4.23, 7.6, 3.65);
  arrow(s, 10.45, 3.42, 10.75, 3.42);
  T(s, "score ≥ seuil du mode ?", { x: 10.75, y: 2.5, w: 1.98, h: 0.35, fontSize: 12, color: H.muted, align: "center" });
  pill(s, 10.8, 2.93, 1.93, 0.48, "Phishing", H.red);
  pill(s, 10.8, 3.55, 1.93, 0.48, "Légitime", H.teal);
  T(s, "sinon", { x: 10.8, y: 4.08, w: 1.93, h: 0.3, fontSize: 12, color: H.muted, align: "center" });
  const why = [[fa.FaBalanceScale, H.blue, "Moyenne pondérée", "Simple et explicable. Meilleure AUC test parmi 4 stratégies : 0,963 (URL + capture), 0,993 (URL + texte)."],
    [fa.FaSitemap, H.teal, "Deux branches", "Aucun jeu ne contient les 4 sources : a est réglé sur Zenodo, b sur Phish360, α sur les deux."],
    [fa.FaPuzzlePiece, H.gold, "Source absente", "Son modèle est retiré et les poids sont renormalisés : jamais remplacé par 0."]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.1;
    card(s, x, 5.05, 3.93, 1.7);
    await icon(s, why[i][0], x + 0.2, 5.22, 0.55, why[i][1]);
    T(s, why[i][2], { x: x + 0.9, y: 5.22, w: 2.9, h: 0.4, fontSize: 16, bold: true });
    T(s, why[i][3], { x: x + 0.9, y: 5.65, w: 2.9, h: 1.0, fontSize: 13, color: H.muted });
  }

  // ---------- 4.2 Valeurs des poids et des seuils ----------
  s = pres.addSlide();
  const rows = [["a = 0,45", H.blue, "URL domaine", 45, M.url, "Capture", 55, M.img, "Niveaux proches, erreurs différentes", "AUC val. 0,979 · URL seule 0,948 · capture seule 0,925"],
    ["b = 0,05", H.teal, "URL lexicale", 5, M.lex, "Texte", 95, M.txt, "Le texte est bien plus fiable que l'URL", "AUC val. 0,991 · texte seul 0,989 · URL seule 0,889"],
    ["α = 0,50", H.sky, "Zenodo", 50, H.dark, "Phish360", 50, H.grey, "Deux branches de niveau proche", "AUC val. 0,785 · Zenodo seule 0,753 · Phish360 seule 0,751"]];
  for (let i = 0; i < 3; i++) {
    const [k, kc, n1, p1, c1, n2, p2, c2, l1, l2] = rows[i], y = 1.95 + i * 0.95;
    card(s, 0.6, y, 12.13, 0.82);
    pill(s, 0.82, y + 0.17, 1.3, 0.48, k, kc, 17);
    const bx = 2.45, bw = 3.9, w1 = bw * p1 / 100;
    R(s, { x: bx, y: y + 0.13, w: w1, h: 0.3, fill: { color: c1 }, line: { color: c1 } }, false);
    R(s, { x: bx + w1, y: y + 0.13, w: bw - w1, h: 0.3, fill: { color: c2 }, line: { color: c2 } }, false);
    T(s, `${n1} ${p1} %`, { x: bx, y: y + 0.5, w: 2.2, h: 0.25, fontSize: 12, bold: true, color: c1 });
    T(s, `${n2} ${p2} %`, { x: bx + bw - 2.2, y: y + 0.5, w: 2.2, h: 0.25, fontSize: 12, bold: true, color: c2 === H.grey ? H.muted : c2, align: "right" });
    T(s, l1, { x: 6.75, y: y + 0.1, w: 5.8, h: 0.32, fontSize: 15, bold: true });
    T(s, l2, { x: 6.75, y: y + 0.45, w: 5.8, h: 0.28, fontSize: 13, color: H.muted });
  }
  const box = async (x, title, chips, note) => {
    card(s, x, 4.9, 5.98, 1.9);
    T(s, title, { x: x + 0.2, y: 5.02, w: 5.6, h: 0.36, fontSize: 15, bold: true, color: H.dark });
    for (let j = 0; j < 4; j++) {
      const cx = x + 0.2 + j * 1.42, [v, l, c] = chips[j];
      R(s, { x: cx, y: 5.45, w: 1.3, h: 0.95, fill: { color: H.soft }, line: { color: H.line, width: 1 } });
      T(s, v, { x: cx, y: 5.5, w: 1.3, h: 0.5, fontSize: 22, bold: true, color: c, align: "center", valign: "middle" });
      T(s, l, { x: cx, y: 6.02, w: 1.3, h: 0.3, fontSize: 11.5, color: H.muted, align: "center" });
    }
    T(s, note, { x: x + 0.2, y: 6.45, w: 5.6, h: 0.28, fontSize: 11, italic: true, color: H.muted });
  };
  await box(0.6, "Poids réel de chaque modèle (4 sources)",
    [["22,5 %", "URL domaine", M.url], ["27,5 %", "Capture", M.img], ["2,5 %", "URL lexicale", M.lex], ["47,5 %", "Texte", "C98A10"]],
    "b = 0,05 ne veut pas dire 95 % : le texte pèse 47,5 % du score final.");
  await box(6.75, "Seuil de décision par mode",
    [["0,64", "URL seule", H.dark], ["0,23", "URL + capture", H.sky], ["0,50", "URL + texte", "C98A10"], ["0,36*", "Complet", H.muted]],
    "Max. de phishing détecté avec ≤ 5 % de fausses alertes. * moyenne des voisins.");

  await pres.writeFile({ fileName: path.join(__dirname, "fusion2_new.pptx") });
  console.log("written");
})();
