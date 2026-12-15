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
  // ---------- 4.1 L'idée ----------
  let s = pres.addSlide();
  const y0 = 2.05;
  for (let i = 0; i < 4; i++) {
    const [n, I, c] = models[i], y = y0 + i * 0.66;
    card(s, 0.6, y, 2.75, 0.54);
    await icon(s, I, 0.7, y + 0.07, 0.4, c);
    T(s, n, { x: 1.2, y, w: 1.4, h: 0.54, fontSize: 15, bold: true, valign: "middle" });
    T(s, "score", { x: 2.55, y, w: 0.7, h: 0.54, fontSize: 12, color: H.muted, valign: "middle", align: "right" });
    arrow(s, 3.4, y + 0.27, 4.15, 2.05 + 1.27);
  }
  card(s, 4.2, 2.55, 3.2, 1.55, H.dark);
  T(s, "Moyenne pondérée", { x: 4.35, y: 2.7, w: 2.9, h: 0.45, fontSize: 20, bold: true, color: H.white, align: "center" });
  T(s, "un poids par modèle\n(a, b, α)", { x: 4.35, y: 3.2, w: 2.9, h: 0.75, fontSize: 14, color: "CFE3F5", align: "center" });
  arrow(s, 7.45, 3.32, 8.15, 3.32);
  card(s, 8.2, 2.75, 1.9, 1.15);
  T(s, "Score final", { x: 8.2, y: 2.85, w: 1.9, h: 0.35, fontSize: 13, color: H.muted, align: "center" });
  T(s, "0 à 1", { x: 8.2, y: 3.2, w: 1.9, h: 0.5, fontSize: 24, bold: true, color: H.dark, align: "center" });
  arrow(s, 10.15, 3.32, 10.75, 3.32);
  T(s, "≥ seuil ?", { x: 10.0, y: 2.8, w: 0.95, h: 0.35, fontSize: 12, color: H.muted, align: "center" });
  pill(s, 10.8, 2.72, 1.95, 0.5, "Phishing", H.red);
  pill(s, 10.8, 3.42, 1.95, 0.5, "Légitime", H.teal);
  T(s, "Pourquoi une moyenne pondérée ?", { x: 0.6, y: 4.95, w: 8, h: 0.4, fontSize: 18, bold: true, color: H.dark });
  const why = [[fa.FaBalanceScale, "Simple et explicable", "Un poids par modèle : on voit qui décide."],
    [fa.FaPuzzlePiece, "Une source manque ?", "On l'ignore, sans réentraîner."],
    [fa.FaTrophy, "Meilleur résultat en test", "AUC 0,963 (URL + capture) et 0,993 (URL + texte)."]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.08;
    card(s, x, 5.45, 3.9, 1.3);
    await icon(s, why[i][0], x + 0.2, 5.62, 0.55, [H.blue, H.teal, H.gold][i]);
    T(s, why[i][1], { x: x + 0.9, y: 5.6, w: 2.85, h: 0.4, fontSize: 16, bold: true });
    T(s, why[i][2], { x: x + 0.9, y: 6.0, w: 2.85, h: 0.65, fontSize: 13, color: H.muted });
  }

  // ---------- 4.2 Le calcul en 3 étapes ----------
  s = pres.addSlide();
  const ys = [2.05, 2.85, 4.05, 4.85];
  for (let i = 0; i < 4; i++) {
    const [n, I, c] = models[i];
    card(s, 0.6, ys[i], 2.7, 0.62);
    await icon(s, I, 0.72, ys[i] + 0.1, 0.42, c);
    T(s, n, { x: 1.25, y: ys[i], w: 2, h: 0.62, fontSize: 15, bold: true, valign: "middle" });
  }
  const br = [["1 · Branche Zenodo", "45 % URL domaine + 55 % capture", "a = 0,45", H.blue, 2.25],
    ["2 · Branche Phish360", "5 % URL lexicale + 95 % texte", "b = 0,05", H.teal, 4.25]];
  for (const [t, f, w, c, y] of br) {
    card(s, 4.0, y, 4.3, 1.05);
    T(s, t, { x: 4.2, y: y + 0.12, w: 2.6, h: 0.35, fontSize: 15, bold: true, color: c });
    pill(s, 6.85, y + 0.12, 1.25, 0.38, w, c, 14);
    T(s, f, { x: 4.2, y: y + 0.55, w: 4.0, h: 0.4, fontSize: 15 });
  }
  arrow(s, 3.35, 2.36, 3.95, 2.65); arrow(s, 3.35, 3.16, 3.95, 2.9);
  arrow(s, 3.35, 4.36, 3.95, 4.65); arrow(s, 3.35, 5.16, 3.95, 4.9);
  card(s, 9.1, 3.05, 3.63, 1.6, H.dark);
  T(s, "3 · Score final", { x: 9.3, y: 3.17, w: 2.2, h: 0.35, fontSize: 15, bold: true, color: "9BE3D8" });
  pill(s, 11.3, 3.17, 1.25, 0.38, "α = 0,50", H.sky, 14);
  T(s, "50 % Zenodo\n+ 50 % Phish360", { x: 9.3, y: 3.65, w: 3.3, h: 0.85, fontSize: 17, bold: true, color: H.white });
  arrow(s, 8.35, 2.78, 9.05, 3.6); arrow(s, 8.35, 4.78, 9.05, 4.1);
  R(s, { x: 0.6, y: 5.95, w: 12.13, h: 0.8, fill: { color: H.soft }, line: { color: H.line, width: 1 } });
  await icon(s, fa.FaPuzzlePiece, 0.8, 6.08, 0.54, H.gold);
  T(s, [{ text: "Une source manque ? ", options: { bold: true } }, { text: "On la retire et son poids passe aux autres modèles. Jamais 0, qui voudrait dire « sûrement légitime »." }],
    { x: 1.55, y: 5.95, w: 11, h: 0.8, fontSize: 15, valign: "middle" });

  // ---------- 4.3 a, b, α : qui pèse combien ? ----------
  s = pres.addSlide();
  const rows = [["a", "0,45", "URL domaine", 45, M.url, "Capture", 55, M.img, "Même niveau (AUC 0,948 et 0,925) mais pas les mêmes erreurs : presque moitié-moitié."],
    ["b", "0,05", "URL lexicale", 5, M.lex, "Texte", 95, M.txt, "Le texte est bien plus fiable (0,989 contre 0,889) : il décide dans sa branche."],
    ["α", "0,50", "Zenodo", 50, H.dark, "Phish360", 50, H.grey, "Deux branches de niveau proche : elles comptent autant."]];
  for (let i = 0; i < 3; i++) {
    const [k, v, n1, p1, c1, n2, p2, c2, why_] = rows[i], y = 2.0 + i * 1.32;
    card(s, 0.6, y, 12.13, 1.15);
    pill(s, 0.85, y + 0.3, 1.35, 0.55, `${k} = ${v}`, [H.blue, H.teal, H.sky][i], 18);
    const bx = 2.55, bw = 4.6, w1 = Math.max(bw * p1 / 100, 0.08);
    R(s, { x: bx, y: y + 0.2, w: w1, h: 0.42, fill: { color: c1 }, line: { color: c1 } }, false);
    R(s, { x: bx + w1, y: y + 0.2, w: bw - w1, h: 0.42, fill: { color: c2 }, line: { color: c2 } }, false);
    T(s, `${n1} ${p1} %`, { x: bx, y: y + 0.7, w: 2.3, h: 0.3, fontSize: 13, bold: true, color: c1 });
    T(s, `${n2} ${p2} %`, { x: bx + bw - 2.3, y: y + 0.7, w: 2.3, h: 0.3, fontSize: 13, bold: true, color: c2 === H.grey ? H.muted : c2, align: "right" });
    T(s, why_, { x: 7.5, y: y + 0.12, w: 5.05, h: 0.9, fontSize: 15, valign: "middle" });
  }
  R(s, { x: 0.6, y: 6.0, w: 12.13, h: 0.75, fill: { color: "FFF6E5" }, line: { color: "F2D59A", width: 1 } });
  T(s, [{ text: "À retenir : ", options: { bold: true, color: "9A6A00" } }, { text: "b = 0,05 ne veut pas dire que le texte décide à 95 %. Dans le score final, le texte pèse ≈ 47 % et l'URL ≈ 53 %." }],
    { x: 0.85, y: 6.0, w: 11.7, h: 0.75, fontSize: 15, valign: "middle" });

  // ---------- 4.4 Comment a, b et α sont choisis ----------
  s = pres.addSlide();
  const cv = [["a", "s22_curve_a.png", "a = 0,45", "AUC 0,979", H.blue, "Mélanger bat l'URL seule (+0,031)"],
    ["b", "s22_curve_b.png", "b = 0,05", "AUC 0,991", H.teal, "Courbe plate jusqu'à 0,35 : choix stable"],
    ["α", "s22_curve_alpha.png", "α = 0,50", "AUC 0,785", H.sky, "Mélanger bat chaque URL seule (+0,032)"]];
  for (let i = 0; i < 3; i++) {
    const [, f, w, auc, c, take] = cv[i], x = 0.6 + i * 4.1;
    card(s, x, 1.95, 3.93, 4.05);
    s.addImage(sc({ path: path.join(FIG, f), x: x + 0.1, y: 2.05, w: 3.73, h: 3.73 / 1.682 }));
    pill(s, x + 0.2, 4.4, 1.35, 0.48, w, c, 16);
    T(s, auc, { x: x + 1.7, y: 4.4, w: 2.0, h: 0.48, fontSize: 17, bold: true, color: c, valign: "middle" });
    T(s, take, { x: x + 0.2, y: 5.0, w: 3.55, h: 0.8, fontSize: 14, color: H.ink });
  }
  R(s, { x: 0.6, y: 6.2, w: 12.13, h: 0.6, fill: { color: H.soft }, line: { color: H.line, width: 1 } });
  T(s, [{ text: "Comment lire : ", options: { bold: true, color: H.dark } }, { text: "on teste 21 valeurs (0 ; 0,05 ; … ; 1). Aux bords, un seul modèle ; le sommet est le meilleur mélange." }],
    { x: 0.85, y: 6.2, w: 11.7, h: 0.6, fontSize: 15, valign: "middle" });

  // ---------- 4.5 Quand dire « phishing » ? ----------
  s = pres.addSlide();
  T(s, "Un seuil pour chaque mode (choisi en validation)", { x: 0.6, y: 1.95, w: 7.3, h: 0.4, fontSize: 17, bold: true, color: H.dark });
  const th = [["URL seule", "0,64", H.dark], ["URL + capture", "0,23", H.sky], ["URL + texte", "0,50", H.gold], ["Complet*", "0,36", H.grey]];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 1.86;
    card(s, x, 2.45, 1.72, 1.3);
    T(s, th[i][1], { x, y: 2.55, w: 1.72, h: 0.65, fontSize: 30, bold: true, color: th[i][2] === H.grey ? H.muted : th[i][2], align: "center", valign: "middle" });
    T(s, th[i][0], { x, y: 3.25, w: 1.72, h: 0.35, fontSize: 13, color: H.muted, align: "center" });
  }
  T(s, "Règle : détecter le plus de phishing avec au plus 5 % de fausses alertes.   * moyenne des deux seuils voisins", { x: 0.6, y: 3.85, w: 7.3, h: 0.5, fontSize: 12, color: H.muted, italic: true });
  card(s, 8.3, 1.95, 4.43, 2.4, H.dark);
  T(s, "Pourquoi pas 0,5 partout ?", { x: 8.5, y: 2.08, w: 4.1, h: 0.4, fontSize: 16, bold: true, color: "9BE3D8" });
  T(s, "84 %", { x: 8.5, y: 2.5, w: 1.9, h: 0.75, fontSize: 38, bold: true, color: "FF8A8D", valign: "middle" });
  T(s, "du phishing raté avec 0,5\n(mode URL + capture)", { x: 10.35, y: 2.55, w: 2.3, h: 0.7, fontSize: 13, color: H.white, valign: "middle" });
  T(s, "14 %", { x: 8.5, y: 3.3, w: 1.9, h: 0.75, fontSize: 38, bold: true, color: "7FE0C9", valign: "middle" });
  T(s, "seulement avec le seuil\nadapté + les règles", { x: 10.35, y: 3.35, w: 2.3, h: 0.7, fontSize: 13, color: H.white, valign: "middle" });
  T(s, "Deux règles de sécurité après la fusion", { x: 0.6, y: 4.6, w: 10, h: 0.4, fontSize: 17, bold: true, color: H.dark });
  const rules = [[fa.FaShieldAlt, H.blue, "Réputation de l'URL", "Site connu (google.com…) : score plafonné. Faux domaine de marque, IP, « @ » : score relevé."],
    [fa.FaRulerHorizontal, H.gold, "Texte trop court", "Moins de 1 000 caractères = peu de mots : on fait moins confiance au texte."]];
  for (let i = 0; i < 2; i++) {
    const x = 0.6 + i * 6.15;
    card(s, x, 5.1, 5.98, 1.65);
    await icon(s, rules[i][0], x + 0.22, 5.3, 0.62, rules[i][1]);
    T(s, rules[i][2], { x: x + 1.05, y: 5.27, w: 4.75, h: 0.4, fontSize: 16, bold: true });
    T(s, rules[i][3], { x: x + 1.05, y: 5.7, w: 4.75, h: 0.95, fontSize: 14, color: H.muted });
  }

  // ---------- 4.6 Exemple réel : le faux ChatGPT ----------
  s = pres.addSlide();
  const sc4 = [["URL domaine", "78 %", M.url], ["Capture", "76 %", M.img], ["URL lexicale", "5 %", M.lex], ["Texte", "94 %", M.txt]];
  T(s, "Scores des 4 modèles", { x: 0.6, y: 1.95, w: 4, h: 0.4, fontSize: 17, bold: true, color: H.dark });
  for (let i = 0; i < 4; i++) {
    const y = 2.45 + i * 0.98;
    card(s, 0.6, y, 3.4, 0.82);
    await icon(s, models[i][1], 0.75, y + 0.16, 0.5, sc4[i][2]);
    T(s, sc4[i][0], { x: 1.38, y, w: 1.5, h: 0.82, fontSize: 15, bold: true, valign: "middle" });
    T(s, sc4[i][1], { x: 2.8, y, w: 1.05, h: 0.82, fontSize: 22, bold: true, color: sc4[i][2], valign: "middle", align: "right" });
  }
  const st = [["1 · Branche Zenodo", "0,45 × 0,78 + 0,55 × 0,76 = 0,77", "URL domaine et capture", H.blue],
    ["2 · Branche Phish360", "0,08 × 0,05 + 0,92 × 0,94 = 0,87", "texte court (528 caractères) : b passe de 0,05 à 0,08", H.teal],
    ["3 · Score final", "0,50 × 0,77 + 0,50 × 0,87 = 0,82", "moyenne des deux branches", H.sky]];
  for (let i = 0; i < 3; i++) {
    const y = 1.95 + i * 1.2;
    card(s, 4.5, y, 8.23, 1.05);
    T(s, st[i][0], { x: 4.75, y: y + 0.1, w: 3.5, h: 0.38, fontSize: 15, bold: true, color: st[i][3] });
    T(s, st[i][1], { x: 4.75, y: y + 0.48, w: 4.6, h: 0.45, fontSize: 20, bold: true, fontFace: "Cambria Math" });
    T(s, st[i][2], { x: 9.4, y: y + 0.1, w: 3.15, h: 0.85, fontSize: 13, color: H.muted, valign: "middle" });
  }
  R(s, { x: 4.5, y: 5.65, w: 8.23, h: 0.95, fill: { color: H.red }, line: { color: H.red } });
  T(s, "0,82  ≥  seuil 0,36   →   Phishing", { x: 4.5, y: 5.65, w: 8.23, h: 0.95, fontSize: 26, bold: true, color: H.white, align: "center", valign: "middle" });

  await pres.writeFile({ fileName: path.join(__dirname, "fusion_new.pptx") });
  console.log("written");
})();
