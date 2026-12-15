"""Rewrite the fusion part (slides 18-24) of Analyse_valeurs_reelles in simpler words.
Layout untouched: each paragraph keeps its first run's formatting."""
import os, re, sys
from xml.sax.saxutils import escape

X = sys.argv[1]
sl = lambda n: os.path.join(X, "ppt", "slides", f"slide{n}.xml")
PARA = re.compile(r"<a:p>.*?</a:p>", re.S)
TXT = re.compile(r"<a:t>([^<]*)</a:t>")


def unesc(t):
    return t.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def set_para(n, old, new):
    s = open(sl(n), encoding="utf-8").read()
    hits = [m for m in PARA.finditer(s) if unesc("".join(TXT.findall(m.group(0)))) == old]
    assert len(hits) == 1, (n, old, len(hits))
    m = hits[0]; p = m.group(0); runs = TXT.findall(p)
    first = unesc(runs[0])
    if len(runs) > 1 and new.startswith(first) and old.startswith(first):
        vals = [first, new[len(first):]] + [""] * (len(runs) - 2)      # keep the number run (e.g. "4.1   ")
    else:
        vals = [new] + [""] * (len(runs) - 1)
    it = iter(vals)
    p2 = TXT.sub(lambda _: "<a:t>" + escape(next(it)) + "</a:t>", p)
    open(sl(n), "w", encoding="utf-8").write(s[:m.start()] + p2 + s[m.end():])


T = {  # title changes, also mirrored on the divider (slide 18)
    "4.1": ("Quelle stratégie de fusion ?", "Comment combiner les modèles ?"),
    "4.2": ("Fusion tardive hiérarchique", "Le principe : 3 moyennes pondérées"),
    "4.3": ("Rôle de a, b et α", "a, b, α : qui pèse combien ?"),
    "4.4": ("Choix de a, b et α en validation", "Comment a, b et α sont choisis"),
    "4.5": ("Un seuil par mode d'analyse", "Quand dire « phishing » ?"),
    "4.6": ("Deux garde-fous après la fusion", "Deux règles de sécurité en plus"),
}
for k, (o, nw) in T.items():
    n = 19 + list(T).index(k)
    set_para(n, f"{k}   {o}", f"{k}   {nw}")
    set_para(18, f"{k}    {o}", f"{k}    {nw}")

