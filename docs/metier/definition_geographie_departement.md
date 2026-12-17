# CTB — Référentiel géographique départemental (mise à jour du 17/12/2026)

**Demande métier :** conserver les numéros de département et les employer pour localiser les bénévoles et les sièges d'associations à la granularité disponible. Aucune adresse postale ou coordonnée n'est inventée.

## Champs de référence

- Source bénévole : `benevoles.zone_residence` ; source siège : `associations.zone_siege`.
- Zone connue : dans cette édition pédagogique, le seul code département explicite est `31` (Haute-Garonne).
- Zone non renseignée : `inconnue_ou_hors31`. Cette valeur mélange l'absence de donnée et une localisation hors 31 : ne pas inférer un numéro à partir de cette valeur.
- Une cellule Gold vide dans la colonne du département indique un département non déterminable.

## Transformation vérifiable

1. Bronze : ne modifier aucun caractère des sources.
2. Silver : garder `zone_residence`, `zone_siege` ; ajouter les vues `v_benevole_departement` et `v_association_departement`, qui exposent le code disponible (`31`) ou `NULL`.
3. Gold : conserver les deux zones initiales dans `zone_residence_source` et `zone_siege_source`. Extraire les deux départements ; ajouter `meme_departement` (1 si connu et identique, 0 si connu et différent, vide sinon) et `comparaison_departement` (`MEME_DEPARTEMENT`, `DEPARTEMENTS_DIFFERENTS`, `NON_DETERMINABLE`).
4. Recommandation : utiliser l'égalité départementale comme **signal** non éliminatoire ; une valeur non déterminable n'est pas une mauvaise correspondance.
5. Aucune adresse précise, aucun code postal, aucune coordonnée, aucune distance en kilomètres ne sont inférés. Deux personnes dans le département 31 peuvent résider loin l'une de l'autre.

## Couverture source

| Source | `31` | `inconnue_ou_hors31` | Total |
|---|---:|---:|---:|
| Bénévoles | 324 | 587 | 911 |
| Associations | 142 | 16 | 158 |

## Évaluation des paires Gold

| Catalogue | Même département connu | Non déterminable |
|---|---:|---:|
| Snapshot actif | 14 256 | 29 472 |
| Associations actives, tous postes | 15 876 | 32 407 |
| Élargi, sans filtrage des statuts | 30 456 | 62 466 |

Il n'y a **aucun couple de départements connus différents**, puisque `31` est le seul code explicite fourni. Les départements indisponibles n'ont pas été remplacés par `31` ou par un département présumé.
