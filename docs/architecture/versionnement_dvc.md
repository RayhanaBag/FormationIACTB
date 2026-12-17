# Versionnement : Git pour le code, DVC pour les données

## État réel (vérifié le 17/12/2026)

- DVC 3.67.1 installé dans `.venv`, `dvc init` effectué, analytics désactivées.
- Remote **local** par défaut `localstore` → `.dvc_storage/` (dans le workspace, exclu de Git). **Aucun remote distant** n'est configuré ; aucune donnée n'a été envoyée hors de la machine.
- Sources Bronze suivies par `dvc add` : `data/bronze/{benevoles,associations,postes,orientations}.csv.dvc`, `data/bronze/parametres.dvc`.
- Pipeline `dvc.yaml` à 6 étapes, empreintes dans `dvc.lock`.
- `dvc repro` complet exécuté (≈ 55 s), `dvc push` : 57 fichiers vers `localstore`, `dvc status` : *Data and pipelines are up to date*. Un second `dvc repro` ne relance aucune étape.

## Ce que suit chaque outil

| Élément | Outil | Pourquoi |
|---|---|---|
| Code, configs, documentation, notebooks, rapports agrégés (`cache: false`) | Git | lisibles, sans donnée individuelle |
| Bronze, Silver, Gold, `outputs/`, `metriques_par_decision.csv` | DVC (cache + `localstore`) | données pseudonymisées : jamais dans Git |
| Archive zip d'origine | aucun (ignorée) | contenu identique au Bronze suivi ; à conserver dans un espace restreint |

## Étapes

| Étape | Commande | Entrées | Sorties |
|---|---|---|---|
| `silver` | `build_bronze_silver.py && integrer_referentiels.py` | Bronze, 2 scripts | `data/silver/`, `manifest.json`, `quality_checks.json`, `04_validation_referentiels.json` |
| `qualite_bronze_silver` | `quality_report_bronze_silver.py` | Bronze, SQLite | `reports/05_qualite_bronze_silver.{json,md}` |
| `gold_prototype` | `build_gold_prototype.py && check_outputs.py` | SQLite | 4 CSV + métadonnées |
| `gold_canonique` | `build_gold_canonique.py` | SQLite, `src/ctb/features`, params `departage`, `evaluation.split` | `data/gold/canonique/`, dictionnaire des features |
| `baseline` | `run_baseline.py` | SQLite, `src/ctb/ranking`, params `poids`, `diversite`, `liste`, `production` | `outputs/`, `reports/baseline/resume_baseline.json` |
| `evaluation` | `evaluate_baseline.py` | Gold canonique, `src/ctb/evaluation`, params `poids`, `diversite`, `evaluation` | `reports/evaluation/` (métrique DVC : `resultats_evaluation.json`) |

## Commandes (Windows PowerShell)

```powershell
.\.venv\Scripts\Activate.ps1        # met `python` et `dvc` du venv dans le PATH
dvc status                          # ce qui a changé
dvc repro                           # reconstruit uniquement les étapes impactées
dvc push                            # sauvegarde vers .dvc_storage (local)
dvc metrics show                    # métriques de l'évaluation
dvc params diff                     # pondérations modifiées depuis le dernier commit
dvc dag                             # graphe des étapes
# Restaurer les données d'une version : git checkout <commit> ; dvc checkout   (ou dvc pull depuis localstore)
```

## Stratégie de suivi des versions

1. Une nouvelle extraction CTB : remplacer les CSV Bronze **par un nouveau lot** (jamais d'édition manuelle), `dvc add`, puis `dvc repro` : le `batch_id` change, l'horodatage du manifeste est renouvelé.
2. Une modification de pondération : éditer `configs/ranking.yaml`, `dvc repro`, comparer avec `dvc params diff` et `dvc metrics diff`, consigner la décision dans `journal_decisions.md`.
3. Chaque commit Git lie : code + `dvc.lock` (empreintes des données et des sorties) + paramètres + métriques. `git tag` recommandé par expérience (ex. `exp-baseline-v1`).
4. Pour un stockage partagé futur : un remote DVC **à accès restreint** (serveur interne du CTB), jamais un dépôt public. Commande de reprise : `dvc remote add -d ctb_interne <chemin_ou_url_restreint>` puis `dvc push`.

## Reprise si DVC n'est pas installable sur un autre poste

```powershell
py -3.13 -m venv .venv ; .\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe scripts\build_bronze_silver.py   # puis les scripts dans l'ordre du README
```
Le pipeline s'exécute sans DVC ; seule la traçabilité automatique des versions de données est perdue.
