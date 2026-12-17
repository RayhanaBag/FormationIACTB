# CTB — Validation des paramètres métier du 17 décembre 2026

**Source fournie** : `parametres_ctb.zip`, archive remise par l'utilisateur. Son `README.md` indique un export provenant de `backup/ctb_repo.sql` le 17/12/2026. Aucune base SQL d'origine n'a été fournie avec cette archive ; l'origine est donc **déclarée par son manifeste**. Les onze empreintes SHA-256 annoncées dans `verification.json` ont été recalculées et correspondent aux CSV.

## Référentiels intégrés en Silver

| Table / CSV | Lignes | Usage pour le projet |
|---|---:|---|
| `modes_benevolat` | 16 | Libellés officiels, description des modes, modalités semaine/week-end |
| `types_poste` | 20 | Types de postes et préférences des bénévoles |
| `types_public` | 10 | Publics visés par les postes |
| `domaines` | 20 | Domaine d'activité de l'association |
| `categorie_professionnelle` | 5 | Conservé sans jointure : colonne correspondante absente du jeu pédagogique |
| `mots_cles` | 18 | Conservé sans jointure : champ non disponible dans le jeu pédagogique |
| `niveau_etude` | 5 | Conservé sans jointure : champ non disponible |
| `prescripteur` | 11 | Conservé sans jointure : champ non disponible |
| `situation_sociale` | 6 | Conservé sans jointure : champ non disponible |
| `tranches_age` | 4 | Conservé mais ambigu : deux tranches partagent le code `003` |
| `annees_cotisation` | 10 | Conservé sans jointure dans le jeu pédagogique |

**Important :** les `code` comme `001`, `002`, `015` sont chargés en **chaînes de caractères** pour ne pas supprimer les zéros initiaux. Dans `tranches_age`, `id=3` (« De 40 à 55 ans ») et `id=4` (« Plus de 55 ans ») portent **tous les deux** le code `003` : aucune fusion, aucune jointure aveugle sur ce code. La clé `id` identifie les deux enregistrements.

## Correspondance exacte des modes

| Code | Libellé | Interprétation sûre |
|---|---|---|
| `001` | Poste Permanent | Le référentiel décrit des « Missions récurrentes » ; ne prouve pas une mission ouverte aujourd'hui |
| `002` | Poste Mission | Type de mode, sans calendrier confirmé |
| `003` | Poste Ponctuel | Type de mode, sans calendrier confirmé |
| `004` | Collectes alimentaires semaine | Le libellé mentionne la semaine |
| `005` | Collectes alimentaires week-end | Le libellé mentionne le week-end |
| `006` | Organisation de manifestations semaine | Semaine |
| `007` | Organisation de manifestations week-end | Week-end |
| `008` | Courriers  Téléphone semaine | Semaine |
| `009` | Courriers Téléphone week-end | Week-end |
| `010` | Emballage cadeaux semaine | Semaine |
| `011` | Emballage cadeaux week-end | Week-end |
| `012` | Quêtes semaine | Semaine |
| `013` | Quêtes week-end | Week-end |
| `014` | Transport-Accompagnement semaine | Semaine |
| `015` | Transport-Accompagnement week-end | Week-end |
| `016` | Coopérateur | Description du référentiel : « Actionnaire de la coopérative » |

## Contrôles sur le Bronze pédagogique existant

Tous les codes utilisés par les quatre fichiers métier ont une correspondance dans le référentiel : **0 code sans mapping** dans `associations.domaine_code`, `postes.type_code`, `postes.mode_code`, `benevole_types_souhaites`, `benevole_modes_souhaites`, `poste_publics`.

Les libellés de type, mode et domaine initialement présents dans les CSV métier sont également conformes aux libellés du référentiel : **0 divergence** constatée.

Les bénévoles utilisent 15 codes de mode sur les 16 disponibles (code `016` non utilisé par les préférences) ; les postes de l'extrait utilisent les codes `001`, `002`, `003`. L'absence d'autres modes dans les postes ne signifie pas qu'ils sont invalides : ils peuvent rester des souhaits déclarés.

## Features ajoutées au Gold

- `poste_type_libelle_reference`, `poste_mode_libelle_reference`, `association_domaine_libelle_reference`, `poste_publics_libelles_reference` : **libellés de lecture et d'explication**, issus de la jointure par code.
- `souhait_mode_semaine` : vaut 1 si un des modes souhaités mentionne « semaine » dans le référentiel.
- `souhait_mode_weekend` : vaut 1 si un des modes souhaités mentionne « week-end » dans le référentiel.
- `souhait_mode_permanent` : vaut 1 si le bénévole a sélectionné le code mode `001`.
- `poste_mode_permanent_reference` : vaut 1 si le poste représentatif porte le mode `001`.

Aucune de ces features n'introduit de contrainte éliminatoire, de priorité fixe, d'adresse inventée, de date d'ouverture, d'accord/refus non documenté ni de performance prétendument mesurée.

## Reproduction du pipeline

Depuis la racine du dossier CTB :

```bash
python scripts/build_bronze_silver.py
python scripts/integrer_referentiels.py
python scripts/build_gold_prototype.py
python scripts/check_outputs.py
```

La copie source de `data/bronze/parametres/` est préservée avec les SHA-256 et les CSV sources. Les exports `data/silver/ref_*.csv` et `v_*_referentiel.csv` rendent les correspondances inspectables.

## Limites métier persistantes

- Absence d'historique de disponibilité et de dates de début des missions dans l'extrait pédagogique.
- Localisation réduite au numéro de département connu (`31`) ou à `inconnue_ou_hors31`. Pas de distance physique calculable.
- Orientation historique = proposition du conseiller **acceptée par le bénévole** ; aucune preuve de prise de poste, aucun refus historique fiable et donc pas de négatifs binaires vérifiés.
- Les souhaits de domaine et de public par bénévole ne sont pas présents dans les CSV et ne peuvent être inférés des libellés des postes proposés.
