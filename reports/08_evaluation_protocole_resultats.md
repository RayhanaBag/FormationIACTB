# CTB — 08. Validation, split et évaluation de la baseline

**Code :** `src/ctb/evaluation/` · **Exécution :** `scripts/evaluate_baseline.py` · **Résultats :** `reports/evaluation/resultats_evaluation.json`, `metriques.csv` · **Notebook :** `notebooks/04_evaluation_ranking.ipynb`

> **Nature des résultats.** Il s'agit de mesures **expérimentales sur données historiques** : la capacité d'une méthode à retrouver, dans 5 propositions, les associations que les conseillers ont proposées et que les bénévoles ont acceptées. Elles reposent sur l'hypothèse **non vérifiable** que les 102 associations du catalogue du 09/10/2026 étaient disponibles au moment de chaque décision. **Ce ne sont pas des performances de production** et aucun taux d'accord ne peut en être déduit.

## 1. Faisabilité d'un découpage train / validation / test

| Contrainte | Constat | Conséquence |
|---|---|---|
| Granularité temporelle | année uniquement (2022-2026) | split par année ; ordre intra-année inconnu |
| Orientations multiples | 878 décisions (bénévole × année) ; 4 bénévoles sur 2 années ; jusqu'à 7 associations par décision | split **par bénévole** (année de première orientation) ; métriques par décision, associations dédupliquées |
| Absence de refus | aucun négatif observé | pas de classification binaire ; métriques de **rappel** sur les positifs, précision seulement « observée » |
| Disponibilité historique inconnue | catalogue = photo du 09/10/2026 | univers = 102 associations sans filtre de statut ; statut interdit |
| Paramètres à apprendre | aucun pour la baseline métier (poids fixés a priori) | le train sert à la référence popularité ; la validation compare des variantes |

**Découpage retenu :** train 2022-2024 (565 décisions, 561 bénévoles, 1 045 positifs) · validation 2025 (187 / 187 / 408) · test 2026 (126 / 126 / 252). Les 37 bénévoles jamais orientés ne sont pas évalués.

## 2. Métriques

| Métrique | Définition | Remarque |
|---|---|---|
| Recall@k | \|top-k ∩ positifs\| / \|positifs\| | métrique de sélection (k = 5) |
| Recall normalisé@k | \|top-k ∩ positifs\| / min(k, \|positifs\|) | atteint 1 même quand une décision a plus de k positifs |
| Hit@k | 1 si au moins un positif dans le top-k | |
| Précision observée@k | \|top-k ∩ positifs\| / k | **borne basse** : un non-choix n'est pas une erreur prouvée |
| NDCG@5 | gains binaires, positions log2 | |
| Couverture | associations distinctes recommandées / 102 | diversité globale |
| Part des 5 plus exposées | concentration des recommandations | |
| Diversité intra-liste | domaines distincts / taille de la liste | |
| IC 95 % | bootstrap (1 000 tirages) en rééchantillonnant les **bénévoles** | différences appariées sur les mêmes décisions |

Exemple fictif (testé dans `tests/test_metrics_reproducibility.py`) : positifs {A, D}, liste B, A, C, E, D ⇒ Recall@3 = 0,5 ; Recall@5 = 1 ; Précision@5 = 0,4 ; NDCG@5 = (1/log2 3 + 1/log2 6) / (1 + 1/log2 3) ≈ 0,62. Avec 7 positifs, Recall@5 ≤ 5/7 même pour une liste parfaite, d'où la version normalisée.

## 3. Méthodes comparées (même univers, mêmes décisions)

| Méthode | Description | Éligible |
|---|---|---|
| B0_type_mode | type + mode | oui |
| B1_type_mode_mobilite | + compatibilité mobilité | oui |
| B2_plus_departement | + même département | oui |
| B3_plus_diversite | + pénalité de domaine répété (= configuration de production sans statut) | oui |
| DIAG_fuite_statut_snapshot | B3 + statut du 09/10/2026 | **non** : diagnostic de fuite |
| REF_popularite_train | associations les plus orientées dans le **train** | non : référence |
| REF_aleatoire_analytique | espérance exacte d'un tirage uniforme | non : référence |

## 4. Résultats sur la validation 2025 (187 décisions)

