# Texte d'oral pour "presentation 2.pptx" : (numéro, titre, durée, [paragraphes])
SPEECH = [
 (1, "PhishGuard AI", "30 s", [
  "Bonjour à tous. Nous sommes Ines Dabbebi et Syrine Hamdouni, et nous allons vous présenter notre projet, PhishGuard AI, encadré par Sawsen Jalel et Med Nadjib Mehdi Ben Daoud.",
  "PhishGuard AI détecte les pages de phishing en regardant trois choses à la fois : l'adresse de la page (l'URL), son apparence (la capture d'écran) et son contenu (le texte)."]),
 (2, "Plan de la présentation", "30 s", [
  "Notre présentation suit six parties. D'abord l'introduction, puis les données, puis les modèles, un par type d'information. Ensuite la fusion, c'est-à-dire comment on combine les modèles. Puis le déploiement de l'application, et enfin une démonstration et notre conclusion.",
  "À chaque étape, nos choix sont justifiés par une comparaison."]),
 (3, "Partie 1 · Introduction", "5 s", [
  "Commençons par l'introduction."]),
 (4, "1.1 Le phishing, une menace qui évolue", "1 min", [
  "Le phishing, c'est un faux site qui imite un service connu : une banque, une messagerie ou même un outil d'IA. Le but est de pousser l'utilisateur à taper son mot de passe ou ses données.",
  "L'attaque se passe en trois temps : la victime reçoit un lien piégé, elle arrive sur un faux site qui ressemble au vrai, et ses identifiants sont récupérés par l'attaquant.",
  "Les conséquences sont graves : comptes volés, fraude financière, fuite de données. Et le problème, c'est que les attaquants changent sans cesse de nom de domaine."]),
 (5, "1.2 Problématique", "45 s", [
  "Les méthodes classiques ne voient qu'une partie de la page. Les listes noires ne connaissent pas les nouvelles adresses. Un modèle qui lit seulement l'URL ignore l'apparence de la page. Un modèle qui regarde seulement l'image ne lit ni l'URL ni le texte. Et un modèle qui lit seulement le texte ne voit pas le vrai domaine.",
  "D'où notre question : comment combiner l'URL, la capture et le texte d'une page pour détecter le phishing, même quand une de ces trois informations manque ?"]),
 (6, "1.3 Solution proposée : PhishGuard AI", "45 s", [
  "Notre solution : un modèle spécialisé pour chaque source, puis une fusion de leurs avis. Nous avons quatre modèles : deux pour l'URL, un pour la capture et un pour le texte.",
  "La fusion s'adapte aux informations disponibles, et le système ne donne pas seulement un verdict, phishing ou légitime : il explique aussi pourquoi.",
  "Notre démarche suit quatre étapes : concevoir les modèles, les fusionner, les évaluer correctement, puis les déployer dans une application."]),
 (7, "1.4 Architecture globale", "1 min", [
  "Voici l'architecture complète. À gauche, les trois entrées : URL, capture et texte. Elles passent dans quatre modèles.",
  "Les modèles sont regroupés en deux branches, selon le jeu de données qui a servi à les entraîner. La branche Zenodo combine l'URL et la capture, avec le poids a. La branche Phish360 combine l'URL et le texte, avec le poids b.",
  "Puis la fusion finale fait la moyenne des deux branches, avec le poids alpha, et compare le score à un seuil. Une couche de réputation vérifie aussi l'URL.",
  "Point important : si une information manque, son modèle est simplement retiré du calcul. On ne la remplace jamais par zéro, car zéro voudrait dire « sûrement légitime »."]),
 (8, "Partie 2 · Données et partitionnement", "5 s", [
  "Passons maintenant aux données."]),
 (9, "2.1 Deux jeux de données complémentaires", "45 s", [
  "Nous utilisons deux jeux de données. Zenodo contient 60 000 URL et 12 932 paires URL plus capture d'écran. Phish360 contient 10 748 pages avec leur URL et leur texte.",
  "Le point clé : aucun des deux ne contient en même temps l'URL, la capture et le texte d'une même page. C'est pour cette raison que la fusion se fait en deux branches, une par jeu de données."]),
 (10, "2.2 Découpage train / validation / test", "1 min 15", [
  "Nous avons découpé les données en trois parties. 70 % pour l'entraînement : le modèle apprend. 10 % pour la validation : on choisit le meilleur modèle, les poids et les seuils. 20 % pour le test : on mesure le résultat une seule fois, à la fin.",
  "Ce découpage est fait par domaine, pas ligne par ligne. Pourquoi ? Si deux pages du même site se retrouvent dans l'entraînement et dans le test, le modèle reconnaît le site au lieu d'apprendre le phishing, et les scores sont faussement bons.",
  "Concrètement, chaque domaine est envoyé dans une seule partie grâce à une fonction de hachage : aucun domaine n'est commun entre les parties. Nous avons aussi retiré 2 819 images en double."]),
 (11, "2.3 Préparation des données avec Spark", "1 min", [
  "La préparation est faite avec Spark, en six étapes : chargement des fichiers, nettoyage et suppression des doublons, vérification des étiquettes, calcul des variables, contrôle anti-fuite, puis découpage par domaine. Entre les étapes, les résultats sont sauvegardés au format Parquet.",
  "Spark tourne en mode local, car nos données font moins d'un gigaoctet : pas besoin d'un cluster. Et chaque modèle est enregistré comme un pipeline complet : le même traitement est appliqué pendant l'entraînement et dans l'application."]),
 (12, "Partie 3 · Modèles par modalité", "5 s", [
  "Voyons maintenant les modèles, un par type d'information."]),
 (13, "3.1 URL (Zenodo) : pourquoi le GBT", "1 min", [
  "Pour l'URL, nous avons comparé trois algorithmes : la régression logistique, la forêt aléatoire et le GBT, c'est-à-dire des arbres de décision construits les uns après les autres, chacun corrigeant les erreurs du précédent.",
  "Le GBT donne le meilleur score F1 en validation, avec les deux jeux de variables testés. Il capte bien les liens entre variables, par exemple un domaine à la fois long et rempli de chiffres.",
  "Sur le test, avec 15 380 URL, il obtient un F1 de 0,824 et une AUC de 0,941. Ce modèle regarde seulement le début de l'URL, le nom de domaine ; le reste de l'URL est confié au deuxième modèle."]),
 (14, "3.2 URL (Phish360) : même choix, autre jeu", "45 s", [
  "Pourquoi un deuxième modèle URL ? Parce que le premier ne voit que le domaine. Celui-ci lit l'URL complète, avec 10 variables simples : la longueur, le nombre de points, de tirets, de chiffres, de barres obliques, la présence d'un arobase, de paramètres, ou du HTTPS.",
  "Ici aussi, le GBT est le meilleur en validation. Son seuil de 0,40 a été choisi en validation. Sur le test, il obtient un F1 de 0,772 et une AUC de 0,887."]),
 (15, "3.3 Capture : modèle MobileNetV3-Small", "1 min", [
  "Pour la capture d'écran, nous utilisons MobileNetV3-Small, un réseau de neurones pour les images.",
  "Trois raisons à ce choix. Il est déjà pré-entraîné sur des millions d'images, ImageNet : il apprend donc bien même avec peu de captures. Il est très léger, avec 2,5 millions de paramètres. Et il est rapide, même sans carte graphique.",
  "Sur le test, avec 2 558 captures, il obtient une AUC de 0,935. Sa précision est de 0,844 : quand il dit « phishing », il a raison dans 84 % des cas. Son rappel est de 0,680 : il retrouve 68 % des pages de phishing."]),
 (16, "3.4 Texte : TF-IDF + régression logistique", "1 min", [
  "Pour le texte, nous utilisons TF-IDF avec une régression logistique. TF-IDF transforme le texte en une liste de mots avec leur importance, et la régression logistique décide à partir de ces mots.",
  "C'est le meilleur de nos quatre modèles, et il est explicable : on peut voir quels mots poussent vers le phishing.",
  "Nous avons corrigé un défaut : la première version jugeait presque tout texte court comme suspect. Nous l'avons réentraînée avec des extraits courts des deux classes. Sur le test, avec 1 482 pages, elle obtient une AUC de 0,991 et un F1 de 0,957."]),
 (17, "3.5 Synthèse des quatre modèles", "45 s", [
  "Voici les quatre modèles, chacun mesuré une seule fois sur son jeu de test.",
  "Ce qu'il faut retenir : aucun modèle n'est bon partout. L'URL est très précise, mais elle rate une partie du phishing. L'image rattrape certains cas. Et le texte est le plus fort, quand il est disponible. C'est exactement pour cela que nous avons besoin de la fusion."]),
 (18, "Partie 4 · Fusion multimodale", "5 s", [
  "Justement, passons à la fusion."]),
 (19, "4.1 Principe de la fusion", "1 min 15", [
  "Chaque modèle donne un score entre 0 et 1 : proche de 0, la page semble légitime ; proche de 1, elle semble du phishing.",
  "La fusion se fait en deux étapes. Première étape, deux branches. Branche Zenodo : 45 % pour l'URL domaine et 55 % pour la capture. Branche Phish360 : 5 % pour l'URL complète et 95 % pour le texte. Deuxième étape, le score final est la moyenne des deux branches, puis on le compare au seuil : au-dessus, c'est du phishing ; en dessous, c'est légitime.",
  "Nous avons choisi une moyenne pondérée car elle est simple, explicable, et c'est elle qui donne les meilleurs résultats en test parmi quatre méthodes comparées. Et si une source manque, son modèle est retiré et les poids sont recalculés."]),
 (20, "4.2 Choix des poids et des seuils", "1 min 15", [
  "Comment avons-nous trouvé ces poids ? Pas au hasard. Pour chaque poids, nous avons essayé 21 valeurs, de 0 à 1. Pour chacune, nous avons calculé le score fusionné sur les données de validation, jamais sur le test. Puis nous avons gardé la valeur qui sépare le mieux phishing et légitime, c'est-à-dire la meilleure AUC.",
  "Pour a, le meilleur mélange atteint 0,979, mieux que l'URL seule ou la capture seule. Pour b, il atteint 0,991, un peu mieux que le texte seul. Le poids alpha a été choisi de la même façon.",
  "Attention : b égal à 0,05 ne veut pas dire que le texte décide à 95 % du score final. Comme sa branche compte pour moitié, le texte pèse en réalité environ 47 %.",
  "Enfin, le seuil de décision dépend des informations disponibles : par exemple 0,64 avec l'URL seule et 0,36 quand on a tout. Il est choisi pour détecter le maximum de phishing avec au plus 5 % de fausses alertes."]),
 (21, "Partie 5 · Déploiement", "5 s", [
  "Voyons maintenant comment le système est déployé."]),
 (22, "5.1 Architecture logicielle", "1 min", [
  "Tout le système tourne dans un seul conteneur Docker. Les modèles sont chargés une seule fois, au démarrage, pour que chaque analyse soit rapide.",
  "L'utilisateur passe par une interface web. Elle envoie la demande à une API FastAPI, qui vérifie les données reçues. Ensuite, le moteur du modèle prépare les entrées, lance les quatre modèles, fait la fusion et applique la vérification de réputation.",
  "L'API propose cinq routes, par exemple /predict/url pour analyser une URL seule, et /predict/final pour la fusion complète. On lance tout avec une seule commande : docker compose up."]),
 (23, "5.2 Interface : une explication transparente", "45 s", [
  "Notre objectif : ne pas donner seulement un verdict, mais une explication.",
  "L'interface a quatre parties. L'analyse, où l'on donne l'URL, la capture et le texte. Le résultat, avec le score, le seuil et le niveau de confiance. L'explication, qui montre le score et le poids de chaque modèle. Et les rapports, avec les métriques, les seuils et les limites.",
  "Ainsi, l'utilisateur comprend pourquoi une page est jugée dangereuse."]),
 (24, "Partie 6 · Démonstration et conclusion", "5 s", [
  "Place maintenant à la démonstration."]),
 (25, "6.1 Démonstration vidéo", "2 min 10 s (vidéo)", [
  "Pour la démonstration, nous utilisons une boutique en ligne fictive, Horizon Books. Nous testons sa vraie page, puis une copie de phishing.",
  "D'abord, la page légitime : nous donnons l'URL, la capture d'écran et le texte de la page. Les quatre modèles sont actifs. Le score final est de 4 %, bien sous le seuil de 36 % : le site est jugé légitime. Le pipeline montre que les quatre modèles sont d'accord.",
  "Ensuite, nous montrons le tableau de bord et les rapports : l'historique des analyses, les métriques de chaque modèle et les poids de la fusion.",
  "Puis nous analysons la copie de phishing avec la même URL. Seuls la capture et le texte changent : le texte dit « votre commande est bloquée, confirmez vos informations de paiement ». Le score monte à 48 %, au-dessus du seuil : phishing. Le modèle d'URL ne voit rien d'anormal, mais la capture et le texte le détectent.",
  "Enfin, nous mettons la copie sur un faux domaine, horizonbooks-orders.com. Le modèle d'URL devient lui aussi suspect et le score atteint 62 % : phishing probable, avec une confiance élevée."]),
 (26, "6.2 Conclusion, limites et perspectives", "1 min", [
  "Pour conclure : nous avons réalisé un système complet. Quatre modèles comparés et choisis en validation, une fusion en deux branches avec des poids ajustés, un seuil par mode, un défaut du modèle texte détecté et corrigé, et une application déployée dans Docker.",
  "Notre travail a aussi des limites. Il n'existe pas de jeu de données qui réunit l'URL, la capture et le texte d'une même page, donc le seuil du mode complet n'a pas pu être validé. Et nos textes sont presque tous en anglais.",
  "Comme perspectives : collecter un jeu de données complet avec les trois informations, ajouter d'autres langues, lire le texte dans les captures, et créer une extension de navigateur."]),
 (27, "Merci pour votre attention", "10 s", [
  "Merci pour votre attention. Nous sommes à votre disposition pour répondre à vos questions."]),
]

GLOSSARY = [
 ("Précision", "Parmi les pages que le modèle déclare « phishing », la part qui en est vraiment."),
 ("Rappel", "Parmi toutes les vraies pages de phishing, la part que le modèle retrouve."),
 ("F1", "Une note unique qui combine précision et rappel (entre 0 et 1)."),
 ("AUC (ROC-AUC)", "Mesure si le modèle donne un score plus élevé au phishing qu'au légitime : 1 = parfait, 0,5 = au hasard."),
 ("Seuil", "Le score à partir duquel on dit « phishing »."),
 ("Validation / test", "La validation sert à faire les choix ; le test sert à mesurer le résultat final, une seule fois."),
 ("GBT", "Des arbres de décision construits les uns après les autres, chacun corrige les erreurs du précédent."),
 ("TF-IDF", "Transforme un texte en liste de mots avec leur importance."),
 ("Fusion tardive", "Chaque modèle donne son score, puis on combine les scores à la fin."),
]
