// PhishGuard AI — soutenance PFE (pptxgenjs). Run: node build_deck.js
const pptxgen = require("pptxgenjs");
const path = require("path");
const sharp = require("sharp");
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const fa = require("react-icons/fa");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const A = (...p) => path.join(__dirname, ...p);
const R = (...p) => path.join(ROOT, ...p);
const OUT = path.join(ROOT, "PhishGuard_AI_Soutenance_v2.pptx");

const THEME = {
  name: "PhishGuard",
  headFontFace: "Calibri",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "12263F", lt1: "FFFFFF", dk2: "0B4A7D", lt2: "EEF4FA",
    accent1: "2B55B0", accent2: "1B86D0", accent3: "0E9C94", accent4: "6BB043",
    accent5: "E8A322", accent6: "E5484D", hlink: "1B86D0", folHlink: "2B55B0",
  },
};
// Hex copies, for options that only take hex (charts, shadows, tables).
const H = {
  ink: "12263F", muted: "55657A", soft: "EEF4FA", line: "D3DFEA", dark: "0B4A7D", dark2: "1F3A75",
  violet: "2B55B0", coral: "1B86D0", teal: "0E9C94", mustard: "E8A322", lilac: "6BB043", red: "E5484D", white: "FFFFFF",
};
const M = { url: H.violet, img: H.coral, lex: H.teal, txt: H.mustard }; // model colours (same as the app)

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "PhishGuard AI — Soutenance PFE";
pres.author = "PhishGuard AI";
const C = pres.SchemeColor;

// ---------- layouts ----------
const BG = (f) => path.join(__dirname, "design", f);
pres.defineSlideMaster({
  title: "TITLE_DARK", background: { path: BG("bg_title.jpeg") },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.35, w: 6.6, h: 1.2, fontSize: 54, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 2.65, w: 6.4, h: 1.0, fontSize: 20, color: "E6F0FA", valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "END_DARK", background: { path: BG("bg_end.jpeg") },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.15, w: 6.4, h: 1.55, fontSize: 46, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 3.85, w: 6.4, h: 0.6, fontSize: 22, color: "E6F0FA", valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "SECTION_DARK", background: { path: BG("bg_title.jpeg") },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 1.55, w: 6.4, h: 1.3, fontSize: 38, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { path: BG("bg_content.jpeg") },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.48, w: 9.6, h: 0.68, fontSize: 30, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 1.4, w: 12.1, h: 0.4, fontSize: 16, color: "55657A", valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "PhishGuard AI · Soutenance PFE", options: { x: 0.92, y: 7.06, w: 6, h: 0.26, fontSize: 10, color: "55657A", margin: 0, valign: "middle" } } },
  ],
  slideNumber: { x: 12.2, y: 7.06, w: 0.5, h: 0.26, fontSize: 10, color: "55657A", align: "right" },
});

// ---------- helpers ----------
const iconCache = {};
async function iconData(Icon, color = "FFFFFF") {
  const key = Icon.name + color;
  if (!iconCache[key]) {
    const svg = renderToStaticMarkup(React.createElement(Icon, { size: 256, color: "#" + color }));
    const png = await sharp(Buffer.from(svg)).resize(256, 256).png().toBuffer();
    iconCache[key] = "image/png;base64," + png.toString("base64");
  }
  return iconCache[key];
}
async function icon(slide, Icon, x, y, d, circle, color = "FFFFFF") {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: circle }, line: { color: circle }, objectName: "icon-circle" });
  const p = d * 0.26;
  slide.addImage({ data: await iconData(Icon, color), x: x + p, y: y + p, w: d - 2 * p, h: d - 2 * p, objectName: "icon" });
}
async function img(slide, file, x, y, maxW, maxH, opts = {}) {
  const m = await sharp(file).metadata();
  let w = maxW, h = (maxW * m.height) / m.width;
  if (h > maxH) { h = maxH; w = (maxH * m.width) / m.height; }
  const ox = opts.align === "left" ? x : x + (maxW - w) / 2;
  slide.addImage({ path: file, x: ox, y, w, h, altText: opts.alt || "", objectName: opts.name || "image" });
  if (opts.border) slide.addShape(pres.shapes.RECTANGLE, { x: ox, y, w, h, fill: { type: "none" }, line: { color: H.line, width: 1 } });
  return { x: ox, y, w, h };
}
const shadow = () => ({ type: "outer", color: "000000", opacity: 0.10, blur: 6, offset: 2, angle: 90 });
async function orbit(s) {
  const cx = 10.35, cy = 3.6;
  for (const [r, c] of [[2.05, "A9D6E5"], [1.45, "7CC6C0"]]) s.addShape(pres.shapes.OVAL, { x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, fill: { type: "none" }, line: { color: c, width: 1.25 }, objectName: "orbit" });
  s.addShape(pres.shapes.OVAL, { x: cx - 0.95, y: cy - 0.95, w: 1.9, h: 1.9, fill: { color: "FFFFFF" }, line: { color: "1B86D0", width: 3 }, shadow: { type: "outer", color: "0B4A7D", opacity: 0.2, blur: 10, offset: 3, angle: 90 }, objectName: "shield-circle" });
  s.addImage({ data: await iconData(fa.FaShieldAlt, "0B4A7D"), x: cx - 0.55, y: cy - 0.6, w: 1.1, h: 1.2, objectName: "shield" });
  const sat = [[fa.FaLink, "2B55B0", -40], [fa.FaImage, "1B86D0", 25], [fa.FaFileAlt, "6BB043", 100], [fa.FaBrain, "0E9C94", 165]];
  for (const [I, c, deg] of sat) {
    const r = 2.05, t = (deg * Math.PI) / 180, x = cx + r * Math.cos(t) - 0.36, y = cy + r * Math.sin(t) - 0.36;
    s.addShape(pres.shapes.OVAL, { x, y, w: 0.72, h: 0.72, fill: { color: "FFFFFF" }, line: { color: c, width: 2 }, objectName: "satellite" });
    s.addImage({ data: await iconData(I, c), x: x + 0.17, y: y + 0.17, w: 0.38, h: 0.38, objectName: "satellite-icon" });
  }
}
function card(slide, x, y, w, h, fill = H.white, name = "card") {
  const light = fill === H.white || fill === H.soft;
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, fill: { color: fill }, line: { color: light ? H.line : fill, width: 1 }, shadow: light ? { type: "outer", color: "0B4A7D", opacity: 0.08, blur: 6, offset: 2, angle: 90 } : undefined, objectName: name });
}
function text(slide, t, o) { slide.addText(t, Object.assign({ isTextBox: true, margin: 0, fontSize: 14, color: H.ink, valign: "top" }, o)); }
function stat(slide, x, y, w, value, label, color) {
  text(slide, value, { x, y, w, h: 0.62, fontSize: 34, bold: true, color, valign: "bottom" });
  text(slide, label, { x, y: y + 0.66, w, h: 0.5, fontSize: 12, color: H.muted });
}
function line(slide, x1, y1, x2, y2, color = "8FB0D3", width = 1.5, arrow = true) {
  slide.addShape(pres.shapes.LINE, {
    x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.max(Math.abs(x2 - x1), 0.001), h: Math.max(Math.abs(y2 - y1), 0.001),
    flipV: (y2 < y1) !== (x2 < x1), line: { color, width, endArrowType: arrow ? "triangle" : undefined }, objectName: "connector",
  });
}
const PART_NO = { "Introduction": 1, "Données": 2, "Modèles": 3, "Fusion": 4, "Déploiement": 5, "Démonstration": 6, "Conclusion": 6 };
const PART_NAME = { 1: "Introduction", 2: "Données et partitionnement", 3: "Modèles par modalité", 4: "Fusion multimodale", 5: "Déploiement", 6: "Démonstration et conclusion" };
const PART_DESC = { 1: "Contexte, problème, solution, architecture", 2: "Zenodo, Phish360, split par domaine, Spark", 3: "URL, capture, texte : chaque choix comparé", 4: "Stratégie, rôle et choix de a, b, α, seuils", 5: "Docker, FastAPI, interface explicable", 6: "Cas ChatGPT, vidéo, perspectives" };
// Every numbered slide title, part by part: content() checks its title against this list.
const TOC = {
  1: ["Le phishing, une menace qui évolue", "Problématique", "Solution proposée : PhishGuard AI", "Architecture globale"],
  2: ["Deux jeux de données complémentaires", "Découpage train / validation / test", "Préparation des données avec Spark"],
  3: ["URL (Zenodo) : pourquoi le GBT", "URL (Phish360) : même choix, autre jeu", "Capture : pourquoi MobileNetV3-Small", "Texte : TF-IDF + régression logistique", "Synthèse des quatre modèles"],
  4: ["Quelle stratégie de fusion ?", "Fusion tardive hiérarchique", "Rôle de a, b et α", "Choix de a, b et α en validation", "Un seuil par mode d'analyse", "Deux garde-fous après la fusion"],
  5: ["Architecture logicielle", "Interface : une explication transparente"],
  6: ["Cas 1 · chatgpt.com, page légitime", "Cas 2 · faux ChatGPT, page de phishing", "Même marque, deux verdicts opposés", "Démonstration vidéo", "Conclusion, limites et perspectives"],
};
const COUNT = {};
const PART_ICON = () => ({ 1: fa.FaBullseye, 2: fa.FaDatabase, 3: fa.FaBrain, 4: fa.FaProjectDiagram, 5: fa.FaServer, 6: fa.FaPlayCircle });
const PART_NOTE = {
  1: "Première partie : le contexte, le problème posé, la solution que nous proposons et son architecture.",
  2: "Deuxième partie : les données. Quels jeux nous utilisons, comment nous les découpons et comment nous les préparons avec Spark.",
  3: "Troisième partie : les modèles. Pour chaque modalité, nous comparons plusieurs candidats et justifions le choix retenu.",
  4: "Quatrième partie : la fusion. Pourquoi une fusion tardive, ce que représentent a, b et alpha, comment ils sont choisis, puis les seuils.",
  5: "Cinquième partie : le déploiement de l'application.",
  6: "Dernière partie : la démonstration sur une vraie page et sur son clone de phishing, puis la conclusion.",
};
async function divider(n, section) {
  const s = pres.addSlide({ masterName: "SECTION_DARK", sectionTitle: section });
  s.addText(PART_NAME[n], { placeholder: "title" });
  text(s, `PARTIE 0${n}`, { x: 0.8, y: 1.05, w: 5, h: 0.4, fontSize: 16, bold: true, color: "9BE3D8", charSpacing: 3 });
  TOC[n].forEach((t, k) => text(s, [{ text: `${n}.${k + 1}`, options: { bold: true, color: "9BE3D8" } }, { text: "    " + t, options: { color: "FFFFFF" } }],
    { x: 0.8, y: 3.15 + k * 0.5, w: 6.3, h: 0.42, fontSize: 16, valign: "middle" }));
  const cx = 10.35, cy = 3.6;
  for (const [r, c] of [[2.05, "A9D6E5"], [1.5, "7CC6C0"]]) s.addShape(pres.shapes.OVAL, { x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, fill: { type: "none" }, line: { color: c, width: 1.25 }, objectName: "orbit" });
  s.addShape(pres.shapes.OVAL, { x: cx - 1.05, y: cy - 1.05, w: 2.1, h: 2.1, fill: { color: "FFFFFF" }, line: { color: "1B86D0", width: 3 }, shadow: { type: "outer", color: "0B4A7D", opacity: 0.2, blur: 10, offset: 3, angle: 90 }, objectName: "part-circle" });
  text(s, `0${n}`, { x: cx - 1.05, y: cy - 0.75, w: 2.1, h: 0.7, fontSize: 40, bold: true, color: "0B4A7D", align: "center", valign: "middle" });
  s.addImage({ data: await iconData(PART_ICON()[n], "0E9C94"), x: cx - 0.3, y: cy + 0.05, w: 0.6, h: 0.6, objectName: "part-icon" });
  s.addNotes(PART_NOTE[n]);
}
function names(s) {
  text(s, [{ text: "Réalisé par : ", options: { bold: true, color: "FFFFFF" } }, { text: "Ines Dabbebi · Syrine Hamdouni", options: { color: "D6E6F5" } }], { x: 0.8, y: 5.25, w: 6.6, h: 0.34, fontSize: 13 });
  text(s, [{ text: "Encadré par : ", options: { bold: true, color: "FFFFFF" } }, { text: "Sawsen Jalel · Med Nadjib Mehdi Ben Daoud", options: { color: "D6E6F5" } }], { x: 0.8, y: 5.62, w: 6.6, h: 0.34, fontSize: 13 });
}
let SHIELD;
// Content was laid out for a body area of y 1.6 to 6.9; the original design's
// header band is taller, so the body is mapped to y 1.9 to 6.9.
const Y0 = 1.6, Y1 = 6.9, N0 = 1.9, K = (6.9 - 1.9) / (Y1 - Y0);
function remap(o) {
  if (!o || o.placeholder || typeof o.y !== "number" || o.y < Y0 - 0.05) return o;
  o.y = N0 + (o.y - Y0) * K;
  if (typeof o.h === "number") o.h = o.h * K;
  return o;
}
function content(title, kicker, section, plain = false) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  const n = plain ? 0 : PART_NO[section];
  if (!plain) {
    COUNT[n] = (COUNT[n] || 0) + 1;
    if (TOC[n][COUNT[n] - 1] !== title) throw new Error(`TOC mismatch: ${n}.${COUNT[n]} "${title}"`);
  }
  s.addText(plain ? title : [{ text: `${n}.${COUNT[n]}   `, options: { color: "9BE3D8" } }, { text: title }], { placeholder: "title" });
  if (kicker) s.addText(kicker, { placeholder: "body" });
  s.addText(plain ? "PhishGuard AI" : `Partie ${n} · ${PART_NAME[n]}`, { x: 0.6, y: 0.16, w: 8, h: 0.3, fontSize: 11, bold: true, color: "FFFFFF", margin: 0, isTextBox: true });
  if (!plain) s.addText(`${n} / 6`, { x: 10.35, y: 0.33, w: 0.55, h: 0.26, fontSize: 11, bold: true, color: "0B4A7D", margin: 0, isTextBox: true, align: "right" });
  for (let i = 1; i <= (plain ? 0 : 6); i++) {
    const w = i === n ? 0.3 : 0.2, x = 11.0 + (i - 1) * 0.27 + (i > n ? 0.1 : 0);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 0.39, w, h: 0.12, rectRadius: 0.06, fill: { color: i === n ? "0B4A7D" : i < n ? "7FB0DC" : "D3DFEA" }, line: { color: i === n ? "0B4A7D" : i < n ? "7FB0DC" : "D3DFEA" }, objectName: "progress" });
  }
  s.addImage({ data: SHIELD, x: 0.6, y: 7.06, w: 0.24, h: 0.26, objectName: "footer-shield" });
  for (const m of ["addText", "addShape", "addChart", "addImage", "addTable"]) {
    const orig = s[m].bind(s);
    s[m] = (a, b, c) => {
      if (m === "addShape") return orig(a, remap(b));
      if (m === "addChart") return orig(a, b, remap(c));
      if (m === "addTable") return orig(a, remap(b));
      if (m === "addImage") return orig(remap(a));
      return orig(a, remap(b));
    };
  }
  return s;
}
function table(slide, rows, o) {
  const head = rows[0].map((h) => ({ text: h, options: { bold: true, color: H.white, fill: { color: o.head || H.dark2 } } }));
  const body = rows.slice(1).map((r, i) => r.map((c) => (typeof c === "object" && c !== null && c.text !== undefined ? c :
    { text: String(c), options: { fill: { color: i % 2 ? H.white : H.soft } } })));
  slide.addTable([head, ...body], Object.assign({ fontSize: 13, color: H.ink, border: { type: "solid", color: H.line, pt: 0.75 }, valign: "middle", margin: [0.04, 0.08, 0.04, 0.08], fontFace: "Calibri" }, o));
}
const hi = (t, color = H.teal) => ({ text: t, options: { bold: true, color, fill: { color: "EEFAF6" } } });
const chartBase = (o) => Object.assign({
  catAxisLabelColor: H.muted, valAxisLabelColor: H.muted, catAxisLabelFontSize: 12, valAxisLabelFontSize: 11,
  catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", titleFontFace: "+mn-lt", legendFontFace: "+mn-lt",
  valGridLine: { color: "E3EBF3", size: 0.5 }, catGridLine: { style: "none" },
  showValue: true, dataLabelFontSize: 11, dataLabelColor: H.ink, showLegend: false,
  titleFontSize: 14, titleColor: H.ink,
}, o);
const pct = (v, d = 1) => (v * 100).toFixed(d).replace(".", ",") + " %";

