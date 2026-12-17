# CTB — Aide à la recommandation de missions de bénévolat (TP Formation IA)

Le Centre Toulousain du Bénévolat souhaite proposer à chaque bénévole **3 à 5 associations distinctes**, chacune avec un poste pertinent et une explication lisible par le conseiller. Le système est une **aide à la décision** : il n'affecte personne et ne déclenche aucune orientation.

Une orientation historique signifie : proposition du conseiller **et** accord du bénévole, sans preuve de réalisation de la mission. Les données ne contiennent ni refus, ni listes présentées, ni historique de disponibilité des postes.

> Données **pseudonymisées** (pas anonymisées) : réservées au périmètre de formation autorisé. Elles sont versionnées par DVC en local, jamais par Git ni sur un service distant.

## Démarrage rapide (Windows PowerShell)

```powershell
# 1. Environnement (Python 3.10+ ; testé avec 3.13.18)
py -3.13 -m venv .venv                      # ou : uv venv .venv --python 3.13
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\Activate.ps1

# 2. Reconstruire tout le pipeline (seules les étapes impactées sont relancées)
dvc repro
dvc status                                  # -> Data and pipelines are up to date.

# 3. Tests et rapport de tests
python scripts\run_tests_report.py          # 66 tests -> reports\06_tests_executes.md

# 4. Notebooks (régénérés et exécutés sur les données réelles)
python scripts\make_notebooks.py
```

Exécution manuelle sans DVC, dans l'ordre :

```powershell
python scripts\build_bronze_silver.py           # Bronze -> Silver (SQLite) + manifeste
python scripts\integrer_referentiels.py         # 11 référentiels officiels -> Silver
python scripts\quality_report_bronze_silver.py  # 123 contrôles -> reports\05_*
python scripts\build_gold_prototype.py          # Gold prototype (historique/exploratoire)
python scripts\check_outputs.py                 # contrôles d'intégrité historiques
python scripts\build_gold_canonique.py          # Gold canonique + dictionnaire des features
python scripts\run_baseline.py                  # recommandations -> outputs\
python scripts\evaluate_baseline.py             # évaluation -> reports\evaluation\
```

Recommandation pour un ou plusieurs bénévoles précis : `python scripts\run_baseline.py <benevole_id> ...` (exemples écrits dans `outputs\exemples_classement.md`).

## Arborescence

```text
├── README.md · pyproject.toml · dvc.yaml · dvc.lock · .gitignore
├── configs/ranking.yaml            pondérations EXPÉRIMENTALES, catalogue, split, graine
├── data/                           (DVC) bronze/ (sources immuables, *.dvc) · silver/ · gold/ · gold/canonique/
├── docs/
│   ├── source/                     consignes et cas d'usage (non modifiés) + README d'origine de l'archive
│   ├── metier/                     décisions métier du 17/12/2026, référentiels, géographie
│   ├── architecture/               architecture, Gold canonique, journal des décisions, DVC
│   └── dictionnaires/              dictionnaire des données, dictionnaire des features (généré)
├── notebooks/                      01 exploration · 02 qualité Silver · 03 features · 04 évaluation
├── scripts/                        un script par étape (voir ci-dessus)
├── src/ctb/                        package : features/ · ranking/ · evaluation/
├── tests/                          66 tests pytest
├── reports/                        rapports 01-09, synthèse pour la présentation, evaluation/, baseline/
├── outputs/                        (DVC) recommandations et exemples
└── presentation/                   (vide : slides à produire ultérieurement)
```

## Résultats clés (exécution du 17/12/2026)

| Étape | Résultat |
|---|---|
| Bronze | 911 / 158 / 277 / 1 749 lignes, SHA-256 conformes au manifeste, 11 référentiels conformes à `verification.json` |
| Reproduction | CSV Silver/Gold régénérés **identiques à l'octet près** à l'archive ; deux exécutions successives identiques |
| Qualité | 123 contrôles : 99 OK, 24 constats documentés, **0 échec bloquant** |
| Silver | 7 tables métier + 11 référentiels + vues ; 0 violation de clé étrangère ; traçabilité ligne à ligne vérifiée |
| Gold canonique | 915 contextes · 1 705 positifs · 92 922 candidats non étiquetés · 71 features documentées |
| Baseline | 911 listes de 5 associations distinctes, couverture 51/53, 4,4 domaines par liste |
| Évaluation (test 2026) | Recall@5 = **32,3 %** [25,6 ; 39,2] contre 4,9 % au hasard ; la fuite du statut snapshot est démontrée (+13 pts) |
| Tests | **66 / 66** réussis |
| DVC | pipeline de 6 étapes, stockage local `.dvc_storage`, à jour |

Les résultats d'évaluation sont **expérimentaux sur données historiques** (capacité à retrouver les choix des conseillers), pas des performances de production.

## Règles métier appliquées (validées le 17/12/2026)

1. Aucun souhait (type, mode, domaine, public) n'est éliminatoire ; aucune priorité fixe : type et mode ont le même poids.
2. Permis et véhicule sont des atouts, jamais des exclusions ; un véhicule déclaré sans permis vaut permis pour le matching (16 cas), donnée source conservée et inférence tracée.
3. Département : la concordance est un signal positif ; l'inconnu reste inconnu (neutre) ; aucune adresse, coordonnée ou distance inventée.
4. Missions : pas de date d'ouverture inventée ; un poste non ouvert peut être proposé, avec une alerte.
5. Référentiels officiels (16 modes) ; ambiguïté du code `003` des tranches d'âge préservée.
6. Une seule mission par association ; liste diversifiée.

## Documentation

| Document | Contenu |
|---|---|
| [docs/architecture/architecture.md](docs/architecture/architecture.md) | Schéma Bronze → Silver → Gold, code, étapes |
| [docs/architecture/gold_canonique.md](docs/architecture/gold_canonique.md) | Grain, clés, jointures, sélection des candidats, manquants, fuites |
| [docs/architecture/journal_decisions.md](docs/architecture/journal_decisions.md) | Décisions, hypothèses, corrections, anomalies ouvertes |
| [docs/architecture/versionnement_dvc.md](docs/architecture/versionnement_dvc.md) | DVC : état, commandes, stratégie de versions |
| [docs/dictionnaires/](docs/dictionnaires/) | Dictionnaire des données et des features |
| [reports/01…04](reports/) | Diagnostic initial, questions métier, Gold prototype, référentiels (phase précédente) |
| [reports/05_qualite_bronze_silver.md](reports/05_qualite_bronze_silver.md) | Rapport qualité (contrôles exécutés) |
| [reports/06_tests_executes.md](reports/06_tests_executes.md) | Tests exécutés |
| [reports/07_baseline_documentation.md](reports/07_baseline_documentation.md) | Baseline |
| [reports/08_evaluation_protocole_resultats.md](reports/08_evaluation_protocole_resultats.md) | Split, métriques, résultats |
| [reports/09_limites_ameliorations.md](reports/09_limites_ameliorations.md) | Limites scientifiques et améliorations |
| [reports/synthese_pour_presentation.md](reports/synthese_pour_presentation.md) | Synthèse pour les slides |