| Méthode | Recall@3 | Recall@5 [IC95] | Hit@5 | NDCG@5 | Couverture | Part top-5 |
|---|---:|---:|---:|---:|---:|---:|
| B0 type + mode | 0,168 | 0,262 [0,213 ; 0,311] | 0,433 | 0,196 | 96 % | 17 % |
| **B1 + mobilité** | 0,190 | **0,281** [0,231 ; 0,336] | 0,439 | 0,214 | 94 % | 17 % |
| B2 + département | 0,192 | 0,281 [0,229 ; 0,334] | 0,444 | 0,214 | 94 % | 17 % |
| B3 + diversité | 0,181 | 0,270 [0,214 ; 0,323] | 0,417 | 0,203 | 93 % | 20 % |
| *DIAG statut (fuite)* | 0,263 | 0,362 [0,306 ; 0,416] | 0,535 | 0,280 | 67 % | 30 % |
| *REF popularité (train)* | 0,288 | 0,424 [0,372 ; 0,481] | 0,642 | 0,336 | **5 %** | 100 % |
| *REF aléatoire* | 0,029 | 0,049 | 0,104 | — | — | — |

Différences appariées par rapport à B1 (Recall@5) : B0 −1,9 pt [−3,8 ; −0,1] · B2 +0,0 pt [−0,5 ; +0,5] · B3 −1,2 pt [−4,9 ; +2,4] · DIAG +8,1 pts [+3,8 ; +12,4].

**Variante retenue : B1** (meilleur Recall@5, à égalité avec B2 : la plus simple est retenue).

## 5. Test 2026 (consulté une seule fois, 126 décisions)

| Méthode | Recall@3 | Recall@5 [IC95] | Hit@5 | Précision obs.@5 | NDCG@5 | Couverture |
|---|---:|---:|---:|---:|---:|---:|
| **B1 (retenue)** | 0,225 | **0,323** [0,256 ; 0,392] | 0,460 | 0,116 | 0,247 | 95 % |
| *DIAG statut (fuite)* | 0,335 | 0,454 [0,386 ; 0,524] | 0,643 | 0,168 | 0,363 | 67 % |
| *REF popularité (train)* | 0,334 | 0,542 [0,471 ; 0,611] | 0,738 | 0,206 | 0,421 | 5 % |
| *REF aléatoire* | 0,029 | 0,049 | 0,095 | 0,020 | — | — |

Différences appariées sur le test (Recall@5) : B1 − popularité = −21,9 pts [−31,4 ; −11,8] ; B1 − DIAG = −13,2 pts [−18,6 ; −8,3].

## 6. Interprétation

1. La baseline retrouve **environ un tiers** des associations historiquement orientées dans 5 propositions, soit **6 à 7 fois le hasard**, tout en couvrant 95 % du catalogue.
2. **Fuite démontrée** : la part des positifs dont l'association est encore active au 09/10/2026 passe de 81 % (train) à 90 % (validation) puis 98 % (test). Utiliser ce statut gonfle artificiellement le rappel de 8 à 13 points : c'est un effet de récence, pas de pertinence.
3. **Popularité** : meilleur rappel, mais les 5 mêmes associations pour tout le monde (couverture 5 %). Elle reproduit la concentration historique (44 % des événements sur 5 associations) et ne tient compte d'aucun souhait. Elle reste une référence ; la combiner à la baseline est une piste future, à arbitrer avec le CTB (fidélité aux choix passés contre couverture des partenaires).
4. Le signal départemental n'est pas discriminant avec un seul département connu ; la pénalité de diversité a un coût non significatif. Leur maintien en production relève d'exigences métier, pas d'un gain mesuré.
5. Les différences de rappel entre validation (0,281) et test (0,323) restent dans les intervalles de confiance.

## 7. Ce que ce protocole ne permet pas

- Estimer un **taux d'accord** en production (aucune liste réellement présentée, aucun refus).
- Affirmer qu'une association non retrouvée était un mauvais choix (« non observée » ≠ « non pertinente »).
- Corriger l'anachronisme du catalogue (postes sans date de création).
- Entraîner honnêtement un classifieur supervisé « retenu / rejeté » : il faudrait des négatifs observés (listes affichées, retraits motivés).