(async () => {
  SHIELD = await iconData(fa.FaShieldAlt, "0E9C94");
  // =========================================================== 1. Title
  pres.addSection({ title: "Introduction" });
  let s = pres.addSlide({ masterName: "TITLE_DARK", sectionTitle: "Introduction" });
  s.addText("PhishGuard AI", { placeholder: "title" });
  s.addText("Détection multimodale du phishing : URL, capture d'écran et contenu, par fusion tardive hiérarchique", { placeholder: "body" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.8, y: 0.6, w: 3.9, h: 0.46, rectRadius: 0.23, fill: { color: "FFFFFF", transparency: 88 }, line: { color: "FFFFFF", width: 1 }, objectName: "pill" });
  text(s, "Soutenance de projet de fin d'études", { x: 0.8, y: 0.6, w: 3.9, h: 0.46, fontSize: 13, bold: true, color: H.white, align: "center", valign: "middle" });
  const tags = ["Machine Learning", "Deep Learning", "Apache Spark"];
  for (let i = 0; i < 3; i++) {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.8 + i * 2.05, y: 3.95, w: 1.85, h: 0.46, rectRadius: 0.23, fill: { color: "FFFFFF", transparency: 88 }, line: { color: "FFFFFF", width: 1 }, objectName: "tag" });
    text(s, tags[i], { x: 0.8 + i * 2.05, y: 3.95, w: 1.85, h: 0.46, fontSize: 12, bold: true, color: H.white, align: "center", valign: "middle" });
  }
  text(s, "Présentation du projet — 2026", { x: 0.8, y: 4.85, w: 6, h: 0.35, fontSize: 15, bold: true, color: H.white });
  names(s);
  await orbit(s);
  s.addNotes("Bonjour. Nous présentons PhishGuard AI, un système qui détecte les sites de phishing en combinant trois sources d'information : l'URL, la capture d'écran de la page et son contenu texte. Quatre modèles spécialisés analysent ces entrées, puis une fusion tardive hiérarchique combine leurs scores. Chaque choix de la présentation est justifié par une comparaison chiffrée.");

  // =========================================================== 2. Plan
  s = content("Plan de la présentation", "Six parties, du problème à la démonstration : chaque choix est justifié par une comparaison", "Introduction", true);
  const plan = [1, 2, 3, 4, 5, 6].map((n) => [PART_NAME[n], PART_DESC[n]]);
  const pc = [H.violet, H.coral, H.teal, H.mustard, H.lilac, H.red];
  for (let i = 0; i < 6; i++) {
    const x = 0.6 + (i % 3) * 4.1, y = 1.85 + Math.floor(i / 3) * 2.45;
    card(s, x, y, 3.8, 2.1);
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: y + 0.3, w: 0.65, h: 0.65, fill: { color: pc[i] }, line: { color: pc[i] }, objectName: "num" });
    text(s, String(i + 1), { x: x + 0.3, y: y + 0.3, w: 0.65, h: 0.65, fontSize: 20, bold: true, color: H.white, align: "center", valign: "middle" });
    text(s, `${TOC[i + 1].length} diapositives`, { x: x + 1.15, y: y + 0.3, w: 2.4, h: 0.65, fontSize: 12, color: H.muted, valign: "middle" });
    text(s, plan[i][0], { x: x + 0.3, y: y + 1.1, w: 3.3, h: 0.45, fontSize: 18, bold: true });
    text(s, plan[i][1], { x: x + 0.3, y: y + 1.5, w: 3.3, h: 0.45, fontSize: 13, color: H.muted });
  }
  s.addNotes("La présentation suit six parties. D'abord l'introduction : contexte, problème, solution proposée et architecture. Ensuite les données et la façon de les découper. Puis les modèles, modalité par modalité, chaque fois comparés à d'autres candidats. Ensuite la fusion : stratégie, coefficients a, b, alpha et seuils. Enfin le déploiement, la démonstration sur ChatGPT et la conclusion.");

  await divider(1, "Introduction");

  // =========================================================== 1.1 Context
  s = content("Le phishing, une menace qui évolue", "Les attaquants imitent des services connus et changent sans cesse de domaine", "Introduction");
  card(s, 0.6, 1.75, 5.9, 1.45, H.soft, "definition");
  text(s, "Le phishing imite un service légitime (banque, messagerie, outil d'IA) pour pousser l'utilisateur à saisir ses identifiants ou ses données.", { x: 0.85, y: 1.9, w: 5.45, h: 1.15, fontSize: 15, valign: "middle" });
  const flow = [[fa.FaEnvelope, "Lien ou message piégé"], [fa.FaGlobe, "Faux site imitant un service"], [fa.FaKey, "Identifiants récupérés"]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 2.05;
    card(s, x, 3.5, 1.8, 1.9);
    await icon(s, flow[i][0], x + 0.55, 3.7, 0.7, [H.violet, H.coral, H.red][i]);
    text(s, flow[i][1], { x: x + 0.1, y: 4.5, w: 1.6, h: 0.75, fontSize: 13, bold: true, align: "center" });
    if (i < 2) line(s, x + 1.8, 4.45, x + 2.05, 4.45, "8FB0D3", 1.25);
  }
  text(s, "Déroulement typique d'une attaque", { x: 0.6, y: 5.55, w: 5.9, h: 0.35, fontSize: 12, color: H.muted, italic: true });
  text(s, "Principaux risques", { x: 6.9, y: 1.75, w: 5, h: 0.35, fontSize: 15, bold: true, color: H.violet });
  const risks = [[fa.FaUserSecret, "Vol d'identifiants"], [fa.FaUserLock, "Comptes compromis"], [fa.FaMoneyBillWave, "Fraude financière"], [fa.FaDatabase, "Fuite de données sensibles"]];
  for (let i = 0; i < 4; i++) {
    const x = 6.9 + (i % 2) * 2.95, y = 2.2 + Math.floor(i / 2) * 2.0;
    card(s, x, y, 2.8, 1.8);
    await icon(s, risks[i][0], x + 0.25, y + 0.25, 0.62, [H.violet, H.coral, H.teal, H.mustard][i]);
    text(s, risks[i][1], { x: x + 0.25, y: y + 1.0, w: 2.4, h: 0.65, fontSize: 15, bold: true });
  }
  s.addNotes("Le phishing est une attaque qui imite un service légitime, par exemple une banque, une messagerie ou un outil d'intelligence artificielle, pour amener l'utilisateur à saisir ses identifiants. Le scénario est presque toujours le même : un lien piégé, un faux site visuellement identique, puis la récupération des identifiants. Les conséquences sont le vol de comptes, la fraude financière et la fuite de données. La difficulté vient du fait que les attaquants changent sans cesse de domaine et copient fidèlement l'apparence des vrais sites.");

  // =========================================================== 3. Problem
  s = content("Problématique", "Chaque méthode classique ne voit qu'une partie de la page piégée", "Introduction");
  const lim = [[fa.FaBan, "Listes noires", "Ne connaissent pas les nouvelles URL", H.red], [fa.FaLink, "URL seule", "Ignore l'apparence de la page", H.violet], [fa.FaImage, "Image seule", "Ne lit ni l'URL ni le texte", H.coral], [fa.FaFileAlt, "Texte seul", "Ne voit pas le domaine réel", H.mustard]];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.08;
    card(s, x, 1.85, 2.85, 2.45);
    await icon(s, lim[i][0], x + 0.3, 2.1, 0.75, lim[i][3]);
    text(s, lim[i][1], { x: x + 0.3, y: 3.0, w: 2.4, h: 0.45, fontSize: 18, bold: true });
    text(s, lim[i][2], { x: x + 0.3, y: 3.45, w: 2.4, h: 0.7, fontSize: 14, color: H.muted });
  }
  card(s, 0.6, 4.65, 12.1, 1.95, H.dark, "question");
  await icon(s, fa.FaQuestion, 0.95, 5.2, 0.85, H.violet);
  text(s, "Problématique", { x: 2.05, y: 4.9, w: 10, h: 0.4, fontSize: 14, bold: true, color: "9BE3D8" });
  text(s, "Comment combiner l'URL, la capture et le contenu d'une page pour détecter le phishing, même quand une des trois sources manque ?", { x: 2.05, y: 5.3, w: 10.3, h: 1.0, fontSize: 20, bold: true, color: H.white });
  s.addNotes("Le phishing imite un service légitime pour voler des identifiants ou des données bancaires. Les approches classiques ont chacune un angle mort : les listes noires ne connaissent pas les nouvelles URL, l'URL seule ignore l'apparence, l'image seule ne lit pas l'URL, et le texte seul ne voit pas le vrai domaine. D'où la problématique : combiner les trois sources, en restant utilisable quand l'une d'elles manque, ce qui est le cas le plus fréquent en pratique.");

  // =========================================================== 1.3 Solution
  s = content("Solution proposée : PhishGuard AI", "Analyser chaque source avec un modèle spécialisé, puis combiner leurs avis", "Introduction");
  const ins = [["URL", fa.FaLink, H.violet], ["Capture d'écran", fa.FaImage, H.coral], ["Texte de la page", fa.FaFileAlt, H.mustard]];
  for (let i = 0; i < 3; i++) {
    const y = 1.75 + i * 0.72;
    card(s, 0.6, y, 2.55, 0.6);
    await icon(s, ins[i][1], 0.72, y + 0.09, 0.42, ins[i][2]);
    text(s, ins[i][0], { x: 1.25, y, w: 1.85, h: 0.6, fontSize: 14, bold: true, valign: "middle" });
    line(s, 3.15, y + 0.3, 3.55, 2.7, "8FB0D3", 1.25);
  }
  card(s, 3.55, 1.85, 3.0, 1.7);
  await icon(s, fa.FaBrain, 3.8, 2.05, 0.6, H.teal);
  text(s, "4 modèles spécialisés", { x: 4.55, y: 2.05, w: 1.95, h: 0.6, fontSize: 15, bold: true, valign: "middle" });
  text(s, "2 pour l'URL, 1 pour la capture, 1 pour le texte", { x: 3.8, y: 2.75, w: 2.6, h: 0.65, fontSize: 12, color: H.muted });
  line(s, 6.55, 2.7, 6.9, 2.7, "8FB0D3", 1.25);
  card(s, 6.9, 1.85, 3.0, 1.7, H.dark, "fusion");
  await icon(s, fa.FaProjectDiagram, 7.15, 2.05, 0.6, H.violet);
  text(s, "Fusion tardive hiérarchique", { x: 7.9, y: 2.0, w: 1.95, h: 0.7, fontSize: 14, bold: true, color: H.white, valign: "middle" });
  text(s, "S'adapte aux sources disponibles", { x: 7.15, y: 2.75, w: 2.6, h: 0.65, fontSize: 12, color: "D6E6F5" });
  line(s, 9.9, 2.4, 10.25, 2.1, "8FB0D3", 1.25); line(s, 9.9, 3.0, 10.25, 3.2, "8FB0D3", 1.25);
  const outs = [["Légitime", fa.FaCheckCircle, H.teal, 1.75], ["Phishing", fa.FaTimesCircle, H.red, 2.85]];
  for (const [t, I, c, y] of outs) {
    card(s, 10.25, y, 2.45, 0.75);
    await icon(s, I, 10.4, y + 0.13, 0.5, c);
    text(s, t, { x: 11.0, y, w: 1.6, h: 0.75, fontSize: 15, bold: true, color: c, valign: "middle" });
  }
  text(s, "+ explication du verdict", { x: 10.25, y: 3.7, w: 2.45, h: 0.3, fontSize: 12, color: H.muted, italic: true });
  const goals = [[fa.FaCogs, "Concevoir", "4 modèles, chacun comparé à d'autres candidats", H.violet], [fa.FaLayerGroup, "Fusionner", "Combiner les scores selon les sources présentes", H.teal], [fa.FaBalanceScale, "Évaluer", "Split par domaine, choix en validation, test unique", H.coral], [fa.FaDesktop, "Déployer", "API FastAPI et interface explicable, dans Docker", H.lilac]];
  for (let i = 0; i < 4; i++) {
    const x = 0.6 + i * 3.08;
    card(s, x, 4.3, 2.85, 2.35);
    await icon(s, goals[i][0], x + 0.25, 4.5, 0.62, goals[i][3]);
    text(s, goals[i][1], { x: x + 0.25, y: 5.25, w: 2.4, h: 0.42, fontSize: 16, bold: true, color: goals[i][3] });
    text(s, goals[i][2], { x: x + 0.25, y: 5.68, w: 2.4, h: 0.85, fontSize: 13, color: H.muted });
  }
  s.addNotes("Notre solution, PhishGuard AI, analyse les trois sources d'une page : l'URL, la capture d'écran et le texte. Chaque source est analysée par un modèle spécialisé : deux modèles pour l'URL, un réseau de neurones pour la capture et un modèle de texte. Une fusion tardive hiérarchique combine ensuite leurs scores et s'adapte aux sources disponibles. Le résultat est un verdict, légitime ou phishing, accompagné d'une explication. Le projet a quatre objectifs : concevoir les modèles en les comparant à d'autres candidats, les fusionner, les évaluer sans fuite de données, et déployer l'ensemble dans une application.");

  // =========================================================== 4. Architecture
  s = content("Architecture globale", "Trois entrées, quatre modèles, deux branches, une fusion finale", "Introduction");
  const inX = 0.6, mX = 3.25, bX = 7.05, fX = 9.85;
  const inputs = [["URL", fa.FaLink, H.violet, 2.55], ["Capture", fa.FaImage, H.coral, 3.95], ["Texte", fa.FaFileAlt, H.mustard, 5.35]];
  text(s, "ENTRÉES", { x: inX, y: 1.6, w: 2, h: 0.3, fontSize: 11, bold: true, color: H.muted, charSpacing: 1 });
  text(s, "MODÈLES", { x: mX, y: 1.6, w: 3, h: 0.3, fontSize: 11, bold: true, color: H.muted, charSpacing: 1 });
  text(s, "BRANCHES", { x: bX, y: 1.6, w: 2, h: 0.3, fontSize: 11, bold: true, color: H.muted, charSpacing: 1 });
  text(s, "DÉCISION", { x: fX, y: 1.6, w: 2, h: 0.3, fontSize: 11, bold: true, color: H.muted, charSpacing: 1 });
  for (const [t, I, c, y] of inputs) {
    card(s, inX, y, 1.95, 0.8);
    await icon(s, I, inX + 0.15, y + 0.13, 0.54, c);
    text(s, t, { x: inX + 0.8, y, w: 1.1, h: 0.8, fontSize: 15, bold: true, valign: "middle" });
  }
  const mods = [["GBT · URL domaine", "Zenodo · Spark MLlib", M.url, 2.0], ["MobileNetV3-Small", "Zenodo · PyTorch", M.img, 3.05], ["GBT · URL lexicale", "Phish360 · Spark MLlib", M.lex, 4.35], ["TF-IDF + Régression", "Phish360 · Spark MLlib", M.txt, 5.4]];
  for (const [t, sub, c, y] of mods) {
    card(s, mX, y, 3.0, 0.85, H.white, "model");
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: mX, y, w: 3.0, h: 0.85, rectRadius: 0.12, fill: { type: "none" }, line: { color: c, width: 1.5 }, objectName: "model-border" });
    text(s, t, { x: mX + 0.2, y: y + 0.1, w: 2.7, h: 0.35, fontSize: 14, bold: true });
    text(s, sub, { x: mX + 0.2, y: y + 0.45, w: 2.7, h: 0.3, fontSize: 11, color: H.muted });
  }
  line(s, inX + 1.95, 2.95, mX, 2.42); line(s, inX + 1.95, 2.95, mX, 4.77); line(s, inX + 1.95, 4.35, mX, 3.47); line(s, inX + 1.95, 5.75, mX, 5.82);
  const br = [["Branche Zenodo", "a = 0,45", 2.55], ["Branche Phish360", "b = 0,05", 4.9]];
  for (const [t, w, y] of br) {
    card(s, bX, y, 2.25, 0.95, H.soft);
    text(s, t, { x: bX + 0.2, y: y + 0.12, w: 2, h: 0.35, fontSize: 14, bold: true });
    text(s, w, { x: bX + 0.2, y: y + 0.5, w: 2, h: 0.32, fontSize: 13, color: H.violet, bold: true });
  }
  line(s, mX + 3, 2.42, bX, 2.9); line(s, mX + 3, 3.47, bX, 3.15); line(s, mX + 3, 4.77, bX, 5.25); line(s, mX + 3, 5.82, bX, 5.55);
  card(s, fX, 3.2, 2.85, 1.85, H.dark, "fusion");
  text(s, "Fusion finale", { x: fX + 0.25, y: 3.35, w: 2.4, h: 0.4, fontSize: 16, bold: true, color: H.white });
  text(s, "α = 0,50", { x: fX + 0.25, y: 3.78, w: 2.4, h: 0.35, fontSize: 14, bold: true, color: "9BE3D8" });
  text(s, "+ couche de réputation\nseuil selon le mode", { x: fX + 0.25, y: 4.18, w: 2.5, h: 0.7, fontSize: 12, color: "D6E6F5" });
  line(s, bX + 2.25, 3.02, fX, 3.8); line(s, bX + 2.25, 5.37, fX, 4.5);
  text(s, "Une modalité absente est exclue du calcul et ses poids sont renormalisés : elle n'est jamais remplacée par zéro.", { x: 0.6, y: 6.45, w: 12.1, h: 0.4, fontSize: 13, italic: true, color: H.muted });
  s.addNotes("L'URL alimente deux modèles, un par jeu de données : un GBT sur le domaine, entraîné sur Zenodo, et un GBT lexical entraîné sur Phish360. La capture est analysée par MobileNetV3, le texte par TF-IDF et régression logistique. La branche Zenodo combine URL et image avec le poids a, la branche Phish360 combine URL et texte avec le poids b, puis la fusion finale applique alpha. Une couche de réputation et un seuil propre à chaque mode d'analyse donnent la décision. Si une modalité manque, elle est exclue et les poids restants sont renormalisés.");

  // =========================================================== 5. Datasets
  pres.addSection({ title: "Données" });
  await divider(2, "Données");
  s = content("Deux jeux de données complémentaires", "Aucun jeu ne contient à la fois l'URL, la capture et le texte d'une même page", "Données");
  card(s, 0.6, 1.75, 5.95, 4.9);
  await icon(s, fa.FaDatabase, 0.85, 1.95, 0.6, H.violet);
  text(s, "Zenodo", { x: 1.6, y: 1.95, w: 3, h: 0.6, fontSize: 20, bold: true, valign: "middle" });
  text(s, "URL + captures d'écran", { x: 3.6, y: 1.95, w: 2.8, h: 0.6, fontSize: 13, color: H.muted, valign: "middle", align: "right" });
  s.addChart(pres.charts.BAR, [{ name: "Zenodo", labels: ["Légitimes", "Phishing"], values: [28359, 31641] }],
    chartBase({ x: 0.8, y: 2.7, w: 5.55, h: 2.6, barDir: "bar", chartColors: [H.teal, H.red], dataLabelFormatCode: "# ##0", valAxisHidden: true, valAxisMaxVal: 38000, valAxisMinVal: 0, valGridLine: { style: "none" } }));
  stat(s, 0.95, 5.35, 2.6, "60 000", "URL", H.violet);
  stat(s, 3.6, 5.35, 2.8, "12 932", "paires URL + capture", H.violet);
  card(s, 6.75, 1.75, 5.95, 4.9);
  await icon(s, fa.FaDatabase, 7.0, 1.95, 0.6, H.mustard);
  text(s, "Phish360", { x: 7.75, y: 1.95, w: 3, h: 0.6, fontSize: 20, bold: true, valign: "middle" });
  text(s, "URL + texte de la page", { x: 9.75, y: 1.95, w: 2.8, h: 0.6, fontSize: 13, color: H.muted, valign: "middle", align: "right" });
  s.addChart(pres.charts.BAR, [{ name: "Phish360", labels: ["Légitimes", "Phishing"], values: [6416, 4332] }],
    chartBase({ x: 6.95, y: 2.7, w: 5.55, h: 2.6, barDir: "bar", chartColors: [H.teal, H.red], dataLabelFormatCode: "# ##0", valAxisHidden: true, valAxisMaxVal: 7800, valAxisMinVal: 0, valGridLine: { style: "none" } }));
  stat(s, 7.1, 5.35, 2.6, "10 748", "pages", H.mustard);
  stat(s, 9.75, 5.35, 2.8, "4,8 %", "textes en français (train)", H.mustard);
  s.addNotes("Zenodo fournit 60 000 URL, presque équilibrées, et environ 13 000 paires URL plus capture d'écran : c'est la source de la branche visuelle. Phish360 fournit 10 748 pages avec l'URL et le texte de la page, 60 % légitimes : c'est la source de la branche texte. Aucun jeu ne contient les trois modalités d'une même page. C'est pour cela que nous entraînons des modèles séparés et que nous les combinons ensuite, par fusion tardive. Point important pour plus tard : Phish360 est presque entièrement en anglais.");

  // =========================================================== 6. Split
  s = content("Découpage train / validation / test", "Split par domaine : trois rôles distincts, jamais le même site dans deux partitions", "Données");
  const roles = [["Train · 70 %", "Apprendre les paramètres des modèles", H.violet], ["Validation · 10 %", "Choisir le modèle, les poids a, b, α et les seuils", H.mustard], ["Test · 20 %", "Mesurer une seule fois, à la fin", H.teal]];
  for (let i = 0; i < 3; i++) {
    const y = 1.8 + i * 1.08;
    card(s, 0.6, y, 5.3, 0.9);
    s.addShape(pres.shapes.OVAL, { x: 0.8, y: y + 0.22, w: 0.46, h: 0.46, fill: { color: roles[i][2] }, line: { color: roles[i][2] }, objectName: "dot" });
    text(s, roles[i][0], { x: 1.45, y: y + 0.08, w: 4.3, h: 0.38, fontSize: 16, bold: true });
    text(s, roles[i][1], { x: 1.45, y: y + 0.46, w: 4.3, h: 0.36, fontSize: 13, color: H.muted });
  }
  card(s, 0.6, 5.12, 5.3, 1.55, H.dark, "why-domain");
  text(s, "Pourquoi par domaine ?", { x: 0.85, y: 5.25, w: 4.9, h: 0.38, fontSize: 15, bold: true, color: "9BE3D8" });
  text(s, "Un split ligne par ligne met des pages du même site dans train et test : le modèle reconnaît le site au lieu d'apprendre le phishing. Les scores sont alors gonflés.", { x: 0.85, y: 5.63, w: 4.85, h: 0.95, fontSize: 12.5, color: H.white });
  table(s, [["Effectifs réels", "Train", "Val.", "Test"], ["Zenodo URL", "37 429", "7 191", "15 380"], ["Paires URL + capture", "9 061", "1 313", "2 558"], ["Phish360", "7 793", "1 468", "1 487"]],
    { x: 6.3, y: 1.8, w: 6.4, colW: [2.8, 1.2, 1.2, 1.2], rowH: 0.45, align: "center" });
  const checks = [[fa.FaSitemap, "Hachage xxhash64 du domaine enregistrable"], [fa.FaFingerprint, "SHA-256 des images : 2 819 doublons écartés"], [fa.FaCheckCircle, "0 domaine commun entre les partitions"], [fa.FaFilter, "Prétraitement ajusté sur le train uniquement"]];
  for (let i = 0; i < 4; i++) {
    const y = 4.05 + i * 0.66;
    await icon(s, checks[i][0], 6.3, y, 0.48, H.teal);
    text(s, checks[i][1], { x: 6.95, y, w: 5.7, h: 0.48, fontSize: 14, valign: "middle" });
  }
  s.addNotes("Chaque partition a un rôle. Le train sert à apprendre. La validation sert à toutes les décisions : choix du modèle, des poids de fusion et des seuils. Le test est utilisé une seule fois, à la fin, pour une mesure honnête. Le ratio 70/10/20 garde assez de données pour apprendre, et un test assez grand (15 380 URL) pour des intervalles de confiance étroits. Nous découpons par domaine et non par ligne : sinon des pages d'un même site se retrouvent en train et en test, et le modèle reconnaît le site au lieu d'apprendre le phishing. Les effectifs réels s'écartent un peu de 70/10/20 parce que l'unité de découpage est le domaine. Nous avons aussi écarté 2 819 images en double grâce aux empreintes SHA-256.");

  // =========================================================== 7. Spark
  s = content("Préparation des données avec Spark", "Fonctions natives Spark SQL, points de sauvegarde Parquet entre les étapes", "Données");
  const steps = [[fa.FaFileImport, "Chargement", "CSV, images, Parquet"], [fa.FaBroom, "Nettoyage", "dropDuplicates, filtres"], [fa.FaTags, "Étiquettes", "vérification, cohérence"], [fa.FaSlidersH, "Variables", "12 lexicales, TF-IDF"], [fa.FaShieldAlt, "Anti-fuite", "doublons, domaines"], [fa.FaCut, "Split", "70 / 10 / 20 par domaine"]];
  for (let i = 0; i < 6; i++) {
    const x = 0.6 + i * 2.05;
    card(s, x, 1.9, 1.85, 2.4);
    await icon(s, steps[i][0], x + 0.55, 2.15, 0.75, [H.violet, H.coral, H.teal, H.mustard, H.lilac, H.violet][i]);
    text(s, steps[i][1], { x: x + 0.1, y: 3.05, w: 1.65, h: 0.4, fontSize: 15, bold: true, align: "center" });
    text(s, steps[i][2], { x: x + 0.1, y: 3.45, w: 1.65, h: 0.7, fontSize: 12, color: H.muted, align: "center" });
    if (i < 5) line(s, x + 1.85, 3.1, x + 2.05, 3.1, "8FB0D3", 1.25);
  }
  table(s, [["Paramètre", "Valeur", "Pourquoi"], ["Mode", "local[2]", "Données < 1 Go : pas besoin de cluster"], ["Mémoire driver", "2 à 3 Go", "TF-IDF 65 536 dimensions"], ["Sortie", "PipelineModel", "Même pipeline en entraînement et dans l'API"]],
    { x: 0.6, y: 4.75, w: 12.1, colW: [2.6, 2.4, 7.1], rowH: 0.42 });
  s.addNotes("La préparation est faite avec Spark : chargement, nettoyage avec suppression des doublons, vérification des étiquettes, extraction des variables, contrôles anti-fuite, puis découpage. Nous utilisons uniquement les fonctions natives de Spark SQL, et des sauvegardes Parquet entre les étapes. Spark tourne en mode local, car les données tiennent sur une machine. Surtout, chaque modèle est sauvegardé comme PipelineModel : l'API applique exactement le même prétraitement qu'à l'entraînement.");

  // =========================================================== 8. URL Zenodo comparison
  pres.addSection({ title: "Modèles" });
  await divider(3, "Modèles");
  s = content("URL (Zenodo) : pourquoi le GBT", "Trois algorithmes × deux jeux de variables, comparés sur le F1 de validation", "Modèles");
  s.addChart(pres.charts.BAR, [
    { name: "Lexical", labels: ["Régression logistique", "Random Forest", "GBT"], values: [0.9683, 0.9670, 0.9912] },
    { name: "Lexical + réseau", labels: ["Régression logistique", "Random Forest", "GBT"], values: [0.9628, 0.9857, 0.9933] }],
    chartBase({ x: 0.6, y: 1.65, w: 7.3, h: 4.6, barDir: "col", chartColors: [H.lilac, H.violet], valAxisMinVal: 0.94, valAxisMaxVal: 1.0, valAxisLabelFormatCode: "0.00", dataLabelFormatCode: "0.000", showLegend: true, legendPos: "b", legendFontSize: 12, showTitle: true, title: "F1 en validation (n = 7 191)" }));
  card(s, 8.25, 1.75, 4.45, 2.45);
  text(s, "Retenu : GBT", { x: 8.5, y: 1.9, w: 4, h: 0.45, fontSize: 18, bold: true, color: H.violet });
  stat(s, 8.5, 2.35, 2.0, "0,824", "F1 test", H.violet);
  stat(s, 10.55, 2.35, 2.0, "0,941", "ROC-AUC test", H.violet);
  text(s, "Modèle déployé · test n = 15 380 URL", { x: 8.5, y: 3.75, w: 4, h: 0.3, fontSize: 11, color: H.muted });
  const why = ["Meilleur F1 dans les deux jeux de variables", "Capte les interactions non linéaires entre variables", "Déployé sur l'origine (schéma + hôte) : le chemin est confié au modèle Phish360"];
  for (let i = 0; i < 3; i++) {
    await icon(s, fa.FaCheck, 8.3, 4.45 + i * 0.62, 0.4, H.teal);
    text(s, why[i], { x: 8.85, y: 4.42 + i * 0.62, w: 3.85, h: 0.5, fontSize: 13, valign: "middle" });
  }
  s.addNotes("Pour l'URL Zenodo, nous avons comparé trois algorithmes de Spark MLlib, régression logistique, Random Forest et Gradient-Boosted Trees, avec deux jeux de variables : lexicales seules, puis lexicales plus réseau. Le critère est le F1 de validation. Le GBT est en tête dans les deux cas, avec 0,991 et 0,993. Nous le retenons parce qu'il capte les interactions entre variables et qu'il est natif dans Spark. Dans Zenodo, les URL légitimes sont presque toutes des pages d'accueil sans chemin : pour que le modèle ne juge pas la simple présence d'un chemin, le modèle déployé est calculé sur l'origine de l'URL, schéma plus hôte. Sur le test, il obtient un F1 de 0,824 et une AUC de 0,941 ; le chemin est analysé par le modèle lexical Phish360. Figure du notebook 02 disponible dans model_results/02_url_network/url_model_evaluation.png si le jury veut la matrice de confusion.");

  // =========================================================== 10. Phish360 URL
  s = content("URL (Phish360) : même choix, autre jeu", "Comparaison des trois algorithmes en validation, sélection sur la PR-AUC", "Modèles");
  s.addChart(pres.charts.BAR, [
    { name: "F1", labels: ["Régression logistique", "Random Forest", "GBT"], values: [0.6619, 0.7273, 0.7353] },
    { name: "PR-AUC", labels: ["Régression logistique", "Random Forest", "GBT"], values: [0.7593, 0.8151, 0.8229] },
    { name: "ROC-AUC", labels: ["Régression logistique", "Random Forest", "GBT"], values: [0.8384, 0.8852, 0.8886] }],
    chartBase({ x: 0.6, y: 1.65, w: 7.6, h: 4.9, barDir: "col", chartColors: [H.teal, "8ED9C8", "1B7F6B"], valAxisMinVal: 0.5, valAxisMaxVal: 1.0, valAxisMajorUnit: 0.1, valAxisLabelFormatCode: "0.0", dataLabelFormatCode: "0.00", dataLabelFontSize: 10, showLegend: true, legendPos: "b", legendFontSize: 12, showTitle: true, title: "Validation Phish360 (n = 1 468)" }));
  card(s, 8.55, 1.75, 4.15, 2.6);
  text(s, "Retenu : GBT · 10 variables", { x: 8.8, y: 1.9, w: 3.8, h: 0.45, fontSize: 17, bold: true, color: H.teal });
  stat(s, 8.8, 2.4, 1.8, "0,772", "F1 test", H.teal);
  stat(s, 10.7, 2.4, 1.8, "0,887", "ROC-AUC test", H.teal);
  text(s, "Seuil 0,40 choisi en validation", { x: 8.8, y: 3.85, w: 3.8, h: 0.35, fontSize: 12, color: H.muted });
  text(s, "Longueur, points, tirets, chiffres, slashs, @, ?, =, HTTPS, longueur de l'hôte", { x: 8.55, y: 4.65, w: 4.15, h: 0.9, fontSize: 13, color: H.muted });
  text(s, "Pourquoi un 2e modèle URL ? Il analyse le chemin complet, alors que le modèle Zenodo ne voit que l'origine.", { x: 8.55, y: 5.6, w: 4.15, h: 0.9, fontSize: 14, bold: true });
  s.addNotes("Sur Phish360, nous avons repris la même comparaison : régression logistique, Random Forest et GBT. Le GBT gagne sur les trois métriques de validation. Nous sélectionnons sur la PR-AUC, plus adaptée quand les classes sont déséquilibrées. Le modèle utilise dix variables lexicales simples. Sur le test, F1 0,772 et AUC 0,887. Il est moins bon que le modèle Zenodo, mais il est complémentaire : il analyse le chemin complet de l'URL.");

  // =========================================================== 11. Image
  s = content("Capture : pourquoi MobileNetV3-Small", "Le plus léger des CNN pré-entraînés, pour une API sur CPU", "Modèles");
  s.addChart(pres.charts.BAR, [{ name: "Paramètres (millions)", labels: ["MobileNetV3-S", "EfficientNet-B0", "ResNet50", "VGG16"], values: [2.5, 5.3, 25.6, 138.4] }],
    chartBase({ x: 0.6, y: 1.65, w: 5.4, h: 3.0, barDir: "bar", chartColors: [H.coral, "A9C4E0", "A9C4E0", "A9C4E0"], valAxisHidden: true, valGridLine: { style: "none" }, dataLabelFormatCode: "0.0", showTitle: true, title: "Taille du modèle (millions de paramètres)" }));
  s.addChart(pres.charts.LINE, [{ name: "F1 validation", labels: ["Époque 1", "Époque 2", "Époque 3", "Époque 4"], values: [0.503, 0.787, 0.787, 0.807] }],
    chartBase({ x: 0.6, y: 4.75, w: 5.4, h: 2.1, chartColors: [H.coral], lineSize: 2.5, lineDataSymbolSize: 8, valAxisMinVal: 0.4, valAxisMaxVal: 0.9, dataLabelFormatCode: "0.00", dataLabelPosition: "t", valAxisLabelFormatCode: "0.0", showTitle: true, title: "Apprentissage : F1 en validation" }));
  await img(s, R("model_results", "03_screenshot_mobilenet", "image_model_evaluation.png"), 6.35, 1.7, 6.35, 2.35, { alt: "Courbe de perte et matrice de confusion MobileNetV3", border: true });
  table(s, [["Choix", "Valeur", "Pourquoi"], ["Transfer learning", "ImageNet, backbone gelé", "4 000 images d'entraînement"], ["Entrée", "RGB 224 × 224", "Format du backbone"], ["Optimisation", "AdamW, lr 3e-4, 4 époques", "Val. loss stable après l'époque 2"], [hi("Test (n = 2 558)"), hi("AUC 0,935 · F1 0,823"), hi("au seuil 0,275")]],
    { x: 6.35, y: 4.3, w: 6.35, colW: [1.85, 2.3, 2.2], rowH: 0.45, fontSize: 12 });
  s.addNotes("Pour les captures, nous voulions un réseau convolutif pré-entraîné, mais léger, car l'API tourne sur CPU. MobileNetV3-Small a 2,5 millions de paramètres, deux fois moins qu'EfficientNet-B0 et 55 fois moins que VGG16. Nous faisons du transfer learning : le backbone ImageNet est gelé et seule la tête à deux classes est entraînée, ce qui convient à nos 4 000 images d'entraînement. La perte de validation se stabilise dès l'époque 2, d'où 4 époques. Sur le test, l'AUC est de 0,935 et le F1 de 0,823 au seuil optimisé. Figure issue du notebook 03 : model_results/03_screenshot_mobilenet/image_model_evaluation.png.");

  // =========================================================== 12. Text
  s = content("Texte : TF-IDF + régression logistique", "Modèle linéaire, interprétable mot par mot, réentraîné pour corriger un biais", "Modèles");
  card(s, 0.6, 1.75, 5.8, 2.25, "FDF6E7", "bias");
  await icon(s, fa.FaSearch, 0.85, 1.95, 0.6, H.mustard);
  text(s, "Biais découvert (v1)", { x: 1.6, y: 1.95, w: 4.6, h: 0.6, fontSize: 17, bold: true, valign: "middle" });
  text(s, "90 % des textes < 1 000 caractères étaient du phishing. Le modèle donnait ~86 % à tout texte court : ChatGPT, BBC, Google…", { x: 0.85, y: 2.7, w: 5.3, h: 1.15, fontSize: 14 });
  card(s, 0.6, 4.2, 5.8, 2.45, "EEFAF6", "fix");
  await icon(s, fa.FaWrench, 0.85, 4.4, 0.6, H.teal);
  text(s, "Réentraînement (v2)", { x: 1.6, y: 4.4, w: 4.6, h: 0.6, fontSize: 17, bold: true, valign: "middle" });
  text(s, [{ text: "Extraits courts des deux classes", options: { bullet: true, breakLine: true } }, { text: "TF-IDF normalisé (L2)", options: { bullet: true, breakLine: true } }, { text: "Classes équilibrées, regParam choisi en validation", options: { bullet: true } }], { x: 0.85, y: 5.1, w: 5.3, h: 1.4, fontSize: 14, paraSpaceAfter: 4 });
  table(s, [["Modèle texte", "v1", "v2 (retenu)"], ["ROC-AUC test", "0,978", hi("0,991")], ["F1 test", "0,928", hi("0,957")], ["PR-AUC sur extraits courts", "0,881", hi("0,913")], ["Page d'accueil BBC News", "84 %", hi("0,6 %")]],
    { x: 6.75, y: 1.8, w: 5.95, colW: [2.95, 1.4, 1.6], rowH: 0.46, align: "center" });
  s.addChart(pres.charts.LINE, [
    { name: "Textes complets", labels: ["0,001", "0,003", "0,01", "0,03"], values: [0.974, 0.9738, 0.9728, 0.9726] },
    { name: "Extraits courts", labels: ["0,001", "0,003", "0,01", "0,03"], values: [0.8569, 0.8649, 0.8734, 0.8785] }],
    chartBase({ x: 6.75, y: 4.3, w: 5.95, h: 2.4, chartColors: [H.mustard, H.coral], lineSize: 2, lineDataSymbolSize: 7, valAxisMinVal: 0.84, valAxisMaxVal: 0.99, showValue: false, showLegend: true, legendPos: "r", legendFontSize: 11, valAxisLabelFormatCode: "0.00", showTitle: true, title: "PR-AUC validation selon regParam", catAxisTitle: "regParam", showCatAxisTitle: false }));
  s.addNotes("Pour le texte, nous avons choisi TF-IDF avec une régression logistique : rapide dans Spark et interprétable, car on peut lire la contribution de chaque mot. En analysant un faux positif sur ChatGPT, nous avons découvert un biais : dans Phish360, 90 % des textes de moins de 1 000 caractères sont du phishing, donc le modèle classait suspect tout texte court. Nous l'avons réentraîné avec des extraits courts des deux classes, un TF-IDF normalisé et des classes équilibrées. Le paramètre de régularisation est choisi en validation : 0,03 améliore nettement les extraits courts pour une perte négligeable sur les textes complets. Résultat : AUC de test 0,991 au lieu de 0,978, et la page BBC passe de 84 % à 0,6 %.");

  // =========================================================== 13. Summary of models
  s = content("Synthèse des quatre modèles", "Mesurés une seule fois sur leur jeu de test respectif", "Modèles");
  s.addChart(pres.charts.BAR, [
    { name: "ROC-AUC", labels: ["URL domaine", "Capture", "URL lexicale", "Texte"], values: [0.941, 0.935, 0.887, 0.991] },
    { name: "F1", labels: ["URL domaine", "Capture", "URL lexicale", "Texte"], values: [0.824, 0.823, 0.772, 0.957] }],
    chartBase({ x: 0.6, y: 1.65, w: 6.4, h: 5.0, barDir: "col", chartColors: [H.violet, H.coral], valAxisMinVal: 0.5, valAxisMaxVal: 1.0, valAxisMajorUnit: 0.1, dataLabelFormatCode: "0.00", valAxisLabelFormatCode: "0.0", showLegend: true, legendPos: "b", legendFontSize: 12 }));
  table(s, [["Modèle", "Données", "Test n", "Précision", "Rappel"], ["GBT · URL domaine", "Zenodo", "15 380", "0,969", "0,717"], ["MobileNetV3", "Zenodo", "2 558", "0,757", "0,900"], ["GBT · URL lexicale", "Phish360", "1 487", "0,748", "0,798"], ["TF-IDF + LR", "Phish360", "1 482", "0,971", "0,942"]],
    { x: 7.3, y: 1.8, w: 5.4, colW: [1.8, 1.0, 0.85, 0.9, 0.85], rowH: 0.48, fontSize: 12, align: "center" });
  card(s, 7.3, 4.45, 5.4, 2.2, H.dark, "takeaway");
  text(s, "À retenir", { x: 7.55, y: 4.6, w: 5, h: 0.38, fontSize: 15, bold: true, color: "9BE3D8" });
  text(s, "Aucun modèle n'est bon partout : l'URL est précise mais rate du phishing, l'image rattrape des cas, le texte est le plus fort quand il est disponible. D'où la fusion.", { x: 7.55, y: 5.0, w: 4.95, h: 1.5, fontSize: 14, color: H.white });
  s.addNotes("Voici la synthèse. Le texte est le meilleur modèle, avec une AUC de 0,991. Les deux modèles URL et l'image sont autour de 0,89 à 0,94. Le tableau montre des profils différents : le modèle URL domaine est très précis, 0,969, mais rate 28 % du phishing ; l'image a un très bon rappel. Ces erreurs ne sont pas les mêmes, ce qui justifie de les combiner.");

  // =========================================================== 14. Fusion strategies
  pres.addSection({ title: "Fusion" });
  await divider(4, "Fusion");
  s = content("Quelle stratégie de fusion ?", "Comparaison sur les jeux de test, poids et seuils choisis en validation", "Fusion");
  table(s, [["Critère", "Early fusion", "Stacking", "Late fusion pondérée"], ["Combine", "les variables", "les scores (méta-modèle)", "les scores (poids)"], ["Données alignées", "requises", "requises par paire", "non requises"], ["Modalité absente", "impossible", "à réentraîner", "renormalisation"], ["Interprétable", "non", "moyennement", hi("oui : un poids par modèle")]],
    { x: 0.6, y: 1.75, w: 6.2, colW: [1.55, 1.35, 1.6, 1.7], rowH: 0.5, fontSize: 12 });
  const cmp = [["URL seule", 0.8991, 0.9353], ["Modèle 2 seul", 0.9353, 0.9905], ["Moyenne", 0.9624, 0.9885], ["Maximum", 0.9495, 0.9824], ["Stacking", 0.9624, 0.9907], ["Pondérée ajustée", 0.9633, 0.9933]];
  s.addChart(pres.charts.BAR, [
    { name: "URL + capture", labels: ["URL seule", "Image seule", "Moyenne 0,5", "Maximum", "Stacking", "Pondérée"], values: [0.8991, 0.9353, 0.9624, 0.9495, 0.9624, 0.9633] },
    { name: "URL + texte", labels: ["URL seule", "Texte seul", "Moyenne 0,5", "Maximum", "Stacking", "Pondérée"], values: [0.8869, 0.9905, 0.9885, 0.9824, 0.9907, 0.9933] }],
    chartBase({ x: 7.05, y: 1.65, w: 5.65, h: 3.4, barDir: "col", chartColors: [H.coral, H.mustard], valAxisMinVal: 0.85, valAxisMaxVal: 1.0, showValue: false, valAxisLabelFormatCode: "0.00", catAxisLabelFontSize: 10, showLegend: true, legendPos: "b", legendFontSize: 11, showTitle: true, title: "ROC-AUC de test par stratégie" }));
  card(s, 0.6, 4.55, 6.2, 2.1, "EEFAF6", "choice");
  text(s, "Choix : late fusion pondérée, hiérarchique", { x: 0.85, y: 4.7, w: 5.8, h: 0.4, fontSize: 16, bold: true, color: "157A66" });
  text(s, [{ text: "Meilleure AUC dans les deux modes", options: { bullet: true, breakLine: true } }, { text: "Fonctionne sans dataset aligné à 3 modalités", options: { bullet: true, breakLine: true } }, { text: "Gère une modalité manquante sans réentraîner", options: { bullet: true } }], { x: 0.85, y: 5.15, w: 5.8, h: 1.4, fontSize: 14, paraSpaceAfter: 4 });
  table(s, [["F1 test", "URL+capture", "URL+texte"], ["Meilleur modèle seul", "0,710", "0,953"], ["Stacking", "0,785", "0,956"], [hi("Pondérée ajustée"), hi("0,796"), hi("0,956")]],
    { x: 7.05, y: 5.2, w: 5.65, colW: [2.45, 1.6, 1.6], rowH: 0.36, fontSize: 12, align: "center" });
  s.addNotes("Trois familles de fusion sont possibles. L'early fusion concatène les variables : impossible ici, car aucun jeu ne contient les trois modalités d'une même page. Le stacking apprend un méta-modèle sur les scores, mais il faut le réentraîner pour chaque combinaison de modalités. La late fusion pondérée combine les scores avec un poids par modèle. Nous avons comparé six stratégies sur les jeux de test, avec poids et seuils choisis en validation. La fusion pondérée ajustée donne la meilleure AUC dans les deux modes : 0,963 pour URL plus capture, contre 0,935 pour la meilleure modalité seule, et 0,993 pour URL plus texte. Le stacking fait presque aussi bien, mais il est moins flexible et moins interprétable. Notre choix est donc la late fusion pondérée, organisée en hiérarchie.");

  // =========================================================== 15. Formula
  s = content("Fusion tardive hiérarchique", "Trois moyennes pondérées : une par jeu de données, puis une fusion finale", "Fusion");
  const fx = [["Zenodo = a · URL domaine + (1 − a) · capture", "a = 0,45", H.violet, "Branche Zenodo"], ["Phish360 = b · URL lexicale + (1 − b) · texte", "b = 0,05", H.teal, "Branche Phish360"], ["Score = α · Zenodo + (1 − α) · Phish360", "α = 0,50", H.coral, "Fusion finale"]];
  for (let i = 0; i < 3; i++) {
    const y = 1.75 + i * 1.08;
    card(s, 0.6, y, 8.3, 0.95);
    text(s, fx[i][3], { x: 0.85, y: y + 0.1, w: 4, h: 0.3, fontSize: 12, bold: true, color: H.muted });
    text(s, fx[i][0], { x: 0.85, y: y + 0.4, w: 6.3, h: 0.45, fontSize: 19, fontFace: "Cambria" });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.15, y: y + 0.2, w: 1.55, h: 0.55, rectRadius: 0.1, fill: { color: fx[i][2] }, line: { color: fx[i][2] }, objectName: "weight" });
    text(s, fx[i][1], { x: 7.15, y: y + 0.2, w: 1.55, h: 0.55, fontSize: 15, bold: true, color: H.white, align: "center", valign: "middle" });
  }
  table(s, [["Mode d'analyse", "Poids effectifs"], ["URL seule", "domaine 50 % · lexicale 50 %"], ["URL + capture", "domaine 23 % · capture 28 % · lexicale 50 %"], ["URL + texte", "domaine 50 % · lexicale 3 % · texte 48 %"], ["Complet", "23 % · 28 % · 3 % · 48 %"]],
    { x: 0.6, y: 5.1, w: 8.3, colW: [2.3, 6.0], rowH: 0.3, fontSize: 12 });
  card(s, 9.2, 1.8, 3.5, 4.85, H.dark, "missing");
  await icon(s, fa.FaPuzzlePiece, 9.45, 2.05, 0.65, H.violet);
  text(s, "Modalité absente", { x: 9.45, y: 2.85, w: 3, h: 0.4, fontSize: 17, bold: true, color: H.white });
  text(s, "Exclue du calcul, poids renormalisés. Jamais remplacée par 0, qui voudrait dire « sûrement légitime ».", { x: 9.45, y: 3.3, w: 3.05, h: 1.4, fontSize: 14, color: "D6E6F5" });
  text(s, "Pourquoi hiérarchique ?", { x: 9.45, y: 4.75, w: 3, h: 0.4, fontSize: 15, bold: true, color: "9BE3D8" });
  text(s, "Chaque poids est ajusté sur le seul jeu qui contient ses deux modèles.", { x: 9.45, y: 5.15, w: 3.05, h: 1.2, fontSize: 14, color: "D6E6F5" });
  s.addNotes("La fusion se fait en deux niveaux. La branche Zenodo combine l'URL domaine et la capture avec le poids a. La branche Phish360 combine l'URL lexicale et le texte avec le poids b. La fusion finale combine les deux branches avec alpha. Pourquoi une hiérarchie ? Parce que chaque poids est ajusté sur le seul jeu de données qui contient ses deux modèles : a sur les paires Zenodo URL plus capture, b sur Phish360. Le tableau donne les poids effectifs de chaque modèle selon les entrées. Une modalité absente est exclue et les autres poids sont renormalisés : la remplacer par zéro reviendrait à dire « sûrement légitime ».");

  // =========================================================== 4.3 Role of a, b, alpha
  s = content("Rôle de a, b et α", "Chaque coefficient dit quelle part de la décision revient à chacun des deux avis qu'il combine", "Fusion");
  const roles3 = [
    ["a = 0,45", H.violet, "a : URL domaine face à la capture (branche Zenodo)", "URL seule AUC 0,948, capture seule 0,925 : niveaux proches mais erreurs différentes. Presque 50/50, les deux se complètent."],
    ["b = 0,05", H.teal, "b : URL lexicale face au texte (branche Phish360)", "Dans la branche : texte AUC 0,989, URL lexicale 0,889. Score final : texte ≈ 47 %, URL ≈ 53 % ; b monte si le texte est court."],
    ["α = 0,50", H.coral, "α : branche Zenodo face à branche Phish360", "Deux branches indépendantes et de niveau comparable : elles comptent autant dans le score final."]];
  for (let i = 0; i < 3; i++) {
    const y = 1.75 + i * 1.55;
    card(s, 0.6, y, 7.0, 1.38);
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.85, y: y + 0.38, w: 1.45, h: 0.6, rectRadius: 0.1, fill: { color: roles3[i][1] }, line: { color: roles3[i][1] }, objectName: "weight" });
    text(s, roles3[i][0], { x: 0.85, y: y + 0.38, w: 1.45, h: 0.6, fontSize: 16, bold: true, color: H.white, align: "center", valign: "middle" });
    text(s, roles3[i][2], { x: 2.55, y: y + 0.14, w: 4.9, h: 0.38, fontSize: 15, bold: true });
    text(s, roles3[i][3], { x: 2.55, y: y + 0.52, w: 4.9, h: 0.8, fontSize: 12.5, color: H.muted });
  }
  text(s, "Lecture : poids proche de 1, le premier avis domine ; proche de 0, le second domine ; 0,5, égalité.", { x: 0.6, y: 6.45, w: 7.0, h: 0.4, fontSize: 12, italic: true, color: H.muted });
  card(s, 7.9, 1.75, 4.8, 5.1, H.dark, "example");
  text(s, "Exemple : le faux ChatGPT (cas 6.2)", { x: 8.15, y: 1.92, w: 4.4, h: 0.4, fontSize: 15, bold: true, color: "9BE3D8" });
  const steps3 = [["1 · Branche Zenodo", "0,45 × 0,78 + 0,55 × 0,76 = 0,77", "URL domaine 78 % · capture 76 %"],
    ["2 · Branche Phish360", "0,08 × 0,49 + 0,92 × 0,94 = 0,90", "b passe de 0,05 à 0,08 : texte court (528 car.)"],
    ["3 · Score final", "0,50 × 0,77 + 0,50 × 0,90 = 0,84", "moyenne des deux branches"]];
  for (let i = 0; i < 3; i++) {
    const y = 2.5 + i * 1.08;
    text(s, steps3[i][0], { x: 8.15, y, w: 4.4, h: 0.3, fontSize: 12, bold: true, color: "A9C4E0" });
    text(s, steps3[i][1], { x: 8.15, y: y + 0.3, w: 4.4, h: 0.4, fontSize: 16, fontFace: "Cambria", color: H.white });
    text(s, steps3[i][2], { x: 8.15, y: y + 0.7, w: 4.4, h: 0.3, fontSize: 11, color: "A9C4E0" });
  }
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.15, y: 5.85, w: 4.3, h: 0.75, rectRadius: 0.1, fill: { color: H.red }, line: { color: H.red }, objectName: "verdict" });
  text(s, "0,84 > seuil 0,36  →  Phishing", { x: 8.15, y: 5.85, w: 4.3, h: 0.75, fontSize: 18, bold: true, color: H.white, align: "center", valign: "middle" });
  s.addNotes("Concrètement, chaque coefficient répond à une question : quelle part de la décision donner à chacun des deux avis qu'il combine. Un poids proche de 1 donne la décision au premier avis, proche de 0 au second, et 0,5 correspond à une égalité. a vaut 0,45 : l'URL et la capture ont des performances proches, 0,948 et 0,925 d'AUC, mais elles se trompent sur des pages différentes, donc on les écoute presque autant. b vaut 0,05 : à l'intérieur de la branche Phish360, le texte, avec 0,989 d'AUC, est bien plus fiable que l'URL lexicale, 0,889 ; donner plus de poids à cette URL ajouterait surtout du bruit. Attention, cela ne veut pas dire que le texte décide à 95 % : b ne joue que dans sa branche, puis alpha mélange cette branche avec la branche Zenodo. Dans le score final, le texte pèse environ 47 % et l'URL environ 53 %, grâce au modèle URL domaine. De plus, b augmente automatiquement quand le texte est court, jusqu'à 0,24 pour trois mots, et la couche de réputation agit après la fusion. Enfin, la courbe de la diapositive suivante est presque plate entre 0 et 0,3 : la valeur exacte de b change très peu le résultat. Alpha vaut 0,5 : les deux branches viennent de jeux différents et ont un niveau comparable, elles comptent autant. Sur l'exemple du faux ChatGPT : la branche Zenodo donne 0,77, la branche Phish360 donne 0,90 ; b est légèrement relevé à 0,08 parce que le texte est court, 528 caractères, donc on lui fait un peu moins confiance. La moyenne donne 0,84, au-dessus du seuil de 0,36 : la page est classée phishing.");

  // =========================================================== 16. a b alpha curves
  s = content("Choix de a, b et α en validation", "Recherche sur grille de 0 à 1 (pas 0,05) : on garde la valeur qui maximise la ROC-AUC de validation", "Fusion");
  const G = [0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0];
  const lbl = G.map((v) => v.toFixed(1).replace(".", ","));
  const curves = [["a · branche Zenodo", [0.9247, 0.9496, 0.9641, 0.9725, 0.9777, 0.9791, 0.9777, 0.9753, 0.9705, 0.9625, 0.9476], H.violet, "a = 0,45", "AUC 0,979", "image seule 0,925 · URL seule 0,948"],
    ["b · branche Phish360", [0.9893, 0.9913, 0.9906, 0.9901, 0.9891, 0.9879, 0.9836, 0.9716, 0.9515, 0.9249, 0.8886], H.teal, "b = 0,05", "AUC 0,991", "texte seul 0,989 · URL seule 0,889"],
    ["α · fusion finale", [0.7514, 0.7615, 0.7694, 0.7791, 0.7839, 0.7846, 0.7772, 0.7706, 0.7669, 0.7618, 0.7526], H.coral, "α = 0,50", "AUC 0,785", "URL Zenodo + Phish360, jeux à poids égal"]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.7, 3.85, 4.25);
    text(s, curves[i][0], { x: x + 0.25, y: 1.85, w: 3.4, h: 0.38, fontSize: 15, bold: true });
    s.addChart(pres.charts.LINE, [{ name: curves[i][0], labels: lbl, values: curves[i][1] }],
      chartBase({ x: x + 0.1, y: 2.25, w: 3.65, h: 2.3, chartColors: [curves[i][2]], lineSize: 2.5, lineDataSymbolSize: 6, showValue: false, valAxisLabelFormatCode: "0.00", catAxisLabelFontSize: 10, valAxisLabelFontSize: 10 }));
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x + 0.25, y: 4.65, w: 1.45, h: 0.5, rectRadius: 0.1, fill: { color: curves[i][2] }, line: { color: curves[i][2] }, objectName: "pick" });
    text(s, curves[i][3], { x: x + 0.25, y: 4.65, w: 1.45, h: 0.5, fontSize: 15, bold: true, color: H.white, align: "center", valign: "middle" });
    text(s, curves[i][4], { x: x + 1.85, y: 4.65, w: 1.8, h: 0.5, fontSize: 15, bold: true, color: curves[i][2], valign: "middle" });
    text(s, curves[i][5], { x: x + 0.25, y: 5.25, w: 3.4, h: 0.6, fontSize: 12, color: H.muted });
  }
  card(s, 0.6, 6.1, 12.1, 0.62, H.soft, "reading");
  text(s, [{ text: "Comment lire : ", options: { bold: true, color: H.violet } }, { text: "à 0 seul le 2e avis compte, à 1 seul le 1er ; un sommet plus haut que les extrémités prouve que combiner aide." }], { x: 0.85, y: 6.1, w: 11.7, h: 0.62, fontSize: 13, valign: "middle" });
  s.addNotes("Comment avons-nous choisi ces valeurs ? Par une recherche sur grille : on essaie toutes les valeurs de 0 à 1 par pas de 0,05 et on garde celle qui donne la meilleure AUC sur la validation, jamais sur le test. Les extrémités de chaque courbe correspondent à un modèle seul ; si le sommet est au-dessus des deux extrémités, la combinaison est meilleure que chaque modèle. Pour a, le maximum est au milieu, à 0,45 : l'URL et l'image sont complémentaires, et la combinaison passe à 0,979 contre 0,948 et 0,925 seuls. Pour b, le maximum est à 0,05 : le texte domine dans sa branche, mais un petit poids pour l'URL améliore encore l'AUC de 0,989 à 0,991. La courbe reste presque plate jusqu'à 0,3, à 0,990 : le choix de b n'est pas fragile. Elle ne chute qu'au-delà de 0,5, quand l'URL lexicale, moins fiable, prend le dessus. Pour alpha, ajusté sur les URL des deux jeux à poids égal, l'optimum est 0,5. Ces valeurs remplacent les valeurs arbitraires 0,5 / 0,5 / 0,5 de la première version.");

  // =========================================================== 17. Thresholds
  s = content("Un seuil par mode d'analyse", "Règle : rappel maximal avec au plus 5 % de fausses alertes en validation", "Fusion");
  s.addChart(pres.charts.BAR, [{ name: "Seuil", labels: ["URL seule", "URL + capture", "URL + texte", "Complet*"], values: [0.64, 0.23, 0.50, 0.36] }],
    chartBase({ x: 0.6, y: 1.65, w: 5.2, h: 3.3, barDir: "col", chartColors: [H.violet, H.coral, H.mustard, H.lilac], valAxisMinVal: 0, valAxisMaxVal: 0.8, valAxisMajorUnit: 0.2, dataLabelFormatCode: "0.00", valAxisLabelFormatCode: "0.0", showTitle: true, title: "Seuil de décision retenu" }));
  text(s, "* Complet = moyenne des deux seuils voisins : aucun jeu ne contient les 4 modèles, seuil non validé.", { x: 0.6, y: 5.0, w: 5.2, h: 0.6, fontSize: 11, color: H.muted, italic: true });
  card(s, 0.6, 5.65, 5.2, 1.0, H.soft);
  text(s, "Pourquoi pas maximiser le F1 ? Il choisit des seuils extrêmes qui signalent presque tout : inacceptable pour un filtre.", { x: 0.8, y: 5.72, w: 4.85, h: 0.86, fontSize: 13 });
  table(s, [["Test", "Seuil fixe 0,5", "Seuil ajusté + réputation"], ["URL + capture · F1", "0,276", hi("0,884")], ["URL + capture · rappel", "0,160", hi("0,862")], ["URL + texte · F1", "0,823", hi("0,944")], ["URL seule · précision", "0,848", hi("0,893")], ["URL seule · rappel", "0,597", { text: "0,405", options: { color: H.red, bold: true } }]],
    { x: 6.15, y: 1.75, w: 6.55, colW: [2.75, 1.7, 2.1], rowH: 0.48, align: "center" });
  card(s, 6.15, 4.85, 6.55, 1.8, H.dark, "note");
  text(s, "Lecture", { x: 6.4, y: 4.98, w: 6, h: 0.35, fontSize: 14, bold: true, color: "9BE3D8" });
  text(s, "Les scores fusionnés ne sont pas calibrés : un seuil unique à 0,5 rate 84 % du phishing en mode URL + capture. En mode URL seule, la règle privilégie la précision : l'URL seule reste un avis indicatif.", { x: 6.4, y: 5.35, w: 6.1, h: 1.2, fontSize: 13, color: H.white });
  s.addNotes("Les scores fusionnés ne sont pas des probabilités calibrées, et leur distribution change selon les modèles présents. Un seuil unique à 0,5 est donc mauvais : en mode URL plus capture, il ne détecte que 16 % du phishing. Nous choisissons donc un seuil par mode, en validation, avec une règle métier : le rappel maximal tant que les fausses alertes restent sous 5 %. Maximiser le F1 aurait choisi des seuils extrêmes, parce que la validation contient plus de phishing que de légitimes. Sur le test, le F1 passe de 0,28 à 0,88 en URL plus capture et de 0,82 à 0,94 en URL plus texte. En URL seule, la règle augmente la précision mais baisse le rappel : c'est le mode le plus faible, et l'interface le présente comme indicatif. Le seuil du mode complet n'est pas validé, faute de données alignées.");

  // =========================================================== 18. Correction layers
  s = content("Deux garde-fous après la fusion", "Des règles explicables, ajoutées pour les erreurs observées en conditions réelles", "Fusion");
  card(s, 0.6, 1.75, 5.95, 4.9);
  await icon(s, fa.FaShieldAlt, 0.85, 1.95, 0.65, H.violet);
  text(s, "Couche de réputation de l'URL", { x: 1.7, y: 1.95, w: 4.7, h: 0.65, fontSize: 17, bold: true, valign: "middle" });
  text(s, [{ text: "Domaines de confiance : score plafonné", options: { bullet: true, breakLine: true } }, { text: "Marque citée hors de son domaine (paypal-…verify.com)", options: { bullet: true, breakLine: true } }, { text: "IP brute, « @ », punycode, extension suspecte", options: { bullet: true, breakLine: true } }, { text: "Hôte sans extension (https://google)", options: { bullet: true } }], { x: 0.85, y: 2.8, w: 5.5, h: 2.0, fontSize: 14, paraSpaceAfter: 6 });
  table(s, [["F1 test", "sans", "avec"], ["URL seule", "0,494", hi("0,557")], ["URL + capture", "0,790", hi("0,884")], ["URL + texte", "0,936", hi("0,944")]],
    { x: 0.85, y: 4.95, w: 5.45, colW: [2.45, 1.5, 1.5], rowH: 0.36, fontSize: 12, align: "center" });
  card(s, 6.75, 1.75, 5.95, 4.9);
  await icon(s, fa.FaRulerHorizontal, 7.0, 1.95, 0.65, H.mustard);
  text(s, "Fiabilité des textes courts", { x: 7.85, y: 1.95, w: 4.7, h: 0.65, fontSize: 17, bold: true, valign: "middle" });
  text(s, "Sous 1 000 caractères, trop peu de mots pour juger : le poids du texte est réduit.", { x: 7.0, y: 2.8, w: 5.5, h: 0.7, fontSize: 14 });
  text(s, "r = 0,15 + 0,85 · min(1, n / 1 000)", { x: 7.0, y: 3.55, w: 5.5, h: 0.5, fontSize: 18, fontFace: "Cambria Math", color: H.mustard, bold: true });
  text(s, "plancher et longueur choisis en validation (fit_text_reliability.py)", { x: 7.0, y: 4.05, w: 5.5, h: 0.35, fontSize: 11, color: H.muted, italic: true });
  table(s, [["Exemple", "n", "r"], ["« welcome to google »", "17", "16 %"], ["Accueil ChatGPT", "877", "47 %"], ["Page complète", "≥ 1 000", "100 %"]],
    { x: 7.0, y: 4.6, w: 5.45, colW: [3.05, 1.2, 1.2], rowH: 0.36, fontSize: 12, align: "center" });
  s.addNotes("Deux garde-fous complètent la fusion. Le premier est une couche de réputation de l'URL, sans accès réseau. Elle plafonne le score des domaines de confiance et le relève en cas d'indice fort : une marque citée hors de son domaine, une adresse IP, un arobase, du punycode, ou un hôte sans extension. Sur le test, elle améliore le F1 dans les trois modes, par exemple de 0,79 à 0,88 en URL plus capture. Le second garde-fou réduit le poids du texte quand il est très court, car trois mots ne suffisent pas à juger une page. Le facteur part de 15 % et atteint 100 % à 1 000 caractères ; ces deux valeurs ont été choisies en validation.");

  // =========================================================== 19. Deployment
  pres.addSection({ title: "Déploiement" });
  await divider(5, "Déploiement");
  s = content("Architecture logicielle", "Un conteneur Docker : les modèles sont chargés une fois, au démarrage", "Déploiement");
  const layers = [[fa.FaDesktop, "Interface web", "HTML · CSS · JavaScript, thèmes clair et sombre", H.lilac], [fa.FaServer, "FastAPI · app.py", "Validation des entrées, routes, réponse JSON", H.violet], [fa.FaCogs, "model_engine.py", "Prétraitement, inférence, fusion, réputation", H.coral], [fa.FaBrain, "Spark MLlib + PyTorch", "3 PipelineModel · 1 checkpoint MobileNetV3", H.teal]];
  for (let i = 0; i < 4; i++) {
    const y = 1.75 + i * 1.22;
    card(s, 0.6, y, 6.6, 1.0);
    await icon(s, layers[i][0], 0.82, y + 0.18, 0.64, layers[i][3]);
    text(s, layers[i][1], { x: 1.7, y: y + 0.12, w: 5.3, h: 0.4, fontSize: 16, bold: true });
    text(s, layers[i][2], { x: 1.7, y: y + 0.52, w: 5.3, h: 0.36, fontSize: 13, color: H.muted });
    if (i < 3) line(s, 3.9, y + 1.0, 3.9, y + 1.22, "8FB0D3", 1.25);
  }
  table(s, [["Route", "Rôle"], ["GET /health", "État des 4 modèles et de la fusion"], ["POST /predict/url", "Mode URL seule"], ["POST /predict/final", "Fusion adaptative : URL + capture + texte"], ["GET /metrics", "Métriques affichées dans les rapports"], ["GET /docs", "Documentation Swagger"]],
    { x: 7.55, y: 1.8, w: 5.15, colW: [2.0, 3.15], rowH: 0.45, fontSize: 12 });
  card(s, 7.55, 4.75, 5.15, 1.9, H.dark, "docker");
  await icon(s, fa.FaDocker, 7.8, 4.95, 0.6, "2496ED");
  text(s, "docker compose up", { x: 8.55, y: 4.95, w: 4, h: 0.6, fontSize: 16, bold: true, color: H.white, fontFace: "Consolas", valign: "middle" });
  text(s, "Port 127.0.0.1:8001 · projet monté en lecture seule · même environnement en démo et en développement", { x: 7.8, y: 5.65, w: 4.75, h: 0.9, fontSize: 12.5, color: "D6E6F5" });
  s.addNotes("L'application tourne dans un seul conteneur Docker. L'interface web envoie l'URL, la capture et le texte à FastAPI. Le fichier app.py valide les entrées et expose les routes ; model_engine.py fait le prétraitement, l'inférence, la fusion et la couche de réputation. Les trois pipelines Spark et le checkpoint PyTorch sont chargés une seule fois au démarrage, ce qui donne des analyses en 2 à 5 secondes. Docker garantit le même environnement en développement et pendant la démonstration.");

  // =========================================================== 21. Interface
  s = content("Interface : une explication transparente", "Chaque analyse montre le score de chaque modèle, son poids et la décision", "Déploiement");
  await img(s, A("ui", "phish_pipeline.png"), 0.6, 1.65, 8.4, 5.2, { align: "left", alt: "Pipeline de décision affiché par l'interface", border: true });
  const ui = [["Analyse", "URL, capture et texte, avec la liste des modèles actifs"], ["Résultat", "Score, seuil du mode, marge et niveau de confiance"], ["Explication", "Raisonnement, position de chaque modèle, pipeline"], ["Rapports", "Métriques de test, seuils, poids, limites"]];
  for (let i = 0; i < 4; i++) {
    const y = 1.7 + i * 1.3;
    s.addShape(pres.shapes.OVAL, { x: 9.35, y: y + 0.05, w: 0.5, h: 0.5, fill: { color: pc[i] }, line: { color: pc[i] }, objectName: "num" });
    text(s, String(i + 1), { x: 9.35, y: y + 0.05, w: 0.5, h: 0.5, fontSize: 14, bold: true, color: H.white, align: "center", valign: "middle" });
    text(s, ui[i][0], { x: 10.0, y, w: 2.7, h: 0.4, fontSize: 16, bold: true });
    text(s, ui[i][1], { x: 10.0, y: y + 0.4, w: 2.7, h: 0.75, fontSize: 12.5, color: H.muted });
  }
  s.addNotes("L'interface ne donne pas seulement un verdict. Elle montre le pipeline de décision : le score de chaque modèle, son poids effectif, les deux branches et la fusion finale, avec le seuil du mode. L'épaisseur des liens représente le poids. La page Rapports affiche les métriques de test, les seuils et les limites connues du système.");

  // =========================================================== 22-23. ChatGPT cases
  pres.addSection({ title: "Démonstration" });
  await divider(6, "Démonstration");
  const cases = [
    ["Cas 1 · chatgpt.com, page légitime", "Vraie page d'accueil, URL officielle, texte de la page", "chatgpt_legit_capture.png", "https://chatgpt.com", "legit_result.png", "30 %", "Légitime", H.teal, "seuil 36 %",
      "Premier cas : la vraie page d'accueil de ChatGPT, avec l'URL officielle, la capture et le texte de la page. Les deux modèles URL et l'image sont rassurants, entre 2 et 6 %. Le texte seul donne 57 %, car il contient du vocabulaire de connexion, mais il est court, donc son poids est réduit. Le score final est de 30 %, sous le seuil de 36 % : la page est classée légitime."],
    ["Cas 2 · faux ChatGPT, page de phishing", "Clone de la page de connexion sur e83cedb076.nxcli.io", "chatgpt_phishing_capture.png", "https://e83cedb076.nxcli.io/fertaq/app/login.php", "phish_result.png", "84 %", "Phishing", H.red, "seuil 36 %",
      "Deuxième cas : un vrai clone de la page de connexion de ChatGPT, hébergé sur un sous-domaine aléatoire de nxcli.io, avec un texte qui annonce une activité inhabituelle et demande de se reconnecter. Le modèle URL domaine donne 78 %, l'image 76 %, car c'est un formulaire de connexion isolé, et le texte 94 %. Le score final est de 84 %, très au-dessus du seuil : phishing, avec une confiance élevée."]];
  for (const [title, kick, cap, url, res, score, verdict, col, thr, note] of cases) {
    s = content(title, kick, "Démonstration");
    text(s, "ENTRÉE", { x: 0.6, y: 1.6, w: 3, h: 0.3, fontSize: 11, bold: true, color: H.muted, charSpacing: 1 });
    await img(s, A(cap), 0.6, 1.95, 6.0, 3.3, { align: "left", alt: title + " : capture", border: true });
    card(s, 0.6, 5.45, 6.0, 1.2, H.soft);
    text(s, "URL analysée", { x: 0.85, y: 5.55, w: 5.5, h: 0.3, fontSize: 11, bold: true, color: H.muted });
    text(s, url, { x: 0.85, y: 5.9, w: 5.6, h: 0.5, fontSize: 14, fontFace: "Consolas", color: col, bold: true });
    text(s, "RÉSULTAT DE PHISHGUARD", { x: 6.95, y: 1.6, w: 5, h: 0.3, fontSize: 11, bold: true, color: H.muted, charSpacing: 1 });
    await img(s, A("ui", res), 6.95, 1.95, 5.75, 2.4, { align: "left", alt: title + " : résultat", border: true });
    card(s, 6.95, 4.7, 5.75, 1.95, H.dark, "verdict");
    text(s, score, { x: 7.25, y: 4.85, w: 2.4, h: 1.0, fontSize: 54, bold: true, color: col, valign: "middle" });
    text(s, verdict, { x: 9.75, y: 4.95, w: 2.8, h: 0.5, fontSize: 24, bold: true, color: H.white });
    text(s, thr + " · mode complet, 4 modèles", { x: 9.75, y: 5.45, w: 2.8, h: 0.8, fontSize: 13, color: "D6E6F5" });
    s.addNotes(note);
  }

  // =========================================================== 24. Compare
  s = content("Même marque, deux verdicts opposés", "Ce qui distingue les deux pages, modèle par modèle", "Démonstration");
  s.addChart(pres.charts.BAR, [
    { name: "chatgpt.com (légitime)", labels: ["URL domaine", "Capture", "URL lexicale", "Texte", "Score final"], values: [0.06, 0.05, 0.02, 0.57, 0.30] },
    { name: "Clone nxcli.io (phishing)", labels: ["URL domaine", "Capture", "URL lexicale", "Texte", "Score final"], values: [0.78, 0.76, 0.49, 0.94, 0.84] }],
    chartBase({ x: 0.6, y: 1.65, w: 7.4, h: 5.0, barDir: "col", chartColors: [H.teal, H.red], valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelFormatCode: "0%", dataLabelFormatCode: "0%", showLegend: true, legendPos: "b", legendFontSize: 12, showTitle: true, title: "Score de phishing par modèle (seuil du mode : 36 %)" }));
  const diffs = [[fa.FaGlobe, "Domaine", "chatgpt.com contre un sous-domaine aléatoire d'un hébergeur", H.violet], [fa.FaImage, "Apparence", "Accueil riche contre formulaire de connexion isolé", H.coral], [fa.FaFileAlt, "Texte", "Présentation du service contre « activité inhabituelle, reconnectez-vous »", H.mustard]];
  for (let i = 0; i < 3; i++) {
    const y = 1.75 + i * 1.62;
    card(s, 8.3, y, 4.4, 1.42);
    await icon(s, diffs[i][0], 8.5, y + 0.2, 0.55, diffs[i][3]);
    text(s, diffs[i][1], { x: 9.25, y: y + 0.18, w: 3.3, h: 0.4, fontSize: 16, bold: true });
    text(s, diffs[i][2], { x: 9.25, y: y + 0.58, w: 3.3, h: 0.75, fontSize: 12.5, color: H.muted });
  }
  s.addNotes("La comparaison montre l'intérêt du multimodal. Sur la page légitime, trois modèles sur quatre sont rassurants ; seul le texte est ambigu, et son poids est réduit. Sur le clone, les quatre modèles sont suspects. Chaque modalité apporte un indice différent : le domaine, qui n'appartient pas à OpenAI ; l'apparence, un formulaire de connexion isolé ; et le texte, qui crée une urgence.");

  // =========================================================== 25. Video
  s = content("Démonstration vidéo", "Parcours complet dans l'application", "Démonstration");
  card(s, 0.6, 1.7, 8.2, 4.95, H.dark, "video-frame");
  await icon(s, fa.FaPlay, 4.15, 3.45, 1.1, H.violet);
  text(s, "Insérer la vidéo ici (Insertion › Vidéo › Ce périphérique)", { x: 0.9, y: 4.8, w: 7.6, h: 0.5, fontSize: 14, color: "D6E6F5", align: "center" });
  const demo = [["Analyse de chatgpt.com", "Verdict légitime, explication"], ["Analyse du clone", "Verdict phishing, pipeline"], ["URL seule", "Fusion adaptative à 2 modèles"], ["Rapports", "Métriques, seuils, limites"]];
  for (let i = 0; i < 4; i++) {
    const y = 1.75 + i * 1.25;
    s.addShape(pres.shapes.OVAL, { x: 9.15, y: y + 0.05, w: 0.5, h: 0.5, fill: { color: pc[i] }, line: { color: pc[i] }, objectName: "num" });
    text(s, String(i + 1), { x: 9.15, y: y + 0.05, w: 0.5, h: 0.5, fontSize: 14, bold: true, color: H.white, align: "center", valign: "middle" });
    text(s, demo[i][0], { x: 9.8, y, w: 2.9, h: 0.4, fontSize: 16, bold: true });
    text(s, demo[i][1], { x: 9.8, y: y + 0.4, w: 2.9, h: 0.4, fontSize: 13, color: H.muted });
  }
  s.addNotes("Pour insérer la vidéo : supprimer le cadre sombre, puis Insertion, Vidéo, Ce périphérique, et choisir le fichier MP4. Scénario conseillé, environ 2 minutes : 1. analyse de chatgpt.com avec capture et texte, verdict légitime et explication ; 2. analyse du clone ChatGPT, verdict phishing et pipeline ; 3. une URL seule, pour montrer la fusion adaptative à deux modèles ; 4. la page Rapports.");

  // =========================================================== 26. Conclusion
  pres.addSection({ title: "Conclusion" });
  s = content("Conclusion, limites et perspectives", "Un système complet, déployé, dont chaque paramètre est ajusté en validation", "Conclusion");
  const cols = [["Réalisé", H.teal, ["4 modèles comparés et choisis en validation", "Fusion hiérarchique a, b, α ajustés", "Seuil par mode, couche de réputation", "Biais des textes courts détecté et corrigé", "API FastAPI + interface, dans Docker"]],
    ["Limites", H.red, ["Pas de jeu aligné URL + capture + texte", "Seuil du mode complet non validé", "Phish360 presque uniquement en anglais", "Pages bancaires légitimes rares (texte)"]],
    ["Perspectives", H.violet, ["Collecter un jeu aligné à 3 modalités", "Calibrer les scores (Platt, isotonique)", "Données multilingues, OCR des captures", "Extension de navigateur"]]];
  for (let i = 0; i < 3; i++) {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.75, 3.85, 4.9);
    s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: 1.98, w: 0.36, h: 0.36, fill: { color: cols[i][1] }, line: { color: cols[i][1] }, objectName: "dot" });
    text(s, cols[i][0], { x: x + 0.8, y: 1.9, w: 2.9, h: 0.5, fontSize: 20, bold: true, valign: "middle" });
    text(s, cols[i][2].map((t, j, arr) => ({ text: t, options: { bullet: true, breakLine: j < arr.length - 1 } })), { x: x + 0.3, y: 2.65, w: 3.35, h: 3.8, fontSize: 16, paraSpaceAfter: 10 });
  }
  s.addNotes("En résumé, nous avons construit un système complet : quatre modèles choisis par comparaison, une fusion hiérarchique dont les poids et les seuils sont ajustés en validation, et une application déployée dans Docker. Nous avons aussi détecté et corrigé un biais du modèle de texte sur les textes courts. Les limites : aucun jeu ne contient les trois modalités d'une même page, donc le seuil du mode complet n'est pas validé ; Phish360 est presque uniquement en anglais ; et les pages bancaires légitimes y sont rares. Perspectives : un jeu aligné, la calibration des scores, des données multilingues avec OCR, et une extension de navigateur.");

  // =========================================================== 27. Thanks
  s = pres.addSlide({ masterName: "END_DARK", sectionTitle: "Conclusion" });
  s.addText("Merci pour votre attention", { placeholder: "title" });
  s.addText("Questions et discussion", { placeholder: "body" });
  text(s, "PHISHGUARD AI", { x: 0.8, y: 1.75, w: 6, h: 0.4, fontSize: 16, bold: true, color: "9BE3D8", charSpacing: 2 });
  names(s);
  await orbit(s);
  s.addNotes("Merci pour votre attention. Nous sommes disponibles pour vos questions.");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("written", OUT);
})().catch((e) => { console.error(e); process.exit(1); });
