# Architecture Bronze → Silver → Gold → baseline → évaluation

## Schéma des flux

```mermaid
flowchart LR
  subgraph BRONZE["Bronze (immuable, dvc add)"]
    B1[benevoles.csv 911]
    B2[associations.csv 158]
    B3[postes.csv 277]
    B4[orientations.csv 1 749]
    B5[parametres/ 11 référentiels + verification.json]
  end
  subgraph SILVER["Silver : ctb_silver.sqlite"]
    S1[4 tables métier typées + audit ligne]
    S2[3 tables de liaison souhaits / publics]
    S3[11 tables ref_*]
    S4[vues département, mobilité métier, libellés]
    S5[quality_events 570]
  end
  subgraph GOLD["Gold"]
    G0[prototype : 4 catalogues historiques/exploratoires]
    G1[canonique/contextes_decision 915]
    G2[canonique/positifs_decision_association 1 705]
    G3[canonique/candidats_benevole_association 92 922]
  end
  BRONZE -- build_bronze_silver.py + integrer_referentiels.py --> SILVER
  SILVER -- build_gold_prototype.py --> G0
  SILVER -- build_gold_canonique.py --> G1 & G2 & G3
  SILVER -- run_baseline.py --> R[outputs/recommandations_baseline.csv]
  G1 & G2 -- evaluate_baseline.py --> E[reports/evaluation]
```

Version texte :

```text
data/bronze/*.csv ──(SHA-256, batch_id, empreinte de chaque ligne)──► data/silver/ctb_silver.sqlite
  4 CSV + 11 référentiels                                                │  tables typées, liaisons M:N,
  JAMAIS modifiés                                                        │  ref_*, vues métier, quality_events
                                                                         ▼
                         ┌──────────────── data/gold/ (prototype, conservé) ──────────────┐
                         │ choix_observes_positifs · candidats_snapshot · actives · élargi │
                         └─────────────────────────────────────────────────────────────────┘
                         ┌──────────────── data/gold/canonique/ (référence) ──────────────┐
                         │ contextes_decision ─┐                                           │
                         │ positifs_decision_association (labels positifs uniquement)      │
                         │ candidats_benevole_association (NON_ETIQUETE + 71 features)     │
                         └──────────────┬──────────────────────────────────┬──────────────┘
                                        ▼                                  ▼
                          src/ctb/ranking (baseline)          src/ctb/evaluation (split temporel)
                          outputs/recommandations_*.csv       reports/evaluation/*.json|csv
```

## Rôle de chaque couche

| Couche | Garantie | Artefacts | Contrôles |
|---|---|---|---|
| Bronze | Copie octet pour octet des sources ; manifeste SHA-256 + `batch_id` déterministe | `data/bronze/*.csv`, `parametres/`, `manifest.json` | `check_outputs.py`, `quality_report_bronze_silver.py`, `tests/test_bronze_silver.py` |
| Silver | Types explicites, booléens 0/1 contrôlés, codes texte (zéros conservés), multivalués éclatés, FK actives, traçabilité ligne (`raw_row_number`, `raw_row_sha256`) ; aucune suppression | `ctb_silver.sqlite` + exports CSV | `PRAGMA integrity_check`, `foreign_key_check`, recalcul des empreintes de ligne |
| Gold prototype | Catalogues hérités de la phase précédente (comparaison historique/exploratoire) | 4 CSV + `prototype_metadata.json` | `check_outputs.py` |
| Gold canonique | Dataset de référence : contextes, positifs, candidats non étiquetés, features documentées | `data/gold/canonique/` | assertions dans `build_gold_canonique.py`, `tests/test_gold_features.py` |
| Baseline | Liste de 3 à 5 associations distinctes expliquées | `outputs/` | `tests/test_ranking.py` |
| Évaluation | Split temporel par bénévole, références, IC bootstrap | `reports/evaluation/` | `tests/test_metrics_reproducibility.py` |

## Code

```text
scripts/                        points d'entrée (un par étape DVC)
  build_bronze_silver.py        (existant) Bronze -> Silver
  integrer_referentiels.py      (existant) 11 référentiels -> Silver
  build_gold_prototype.py       (existant) Gold prototype
  check_outputs.py              (existant) contrôles d'intégrité
  geo_departement.py            (existant) règle département, source unique
  quality_report_bronze_silver.py  (nouveau) 123 contrôles qualité Bronze/Silver
  build_gold_canonique.py       (nouveau) Gold canonique + dictionnaire des features
  run_baseline.py               (nouveau) recommandations de production + exemples
  evaluate_baseline.py          (nouveau) protocole d'évaluation
  make_notebooks.py             (nouveau) génère et exécute les 4 notebooks
  run_tests_report.py           (nouveau) pytest + rapport
src/ctb/
  paths.py, silver.py, geo.py, utils.py
  features/  build.py (Gold canonique), specs.py (registre des 71 features)
  ranking/   baseline.py (score, poste représentatif, diversité, explications)
  evaluation/ metrics.py (Recall/Precision/NDCG/hit/couverture), protocol.py (split, variantes, bootstrap)
configs/ranking.yaml            pondérations expérimentales, catalogue, split
```

## Pipeline DVC

Voir [versionnement_dvc.md](versionnement_dvc.md). Étapes : `silver` → `qualite_bronze_silver`, `gold_prototype`, `gold_canonique` → `baseline`, `evaluation`.
