# PhishGuard AI — Détection multimodale du phishing

Projet de fin d'études Big Data & Deep Learning.

**Réalisé par :** Ines Dabbebi · Syrine Hamdouni
**Encadré par :** Sawsen Jalel · Med Nadjib Mehdi Ben Daoud

---

## Le projet en bref

Le phishing consiste à imiter un service de confiance (banque, messagerie, outil d'IA) pour voler les identifiants ou les données d'un utilisateur. Les méthodes classiques ne voient qu'une partie de la page : les listes noires ne connaissent pas les nouvelles adresses, un modèle d'URL ignore l'apparence, un modèle d'image ne lit pas le texte, et un modèle de texte ne voit pas le vrai domaine.

**Problématique :** comment combiner l'URL, la capture d'écran et le texte d'une page pour détecter le phishing, même lorsque l'une de ces informations est absente ?

**Notre solution :** PhishGuard AI analyse chaque source avec un modèle spécialisé, puis combine leurs scores par une **fusion tardive hiérarchique**. Le système renvoie un verdict (légitime ou phishing), le score de chaque modèle, son poids et une explication en français.

```
            URL ──────────┬──────────────────────────┐
                          ▼                          ▼
   Capture ─► MobileNetV3   GBT URL domaine     GBT URL lexicale   TF-IDF + LR ◄─ Texte
                 └──── Branche Zenodo ────┘      └──── Branche Phish360 ────┘
                     a·URL + (1−a)·capture          b·URL + (1−b)·texte
                              └──────── Fusion finale (α) ────────┘
                                              ▼
                                   Verdict + explication
```

## Les quatre modèles

| Modèle | Entrée | Données | Test n | ROC-AUC | F1 | Précision | Rappel |
|---|---|---|---:|---:|---:|---:|---:|
| GBT · URL domaine (Spark MLlib) | origine de l'URL, 12 variables | Zenodo | 15 380 | 0,941 | 0,824 | 0,969 | 0,717 |
| MobileNetV3-Small (PyTorch) | capture d'écran 224×224 | Zenodo | 2 558 | 0,935 | 0,753 | 0,844 | 0,680 |
| GBT · URL lexicale (Spark MLlib) | URL complète, 10 variables | Phish360 | 1 487 | 0,887 | 0,772 | 0,748 | 0,798 |
| TF-IDF + régression logistique (Spark MLlib) | texte de la page | Phish360 | 1 482 | **0,991** | **0,957** | 0,971 | 0,942 |

Chaque modèle a été choisi après comparaison avec d'autres candidats, sur la validation. Le test n'est utilisé qu'une seule fois.

## La fusion

- **Branche Zenodo** = a · URL domaine + (1 − a) · capture, avec **a = 0,45**
- **Branche Phish360** = b · URL lexicale + (1 − b) · texte, avec **b = 0,05**
- **Score final** = α · Zenodo + (1 − α) · Phish360, avec **α = 0,5**

Chaque poids a été choisi en testant 21 valeurs de 0 à 1 sur la validation (meilleure AUC). Une modalité absente est exclue et les poids restants sont renormalisés. Le seuil de décision dépend des informations disponibles (0,64 avec l'URL seule, 0,36 avec tout), avec au plus 5 % de fausses alertes. Un texte court voit son poids réduit, et une couche de réputation complète les modèles d'URL.

## Données

| Jeu | Contenu | Utilisation |
|---|---|---|
| **Zenodo V2.0** | 60 000 URL, 21 311 captures, 12 932 paires URL + capture | Modèle URL domaine, modèle capture, poids a |
| **Phish360** | 10 748 pages (URL + HTML + texte) | Modèle URL lexicale, modèle texte, poids b |

Découpage 70 / 10 / 20 **par domaine enregistrable** (aucun domaine commun entre train, validation et test) et suppression de 2 819 images en double.

> Les données brutes (dossier `image/`, fichiers `Phish360_*.parquet` et jeux Phish360 préparés) ne sont pas dans ce dépôt car elles dépassent les limites de GitHub. Il faut les placer aux mêmes chemins pour relancer les notebooks. Les modèles entraînés, eux, sont inclus : l'application fonctionne sans les données brutes.

## Organisation du dépôt

| Dossier / fichier | Contenu |
|---|---|
| `Zenodo_dataset_notebook00` → `03` | Association URL ↔ capture, préparation Spark, modèle URL, modèle capture |
| `Phish360_cleaning_notebook04`, `phish360-notebook05`, `06` | Préparation Phish360, modèle URL lexicale, modèle texte |
| `notebook07`, `08`, `09`, `10`, `11` | Intégration des deux jeux, fusion, évaluation finale, tests de l'API, URL en direct |
| `phishing_backend_test/` | **Application déployée** : API FastAPI, moteur d'inférence, Docker, scripts d'entraînement et d'ajustement de la fusion |
| `model_results/` | Modèles URL Zenodo et MobileNetV3, avec leurs métriques |
| `phish360_output/models/` | Modèles URL lexicale et texte (v2) |
| `hierarchical_fusion_output/` | Configuration de la fusion (a, b, α, seuils) et rapport d'ajustement |
| `final_evaluation_output/` | Figures et tableaux d'évaluation |
| `index (3).html` | Interface web |
| `exemples_test/` | Pages d'exemple (légitime et phishing) pour tester l'application |
| `rapport_technique/`, `PhishGuard_AI_Dossier_technique_complet.pdf` | Dossier technique détaillé, avec un guide de chaque fichier |

## Lancer l'application

Prérequis : Docker Desktop.

```bash
cd phishing_backend_test
docker compose up -d --build
```

Puis ouvrir **http://127.0.0.1:8001** dans le navigateur.

- `http://127.0.0.1:8001/health` : état des 4 modèles
- `http://127.0.0.1:8001/docs` : documentation de l'API (Swagger)

Arrêter : `docker compose stop` · Relancer : `docker compose up -d`

## Technologies

Python 3.12 · Apache Spark (PySpark 4.3, MLlib) · PyTorch / torchvision · FastAPI · Docker · pandas · scikit-learn · HTML / CSS / JavaScript

## Limites et perspectives

- Aucun jeu ne contient l'URL, la capture et le texte d'une même page : le seuil du mode complet n'a pas pu être validé.
- Les scores ne sont pas calibrés, et Phish360 est presque entièrement en anglais.
- Perspectives : jeu de données aligné sur les trois modalités, calibration des scores, données multilingues, OCR des captures, extension de navigateur.
