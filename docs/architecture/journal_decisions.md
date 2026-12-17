# Journal des décisions et hypothèses

Convention : **[MÉTIER]** règle validée par le métier (17/12/2026, `docs/metier/decisions_2026-12-17.md`) · **[TECH]** décision technique · **[HYP]** hypothèse expérimentale non validée par le métier · **[CORR]** correction d'une anomalie technique prouvée.

Aucune règle métier validée n'a été modifiée lors de la reprise du 17/12/2026.

## Reprise du 17/12/2026

| # | Type | Décision | Justification / preuve |
|---|---|---|---|
| 1 | TECH | Archive extraite à la racine en supprimant le dossier `ctb_ia_pipeline/` ; zip conservé (hors Git) | structure plate demandée ; contrôle anti-traversée de chemin ; 65 fichiers ; aucun écrasement (workspace vide) |
| 2 | TECH | Python 3.13.18 dans `.venv` (uv) ; dépendances déclarées dans `pyproject.toml` ; package `ctb` installé en mode éditable | les scripts historiques restent en bibliothèque standard |
| 3 | TECH | Reproduction : exécution des 4 scripts existants **avant** toute modification | les CSV Bronze/Silver/Gold sont identiques octet pour octet à l'archive ; contenu SQLite identique table par table |
| 4 | CORR | JSON écrits avec `newline='\n'` dans `build_bronze_silver.py`, `integrer_referentiels.py`, `build_gold_prototype.py` | sous Windows, `write_text` produisait du CRLF : contenu identique mais empreinte différente de l'archive (faux changement pour Git/DVC) |
| 5 | CORR | `manifest.json` : `run_generated_utc` conservé si `batch_id` et empreintes des sources sont inchangés | l'horodatage changeait à chaque exécution ; après correction, deux exécutions successives sont octet-identiques ; un nouveau lot source renouvelle l'horodatage |
| 6 | TECH | SQLite : comparé par contenu, pas par octets | le fichier binaire diffère de l'archive (version de la bibliothèque SQLite), son schéma et ses lignes sont identiques ; il est stable entre deux exécutions locales |
| 7 | MÉTIER | Aucun filtre éliminatoire sur type, mode, domaine, public, permis, véhicule | règles 1 et 2 ; candidats = 102 associations pour chaque bénévole |
| 8 | MÉTIER | `permis_effectif_metier = permis OU véhicule`, trace `permis_deduit_du_vehicule`, donnée source conservée | règle 2 ; 16 bénévoles |
| 9 | MÉTIER | Département : concordance = signal positif ; inconnu = neutre (0), jamais imputé ; pas de distance | règle 7 et note géographique |
| 10 | MÉTIER | Une seule mission par association dans la liste ; 3 à 5 associations | règle 9 |
| 11 | TECH | Gold canonique au grain bénévole × association + positifs au grain décision × association | features indépendantes de l'année (une seule version du profil et du catalogue) |
| 12 | TECH | Contexte de décision = bénévole × année | seule granularité temporelle disponible ; 878 décisions |
| 13 | TECH | Poste représentatif choisi **sans** statut snapshot, départage par hash | le statut encode la date de décision (fuite) ; l'identifiant n'est pas une pertinence |
| 14 | HYP | Poids : type 1, mode 1, mobilité 0,5, même département 0,5, statut 0,25 (production seulement), pénalité de domaine répété 0,25 | type = mode car aucune priorité validée ; mobilité et proximité secondaires car « atouts », non exclusifs ; valeurs à recalibrer avec les conseillers |
| 15 | HYP | Catalogue de production = associations actives au 09/10/2026, **tous** leurs postes (53) | un poste non ouvert peut être proposé (règle 3) ; une association inactive n'est pas un partenaire courant ; configurable (`elargi`) |
| 16 | TECH | Statut snapshot autorisé en production (bonus faible + alerte), interdit en évaluation | en production c'est l'information la plus récente disponible ; en historique c'est une fuite (diagnostic +13 pts) |
| 17 | TECH | Split par bénévole selon l'année de **première** orientation : train 2022-24, validation 2025, test 2026 | évite qu'un bénévole soit dans deux ensembles ; 565 / 187 / 126 décisions |
| 18 | TECH | Univers d'évaluation = 102 associations, sans statut | ne pas filtrer selon un état postérieur aux décisions |
| 19 | TECH | Sélection de variante sur validation (Recall@5), égalité → variante la plus simple ; test consulté une fois | protocole de la consigne §5 |
| 20 | TECH | Résultat : B1 (type + mode + mobilité) retenue sur validation | B2 identique au millième (département non discriminant), B3 −1,2 pt non significatif |
| 21 | HYP | La configuration de production conserve département et diversité malgré B1 | exigences métier (proximité importante, diversité) ; coût en rappel non significatif sur validation |
| 22 | TECH | Popularité utilisée seulement comme **référence**, jamais dans la baseline | meilleur rappel mais couverture 5 % : reproduit la concentration historique |
| 23 | TECH | Ex aequo affichés (`nb_candidats_meme_score`) au lieu d'être masqués | 98 % des recommandations ont des ex aequo ; transparence pour le conseiller |
| 24 | TECH | DVC local : sources Bronze par `dvc add`, pipeline à 6 étapes, remote `.dvc_storage` dans le workspace (hors Git) | aucun envoi distant ; `dvc status` à jour et deuxième `dvc repro` sans exécution |
| 25 | TECH | Rapports contenant des identifiants pseudonymisés (`metriques_par_decision.csv`, `outputs/`) dans le cache DVC, pas dans Git | protection des données ; seuls les agrégats vont dans Git |

## Anomalies restant ouvertes (non corrigées : pas d'anomalie technique prouvée)

| Anomalie | Volume | Statut |
|---|---:|---|
| Code tranche d'âge `003` porté par deux tranches (ids 3 et 4) | 2 | préservée, jointure par id ; à corriger à la source |
| `type_permis=0` avec permis déclaré ; `type_permis_requis=0` partout | 291 ; 277 | sens inconnu, non traduit |
| Type de permis renseigné sans permis déclaré | 2 | signalé (`quality_events`) |
| Poste exigeant un véhicule sans permis explicite | 7 | signalé |
| Orientations hors type / hors mode souhaités | 18 / 53 | arbitrages conseiller, conservés |
| Orientations malgré permis / véhicule non déclarés | 74 / 84 | confirme le caractère non éliminatoire |
| Profils bénévoles identiques hors identifiant | 277 lignes | granularité grossière des profils ; conservés |
| Postes identiques hors identifiant | 17 lignes | conservés ; peuvent être des doublons de saisie, à vérifier par le CTB |
| `verification_json_supplied: false` dans le manifeste | — | exact pour les 4 CSV (le `verification.json` fourni ne couvre que les 11 référentiels) |
