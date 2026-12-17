# Dictionnaire des données — Bronze, Silver, Gold

Le dictionnaire détaillé des **features** du Gold canonique est généré dans [dictionnaire_features.md](dictionnaire_features.md). Les types Bronze inférés sont listés dans `reports/05_qualite_bronze_silver.md`.

## Bronze (`data/bronze/`, sources immuables)

| Fichier | Lignes | Grain | Clé | Colonnes |
|---|---:|---|---|---|
| `benevoles.csv` | 911 | fiche bénévole | `benevole_id` | `annee_accueil` (année), `types_souhaites` / `modes_souhaites` (codes séparés par `\|`), `permis_conduire`, `vehicule_personnel`, `experience_benevolat_declaree` (0/1), `type_permis` (code non documenté), `zone_residence` (`31` / `inconnue_ou_hors31`) |
| `associations.csv` | 158 | association | `association_id` | `association_alias`, `domaine_code` / `domaine_libelle`, `taille_salaries`, `taille_benevoles` (classes), `cotisation_benevole_demandee` (0/1), `zone_siege`, `statut_actuel` (0/1 au 09/10/2026) |
| `postes.csv` | 277 | mission | `poste_id` | `association_id`, `type_code`/`type_libelle`, `mode_code`/`mode_libelle`, `publics_codes` (`\|`), booléens `contact_public`, `competence_pro_souhaitee`, `permis_requis`, `vehicule_requis`, `formation_assuree`, `frais_rembourses`, `type_permis_requis`, `capacite_postes` (classe), `statut_actuel` |
| `orientations.csv` | 1 749 | événement d'orientation | `orientation_id` | `benevole_id`, `poste_id`, `association_id`, `annee_orientation` |
| `parametres/*.csv` | 11 fichiers | modalité de référentiel | `id` | `code` (texte), `libelle`, `description`, `is_active` (+ bornes pour `tranches_age`, `annee` pour `annees_cotisation`) |
| `manifest.json` | — | lot d'ingestion | `batch_id` | SHA-256, octets, lignes, colonnes par fichier ; date du snapshot ; horodatage d'ingestion |

## Silver (`data/silver/ctb_silver.sqlite`, exports CSV identiques)

| Objet | Lignes | Grain / rôle | Clé |
|---|---:|---|---|
| `benevoles` | 911 | fiche, sans colonnes multivaluées + audit (`batch_id`, `raw_row_number`, `raw_row_sha256`) | `benevole_id` |
| `associations` | 158 | association + audit | `association_id` |
| `postes` | 277 | poste + audit ; FK `association_id` | `poste_id` |
| `orientations` | 1 749 | événement + audit ; FK bénévole, poste, association | `orientation_id` |
| `benevole_types_souhaites` | 1 548 | bénévole × type souhaité | (`benevole_id`, `type_code`) |
| `benevole_modes_souhaites` | 1 301 | bénévole × mode souhaité | (`benevole_id`, `mode_code`) |
| `poste_publics` | 355 | poste × public visé | (`poste_id`, `public_code`) |
| `quality_events` | 570 | signalement non éliminatoire | `event_id` |
| `ref_*` (11 tables) | 5 à 20 | référentiels officiels ; `code UNIQUE` sauf `ref_tranches_age` (code `003` ×2) et `ref_annees_cotisation` | `id` |
| `v_benevole_mobilite_metier` | 911 | `permis_effectif_metier`, `permis_deduit_du_vehicule` (règle 2) | `benevole_id` |
| `v_benevole_departement` / `v_association_departement` | 911 / 158 | département explicite ou NULL | id |
| `v_*_referentiel` (5 vues) | — | libellés de référence joints par code | — |

## Gold prototype (`data/gold/`, conservé)

| Fichier | Lignes | Grain | Statut |
|---|---:|---|---|
| `choix_observes_positifs.csv` | 1 705 | bénévole × association × année | positifs (équivalent de `positifs_decision_association`) |
| `candidats_snapshot_sans_labels.csv` | 43 728 | 911 × 48 associations actives avec poste actif | catalogue historique restrictif |
| `candidats_associations_actives_tous_postes.csv` | 48 283 | 911 × 53 associations actives | catalogue de revue |
| `candidats_catalogue_elargi_non_filtres.csv` | 92 922 | 911 × 102 associations avec poste | catalogue exploratoire ; poste représentatif départagé par statut puis identifiant |
| `prototype_metadata.json` | — | méthodes et limites | — |

## Gold canonique (`data/gold/canonique/`, référence)

Voir [../architecture/gold_canonique.md](../architecture/gold_canonique.md).

| Fichier | Lignes | Colonnes principales |
|---|---:|---|
| `contextes_decision.csv` | 915 | `decision_id`, `benevole_id`, `annee_orientation`, `nb_associations_positives`, `nb_evenements_orientation`, `type_contexte`, `annee_accueil`, `delai_accueil_orientation_annees`, `annee_premiere_orientation_benevole`, `split_temporel` |
| `positifs_decision_association.csv` | 1 705 | `decision_id`, `benevole_id`, `annee_orientation`, `association_id`, `orientation_observee=1`, `nb_evenements_orientation`, `nb_postes_distincts`, `statut_label`, `split_temporel` |
| `candidats_benevole_association.csv` | 92 922 | 71 colonnes : voir [dictionnaire_features.md](dictionnaire_features.md) |
| `gold_canonique_metadata.json` | — | grain, clés, jointures, effectifs du split, manquants, risques de fuite, SHA-256 des sorties |

## Sorties

| Fichier | Lignes | Contenu |
|---|---:|---|
| `outputs/recommandations_baseline.csv` | 4 555 | 911 bénévoles × 5 associations : rang, association, poste, domaine, type, mode, score décomposé (`pts_*`), `penalite_diversite`, `nb_candidats_meme_score`, statuts snapshot, `raisons`, `alertes`, `statut_recommandation` |
| `outputs/exemples_classement.md` | — | deux exemples réels commentés |
| `reports/evaluation/metriques.csv` | 11 | métriques agrégées par méthode × split |
| `reports/evaluation/metriques_par_decision.csv` | — | métriques par décision (cache DVC uniquement) |
