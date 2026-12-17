# CTB — Formation IA : Bronze → Silver → Gold (règles métier validées)

**Sources :** archive pédagogique CTB remise le 17/12/2026, document cas d'usage du 15/12/2026, instantané du 09/10/2026. **Entretien de clarification métier : 17/12/2026.**

## Objectif

Aider le conseiller à proposer **3 à 5 associations distinctes**, accompagnées d'un poste et d'une explication ; aucune suggestion ne déclenche automatiquement une orientation. Une orientation historique signifie **proposition du conseiller avec accord bénévole**, mais ne prouve pas l'exécution de la mission.

## Périmètre des artefacts

| Répertoire/fichier | Contenu et statut |
|---|---|
| `docs/source/` | Documents sources pédagogiques, non modifiés |
| `docs/metier/decisions_2026-12-17.md` | Dix arbitrages métier et limites de leur mise en oeuvre |
| `docs/metier/validation_parametres_ctb_2026-12-17.md` | 11 référentiels vérifiés, correspondances et anomalie du code tranche d’âge `003` |
| `data/bronze/` | Quatre CSV sources à l'octet près ; manifeste SHA-256 et batch ID |
| `data/silver/ctb_silver.sqlite` | Tables relationnelles, journaux de qualité, vues de mobilité et de **départements** |
| `data/silver/*.csv` | Exports des 7 tables métier Silver et des 11 référentiels ; vues métier descriptives des codes officiels |
| `data/gold/choix_observes_positifs.csv` | 1 705 observations positives (accord) |
| `data/gold/candidats_snapshot_sans_labels.csv` | 43 728 couples candidats d'un état ancien (09/10/2026) |
| `data/gold/candidats_associations_actives_tous_postes.csv` | 48 283 couples de bénévoles avec 53 associations actives (postes ouverts ou non au snapshot) ; catalogue de revue, pas de disponibilité réelle prouvée |
| `data/gold/candidats_catalogue_elargi_non_filtres.csv` | 92 922 couples, incluant des postes non ouverts, sans confirmer la disponibilité actuelle |
| `data/gold/prototype_metadata.json` | Méthodes, règles appliquées, limites et données manquantes |
| `reports/` | Diagnostic, réponses métier, features/limites du Gold, contrôle qualité |
| `scripts/` | Construction reproductible en Python standard, contrôles d'intégrité |

## Reproduction

Prérequis : Python 3.10+ avec bibliothèque standard, sans dépendance de réseau.

```bash
python scripts/build_bronze_silver.py
python scripts/integrer_referentiels.py
python scripts/build_gold_prototype.py
python scripts/check_outputs.py
```

Les scripts réécrivent **uniquement** les sorties générées dans `data/silver/`, `data/gold/` et `reports/quality_checks.json` ; `data/bronze/*.csv` reste inchangé. Les référentiels sont contrôlés par empreintes SHA-256 et par cohérence des codes/labels. La base Silver conserve les indicateurs **déclarés** de mobilité ; la vue métier infère un permis effectif pour 16 personnes déclarant un véhicule sans permis saisi, avec marqueur d'audit. Les 570 signalements initiaux de qualité sont conservés pour traçabilité, dont 16 désormais interprétés par règle validée. Aucun enregistrement n'est supprimé.

## Limites de fiabilité

- **Aucune date de début de mission** dans les CSV ; ne pas conclure à une disponibilité au 17/12/2026. Une mission non ouverte peut être proposée par le conseiller.
- **Localisation au département** : conserver les numéros explicites comme référence (`31` pour 324 bénévoles et 142 associations) ; `inconnue_ou_hors31` reste indéterminé. Le Gold inclut `departement_benevole`, `departement_siege`, `meme_departement` et `comparaison_departement`. Une concordance est un signal positif de proximité, jamais un filtre ou une distance. Pas d'adresse postale reconstituée ni de distance en kilomètres.
- **Aucun historique des listes de postes disponibles ni des propositions refusées** : les couples non observés ne sont pas des exemples négatifs et il n'y a pas de score de modèle valide à ce stade.
- **Codes de modes :** mapping officiel intégré depuis `parametres_ctb.zip` (16 modalités ; voir `docs/metier/validation_parametres_ctb_2026-12-17.md`). `type_permis=0` n'est pas traduit arbitrairement.
- Le catalogue élargi contient des associations marquées inactives au 09/10/2026 ; il ne constitue **pas** une liste directement utilisable pour orienter un bénévole aujourd'hui.
- Données pseudonymisées (pas anonymisation garantie) : à conserver dans un périmètre de formation autorisé.

## Suite

Les mappings des modes, postes, publics et domaines sont intégrés ; préparer la baseline explicable ; spécifier la collecte future d'accord/refus et les règles de découpage train / validation / test. Produire les 5 slides **seulement à la fin** du processus.