E = {
    19: [
        ("Comparaison sur les jeux de test, poids et seuils choisis en validation", "Trois façons de mélanger les avis des modèles : on garde la plus simple qui marche le mieux"),
        ("Early fusion", "Fusion précoce"), ("Late fusion pondérée", "Moyenne pondérée"),
        ("Combine", "On mélange"), ("les variables", "les données brutes"),
        ("les scores (méta-modèle)", "les scores, via un 2e modèle"), ("les scores (poids)", "les scores, avec des poids"),
        ("Données alignées", "Sources alignées ?"), ("requises", "oui"), ("requises par paire", "oui, par paire"), ("non requises", "non"),
        ("Modalité absente", "Si une source manque"), ("oui : un poids par modèle", "oui"), ("impossible", "bloqué"), ("renormalisation", "on l'ignore"),
        ("Interprétable", "Explicable ?"), ("moyennement", "moyen"),
        ("Choix : late fusion pondérée, hiérarchique", "Notre choix : la moyenne pondérée"),
        ("Meilleure AUC dans les deux modes", "Meilleur résultat dans les deux cas (graphique)"),
        ("Fonctionne sans dataset aligné à 3 modalités", "Pas besoin d'un jeu avec URL + capture + texte"),
        ("Gère une modalité manquante sans réentraîner", "Si une source manque, on l'ignore simplement"),
        ("Pondérée ajustée", "Moyenne pondérée"),
    ],
    20: [
        ("Trois moyennes pondérées : une par jeu de données, puis une fusion finale", "Chaque jeu de données donne un avis, puis on fait la moyenne des deux avis"),
        ("Poids effectifs", "Poids réel de chaque modèle"),
        ("Modalité absente", "Si une source manque"),
        ("Exclue du calcul, poids renormalisés. Jamais remplacée par 0, qui voudrait dire « sûrement légitime ».",
         "On la retire et son poids va aux autres. Jamais 0, qui voudrait dire « sûrement légitime »."),
        ("Pourquoi hiérarchique ?", "Pourquoi deux étages ?"),
        ("Chaque poids est ajusté sur le seul jeu qui contient ses deux modèles.", "Aucun jeu n'a les 4 modèles : chaque poids est réglé sur le jeu qui contient ses deux modèles."),
    ],
    21: [
        ("Chaque coefficient dit quelle part de la décision revient à chacun des deux avis qu'il combine", "Chaque poids dit combien on fait confiance au premier modèle par rapport au second"),
        ("URL seule AUC 0,948, capture seule 0,925, les deux mélangées 0,979 (+0,031) : erreurs différentes, presque 50/50.",
         "URL (0,948) et capture (0,925) ont le même niveau mais pas les mêmes erreurs : presque 50/50."),
        ("Texte 0,989 contre URL 0,889 : seulement dans sa branche. Score final : texte ≈ 47 %, URL ≈ 53 %.",
         "Le texte (0,989) est bien plus fiable que l'URL lexicale (0,889). Au final, il pèse ≈ 47 %."),
        ("Deux branches indépendantes et de niveau comparable : elles comptent autant dans le score final.",
         "Les deux branches ont un niveau proche : elles comptent autant (50/50)."),
        ("Lecture : poids proche de 1, le premier avis domine ; proche de 0, le second domine ; 0,5, égalité.",
         "Lecture : poids proche de 1 → le 1er modèle décide ; proche de 0 → le 2e ; 0,5 → égalité."),
        ("a : URL domaine face à la capture (branche Zenodo)", "a : URL domaine face à la capture"),
        ("b : URL lexicale face au texte (branche Phish360)", "b : URL lexicale face au texte"),
        ("α : branche Zenodo face à branche Phish360", "α : branche Zenodo face à Phish360"),
        ("URL domaine 78 % · capture 76 % (capture 6.2)", "URL domaine 78 % · capture 76 %"),
        ("b passe de 0,05 à 0,08 : texte court (528 car.)", "texte court (528 car.) : b passe de 0,05 à 0,08"),
    ],
    22: [
        ("Recherche sur grille de 0 à 1 (pas 0,05) : on garde la valeur qui maximise la ROC-AUC de validation",
         "On essaie toutes les valeurs de 0 à 1 et on garde celle qui sépare le mieux phishing et légitime"),
        ("+0,031 sur l'URL seule · plateau 0,40–0,65", "Mélanger bat l'URL seule (+0,031)"),
        ("+0,002 sur le texte seul · plateau 0,05–0,35", "Courbe plate jusqu'à 0,35 : choix stable"),
        ("+0,032 sur la meilleure URL · jeux à poids égal", "Mélanger bat chaque URL seule (+0,032)"),
        ("Comment lire : à 0 seul le 2e avis compte, à 1 seul le 1er ; un sommet plus haut que les extrémités prouve que combiner aide.",
         "Comment lire : aux bords, un seul modèle ; le point le plus haut est le meilleur mélange, et il dépasse les deux bords."),
    ],
    23: [
        ("Règle : rappel maximal avec au plus 5 % de fausses alertes en validation",
         "Le seuil est le score à partir duquel on dit « phishing » : il change selon les sources"),
        ("* Complet = moyenne des deux seuils voisins : aucun jeu ne contient les 4 modèles, seuil non validé.",
         "* Complet : moyenne des deux seuils voisins (aucun jeu n'a les 4 sources)."),
        ("Pourquoi pas maximiser le F1 ? Il choisit des seuils extrêmes qui signalent presque tout : inacceptable pour un filtre.",
         "Règle : attraper le plus de phishing avec au plus 5 % de fausses alertes."),
        ("Les scores fusionnés ne sont pas calibrés : un seuil unique à 0,5 rate 84 % du phishing en mode URL + capture. En mode URL seule, la règle privilégie la précision : l'URL seule reste un avis indicatif.",
         "Avec un seuil unique de 0,5, on raterait 84 % du phishing en mode URL + capture. Un seuil adapté à chaque mode corrige ce problème."),
        ("Seuil ajusté + réputation", "Seuil adapté"),
    ],
    24: [
        ("Des règles explicables, ajoutées pour les erreurs observées en conditions réelles", "Ajoutées après des erreurs observées sur de vrais sites"),
        ("Couche de réputation de l'URL", "Réputation de l'URL"),
        ("Domaines de confiance : score plafonné", "Site connu (google.com…) : score plafonné"),
        ("Marque citée hors de son domaine (paypal-…verify.com)", "Marque dans un faux domaine (paypal-…verify.com)"),
        ("IP brute, « @ », punycode, extension suspecte", "Adresse IP, « @ », caractères trompeurs"),
        ("Hôte sans extension (https://google)", "Adresse sans extension (https://google)"),
        ("Fiabilité des textes courts", "Textes trop courts"),
        ("Sous 1 000 caractères, trop peu de mots pour juger : le poids du texte est réduit.",
         "Moins de 1 000 caractères, c'est trop peu de mots : on fait moins confiance au texte."),
        ("plancher et longueur choisis en validation (fit_text_reliability.py)", "r = confiance dans le texte · n = nombre de caractères"),
    ],
}
for n, pairs in E.items():
    for o, nw in pairs:
        set_para(n, o, nw)
print("simplified")
