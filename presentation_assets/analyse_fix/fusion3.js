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
  const s = pres.addSlide();
  // method
  card(s, 0.6, 1.95, 4.45, 2.8);
  T(s, "Comment on a trouvé a et b", { x: 0.82, y: 2.05, w: 4.1, h: 0.36, fontSize: 15, bold: true, color: H.dark });
  const steps = ["On essaie 21 valeurs : 0 ; 0,05 ; 0,10 ; … ; 1",
    "Pour chacune, on calcule le score fusionné sur la validation, jamais sur le test",
    "On mesure l'AUC : le mélange sépare-t-il bien phishing et légitime ?",
    "On garde la valeur qui donne la meilleure AUC"];
  for (let i = 0; i < 4; i++) {
    const y = 2.5 + i * 0.5;
    s.addShape(pres.shapes.OVAL, sc({ x: 0.82, y: y + 0.02, w: 0.34, h: 0.34, fill: { color: [H.blue, H.teal, H.sky, H.gold][i] }, line: { color: H.white, width: 0.1 } }));
    T(s, String(i + 1), { x: 0.82, y: y + 0.02, w: 0.34, h: 0.34, fontSize: 13, bold: true, color: H.white, align: "center", valign: "middle" });
    T(s, steps[i], { x: 1.3, y, w: 3.6, h: 0.46, fontSize: 12.5, valign: "middle" });
  }
  T(s, "Même méthode pour α (0,50).", { x: 0.82, y: 4.45, w: 4.0, h: 0.24, fontSize: 11, italic: true, color: H.muted });
  // curves a and b
  const cv = [["s22_curve_a.png", "a = 0,45", H.blue, "AUC val. 0,979", "URL seule 0,948 · capture 0,925"],
    ["s22_curve_b.png", "b = 0,05", H.teal, "AUC val. 0,991", "texte seul 0,989 · URL 0,889"]];
  for (let i = 0; i < 2; i++) {
    const [f, k, c, l1, l2] = cv[i], x = 5.2 + i * 3.8;
    card(s, x, 1.95, 3.73, 2.8);
    s.addImage(sc({ path: path.join(FIG, f), x: x + 0.1, y: 2.0, w: 3.53, h: 3.53 / 1.682 }));
    pill(s, x + 0.18, 4.2, 1.2, 0.42, k, c, 15);
    T(s, l1, { x: x + 1.5, y: 4.15, w: 2.15, h: 0.27, fontSize: 13.5, bold: true, color: c });
    T(s, l2, { x: x + 1.5, y: 4.42, w: 2.15, h: 0.25, fontSize: 10.5, color: H.muted });
  }
  // bottom boxes (unchanged)
  const box = (x, title, chips, note) => {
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
  box(0.6, "Poids réel de chaque modèle (4 sources)",
    [["22,5 %", "URL domaine", M.url], ["27,5 %", "Capture", M.img], ["2,5 %", "URL lexicale", M.lex], ["47,5 %", "Texte", "C98A10"]],
    "b = 0,05 ne veut pas dire 95 % : le texte pèse 47,5 % du score final.");
  box(6.75, "Seuil de décision par mode",
    [["0,64", "URL seule", H.dark], ["0,23", "URL + capture", H.sky], ["0,50", "URL + texte", "C98A10"], ["0,36*", "Complet", H.muted]],
    "Max. de phishing détecté avec ≤ 5 % de fausses alertes. * moyenne des voisins.");
  await pres.writeFile({ fileName: path.join(__dirname, "fusion3_new.pptx") });
  console.log("written");
})();
