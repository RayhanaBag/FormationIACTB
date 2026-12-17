# Synthèse pour la présentation (base des 5 slides, à produire ultérieurement)

Tous les chiffres ci-dessous proviennent d'exécutions réelles du 17/12/2026 (`dvc repro`, 66 tests réussis). Les sources détaillées sont indiquées entre parenthèses.

## 1. Le besoin et ce que les données permettent d'observer

- Objectif : proposer au conseiller **3 à 5 associations distinctes**, chacune avec un poste et une explication. C'est une aide à la décision, sans affectation automatique.
- Une orientation historique = **proposition du conseiller + accord du bénévole** ; elle ne prouve pas que la mission a été réalisée.
- Données : 911 bénévoles, 158 associations (102 avec au moins un poste), 277 postes, 1 749 orientations (= 1 705 couples bénévole-association-année, 878 décisions), de 2022 à 2026.
- Il n'existe **ni refus, ni liste présentée, ni historique de disponibilité**. Une association non choisie est « non observée », pas « rejetée ».

## 2. Pipeline de données fiable et reproductible

- Bronze → Silver → Gold, avec SHA-256 par fichier et par ligne et un `batch_id` déterministe ; **aucune donnée source modifiée**.
- Reproduction vérifiée : les CSV régénérés sont identiques à l'octet près à l'archive. Deux anomalies techniques ont été corrigées (fins de ligne Windows, horodatage du manifeste), ce qui rend les exécutions successives identiques.
- Qualité : **123 contrôles, 0 échec bloquant** ; 4 relations clés vérifiées (0 anomalie) ; 11 référentiels vérifiés (16 modes officiels, code âge `003` ambigu préservé) (`reports/05`).
- Versionnement : Git (code, docs) + **DVC local** (données) ; pipeline de 6 étapes ; `dvc status` à jour ; aucune donnée envoyée à l'extérieur.

## 3. Gold canonique et features

- 3 tables : 915 contextes de décision, 1 705 positifs, **92 922 candidats non étiquetés** (911 bénévoles × 102 associations).
- **71 features documentées** : source, formule, usage et risque de fuite pour chacune (`docs/dictionnaires/dictionnaire_features.md`).
- Signal confirmé : 99 % des couples orientés ont un poste du type souhaité, contre 22 % des candidats.
- Règles métier appliquées :
  - aucune exclusion ;
  - permis déduit du véhicule pour 16 personnes, avec trace de l'inférence ;
  - département `31` utilisé comme indice, l'inconnu restant neutre (64 % des bénévoles) ;
  - aucune distance ni date inventée.
- Non calculable, et signalé comme tel : affinité domaine/public (aucun souhait recueilli) et disponibilité réelle.

## 4. Baseline explicable et résultats

- Score = type + mode (même poids) + 0,5 × compatibilité mobilité + 0,5 × même département (+ 0,25 × statut actif, en production seulement), puis pénalité de domaine répété. **Hypothèses expérimentales**, configurables (`configs/ranking.yaml`).
- Production : 911 listes de 5 associations distinctes, couvrant 51 des 53 associations actives, avec 4,4 domaines différents par liste. Les 5 associations les plus proposées ne représentent que 31 % des recommandations, contre 44 % des orientations historiques.
- Évaluation temporelle (train 2022-24, validation 2025, test 2026, découpée par bénévole) :

| Test 2026 (126 décisions) | Recall@5 [IC95] | Couverture |
|---|---:|---:|
| **Baseline retenue (type + mode + mobilité)** | **32,3 %** [25,6 ; 39,2] | 95 % |
| Référence popularité (train) | 54,2 % [47,1 ; 61,1] | 5 % |
| Diagnostic « statut snapshot » (fuite) | 45,4 % [38,6 ; 52,4] | 67 % |
| Hasard | 4,9 % | — |

- Lecture :
  - la baseline fait 6 à 7 fois mieux que le hasard tout en restant personnalisée ;
  - la popularité propose les 5 mêmes associations à tout le monde ;
  - le statut du 09/10/2026 est une **fuite** prouvée : 81 % des positifs pointent vers une association encore active en train, contre 98 % en test.
- **Ces résultats sont expérimentaux et historiques, pas des performances de production.**

## 5. Limites et prochaines étapes

- Limites :
  - beaucoup d'ex aequo (signaux binaires peu nombreux), affichés au conseiller ;
  - pondérations non calibrées ;
  - catalogue anachronique ;
  - échantillons de validation et de test modestes.
- Prochaines étapes :
  1. instrumenter l'intranet (listes affichées, retraits motivés, accord ou refus) ;
  2. historiser l'ouverture des postes ;
  3. recueillir les souhaits de domaine et de public et le lieu de mission ;
  4. faire revoir les listes par les conseillers ;
  5. lancer des challengers supervisés une fois des négatifs observés disponibles.
- Décisions à valider avec le CTB :
  - poids relatifs des critères ;
  - catalogue de production (associations inactives) ;
  - arbitrage entre fidélité aux choix passés et couverture des partenaires.

## Visuels disponibles pour les slides

- Schéma d'architecture : `docs/architecture/architecture.md` (Mermaid).
- Graphique Recall@5 sur le test, avec IC : `notebooks/04_evaluation_ranking.ipynb`.
- Graphique de l'effet de récence (part de positifs actifs au snapshot par année) : `notebooks/03_feature_engineering.ipynb`.
- Exemple réel de liste expliquée : `outputs/exemples_classement.md`.
