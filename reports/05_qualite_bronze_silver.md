# CTB — 05. Rapport qualité Bronze & Silver (contrôles exécutés)

> Fichier **généré** par `scripts/quality_report_bronze_silver.py`. Aucune donnée n'est modifiée par ce script.

**Lot :** `ctb_20261009_45c9e74fa5ed` · **123 contrôles** : 99 OK (bloquants passés), 24 INFO (constats documentés), 0 ALERTE, **0 échec bloquant**.

Statuts : `OK` contrôle bloquant passé · `INFO` constat non bloquant documenté (volume, code ambigu, point métier) · `ALERTE` contrôle non bloquant en écart · `ECHEC` contrôle bloquant en échec.

| Contrôle | Statut | Bloquant | Valeur observée | Commentaire |
|---|---|---|---|---|
| `bronze.benevoles.sha256_manifeste` | OK | oui | "5fcf6764579b61c8…" |  |
| `bronze.benevoles.volume` | OK | oui | 911 |  |
| `bronze.benevoles.colonnes` | OK | oui | 9 |  |
| `bronze.benevoles.pk_unique` | OK | oui | 0 |  |
| `bronze.benevoles.doublons_stricts_hors_pk` | INFO | non | 277 | lignes identiques sur toutes les colonnes hors clé (non supprimées ; information) |
| `bronze.benevoles.cellules_vides` | OK | oui | 0 |  |
| `bronze.benevoles.bom_absent` | INFO | non | "62656e" |  |
| `bronze.benevoles.fins_de_ligne` | INFO | non | "CRLF" |  |
| `bronze.associations.sha256_manifeste` | OK | oui | "e82965375ee63025…" |  |
| `bronze.associations.volume` | OK | oui | 158 |  |
| `bronze.associations.colonnes` | OK | oui | 9 |  |
| `bronze.associations.pk_unique` | OK | oui | 0 |  |
| `bronze.associations.doublons_stricts_hors_pk` | INFO | non | 0 | lignes identiques sur toutes les colonnes hors clé (non supprimées ; information) |
| `bronze.associations.cellules_vides` | OK | oui | 0 |  |
| `bronze.associations.bom_absent` | INFO | non | "617373" |  |
| `bronze.associations.fins_de_ligne` | INFO | non | "CRLF" |  |
| `bronze.postes.sha256_manifeste` | OK | oui | "c8ceb7690695c6af…" |  |
| `bronze.postes.volume` | OK | oui | 277 |  |
| `bronze.postes.colonnes` | OK | oui | 16 |  |
| `bronze.postes.pk_unique` | OK | oui | 0 |  |
| `bronze.postes.doublons_stricts_hors_pk` | INFO | non | 17 | lignes identiques sur toutes les colonnes hors clé (non supprimées ; information) |
| `bronze.postes.cellules_vides` | OK | oui | 0 |  |
| `bronze.postes.bom_absent` | INFO | non | "706f73" |  |
| `bronze.postes.fins_de_ligne` | INFO | non | "CRLF" |  |
| `bronze.orientations.sha256_manifeste` | OK | oui | "b1907ecb72906ded…" |  |
| `bronze.orientations.volume` | OK | oui | 1749 |  |
| `bronze.orientations.colonnes` | OK | oui | 5 |  |
| `bronze.orientations.pk_unique` | OK | oui | 0 |  |
| `bronze.orientations.doublons_stricts_hors_pk` | INFO | non | 0 | lignes identiques sur toutes les colonnes hors clé (non supprimées ; information) |
| `bronze.orientations.cellules_vides` | OK | oui | 0 |  |
| `bronze.orientations.bom_absent` | INFO | non | "6f7269" |  |
| `bronze.orientations.fins_de_ligne` | INFO | non | "CRLF" |  |
| `bronze.parametres.categorie_professionnelle.sha256` | OK | oui | "afe3093e1e8d4e10…" |  |
| `bronze.parametres.categorie_professionnelle.volume` | OK | oui | 5 |  |
| `bronze.parametres.domaines.sha256` | OK | oui | "3d68ee74ff2b561a…" |  |
| `bronze.parametres.domaines.volume` | OK | oui | 20 |  |
| `bronze.parametres.modes_benevolat.sha256` | OK | oui | "a009a9443fea26a7…" |  |
| `bronze.parametres.modes_benevolat.volume` | OK | oui | 16 |  |
| `bronze.parametres.mots_cles.sha256` | OK | oui | "c10f8ae294bf9241…" |  |
| `bronze.parametres.mots_cles.volume` | OK | oui | 18 |  |
| `bronze.parametres.niveau_etude.sha256` | OK | oui | "87d8418e3b62c267…" |  |
| `bronze.parametres.niveau_etude.volume` | OK | oui | 5 |  |
| `bronze.parametres.prescripteur.sha256` | OK | oui | "842a077faa011bf2…" |  |
| `bronze.parametres.prescripteur.volume` | OK | oui | 11 |  |
| `bronze.parametres.situation_sociale.sha256` | OK | oui | "07c62e311907a107…" |  |
| `bronze.parametres.situation_sociale.volume` | OK | oui | 6 |  |
| `bronze.parametres.types_poste.sha256` | OK | oui | "2cf3f952cbb1d203…" |  |
| `bronze.parametres.types_poste.volume` | OK | oui | 20 |  |
| `bronze.parametres.types_public.sha256` | OK | oui | "c859781cdcb5cda1…" |  |
| `bronze.parametres.types_public.volume` | OK | oui | 10 |  |
| `bronze.parametres.tranches_age.sha256` | OK | oui | "1f4f160eece25ed1…" |  |
| `bronze.parametres.tranches_age.volume` | OK | oui | 4 |  |
| `bronze.parametres.annees_cotisation.sha256` | OK | oui | "be2a4dfae0d68c21…" |  |
| `bronze.parametres.annees_cotisation.volume` | OK | oui | 10 |  |
| `bronze.parametres.tranches_age.code_003_ambigu_preserve` | INFO | non | 2 | ids 3 (40-55 ans) et 4 (>55 ans) partagent le code 003 : jointure par id uniquement |
| `relation.orientations.benevole_id->benevoles` | OK | oui | 0 |  |
| `relation.orientations.poste_id->postes` | OK | oui | 0 |  |
| `relation.postes.association_id->associations` | OK | oui | 0 |  |
| `relation.orientations.association_id->associations` | OK | oui | 0 |  |
| `relation.orientations.association=association_du_poste` | OK | oui | 0 |  |
| `coherence.annee_orientation>=annee_accueil` | OK | oui | {"egale": 1742, "posterieure": 7, "anterieure": 0} |  |
| `coherence.annees_dans_2022_2026` | OK | oui | ["2022", "2023", "2024", "2025", "2026"] |  |
| `granularite.paires_benevole_association` | INFO | non | 1705 | 1 749 événements -> 1 705 paires |
| `granularite.triplets_benevole_association_annee` | INFO | non | 1705 |  |
| `doublons.orientation_meme_benevole_meme_poste` | INFO | non | 0 | événements répétés sur le même poste (conservés) |
| `multivalue.benevoles.types_souhaites.jetons_vides` | OK | oui | 0 |  |
| `multivalue.benevoles.types_souhaites.doublons_internes` | OK | oui | 0 |  |
| `multivalue.benevoles.types_souhaites.codes_hors_referentiel` | OK | oui | [] |  |
| `multivalue.benevoles.modes_souhaites.jetons_vides` | OK | oui | 0 |  |
| `multivalue.benevoles.modes_souhaites.doublons_internes` | OK | oui | 0 |  |
| `multivalue.benevoles.modes_souhaites.codes_hors_referentiel` | OK | oui | [] |  |
| `multivalue.postes.publics_codes.jetons_vides` | OK | oui | 0 |  |
| `multivalue.postes.publics_codes.doublons_internes` | OK | oui | 0 |  |
| `multivalue.postes.publics_codes.codes_hors_referentiel` | OK | oui | [] |  |
| `referentiel.associations.domaine_code` | OK | oui | [] |  |
| `referentiel.postes.type_code` | OK | oui | [] |  |
| `referentiel.postes.mode_code` | OK | oui | [] |  |
| `booleen.benevoles.permis_conduire` | OK | oui | {"0": 596, "1": 315} |  |
| `booleen.benevoles.vehicule_personnel` | OK | oui | {"0": 737, "1": 174} |  |
| `booleen.benevoles.experience_benevolat_declaree` | OK | oui | {"0": 899, "1": 12} |  |
| `booleen.associations.cotisation_benevole_demandee` | OK | oui | {"0": 83, "1": 75} |  |
| `booleen.associations.statut_actuel` | OK | oui | {"0": 83, "1": 75} |  |
| `booleen.postes.contact_public` | OK | oui | {"1": 205, "0": 72} |  |
| `booleen.postes.competence_pro_souhaitee` | OK | oui | {"0": 189, "1": 88} |  |
| `booleen.postes.permis_requis` | OK | oui | {"0": 252, "1": 25} |  |
| `booleen.postes.vehicule_requis` | OK | oui | {"0": 260, "1": 17} |  |
| `booleen.postes.formation_assuree` | OK | oui | {"0": 167, "1": 110} |  |
| `booleen.postes.frais_rembourses` | OK | oui | {"0": 249, "1": 28} |  |
| `booleen.postes.statut_actuel` | OK | oui | {"1": 151, "0": 126} |  |
| `zones.benevoles` | INFO | non | {"inconnue_ou_hors31": 587, "31": 324} |  |
| `zones.associations` | INFO | non | {"31": 142, "inconnue_ou_hors31": 16} |  |
| `mobilite.vehicule_sans_permis` | INFO | non | 16 | règle métier 2 : permis réputé (inférence tracée en Silver, donnée source conservée) |
| `codes.type_permis_0_non_documente` | INFO | non | {"0": 885, "1": 23, "2": 3} | sens du code 0 inconnu : non traduit |
| `catalogue.capacite_postes` | INFO | non | {"1-9": 276, "10-49": 1} | quasi constante |
| `catalogue.modes_utilises_par_postes` | INFO | non | ["001", "002", "003"] | souhaits 004-015 sans poste correspondant |
| `silver.integrity_check` | OK | oui | "ok" |  |
| `silver.foreign_key_check` | OK | oui | 0 |  |
| `silver.benevoles.volume` | OK | oui | 911 |  |
| `silver.associations.volume` | OK | oui | 158 |  |
| `silver.postes.volume` | OK | oui | 277 |  |
| `silver.orientations.volume` | OK | oui | 1749 |  |
| `silver.benevole_types_souhaites.volume=nb_jetons_bronze` | OK | oui | 1548 |  |
| `silver.benevole_modes_souhaites.volume=nb_jetons_bronze` | OK | oui | 1301 |  |
| `silver.poste_publics.volume=nb_jetons_bronze` | OK | oui | 355 |  |
| `tracabilite.benevoles.empreinte_ligne_bronze` | OK | oui | 0 |  |
| `tracabilite.benevoles.batch_id` | OK | oui | "ctb_20261009_45c9e74fa5ed" |  |
| `tracabilite.associations.empreinte_ligne_bronze` | OK | oui | 0 |  |
| `tracabilite.associations.batch_id` | OK | oui | "ctb_20261009_45c9e74fa5ed" |  |
| `tracabilite.postes.empreinte_ligne_bronze` | OK | oui | 0 |  |
| `tracabilite.postes.batch_id` | OK | oui | "ctb_20261009_45c9e74fa5ed" |  |
| `tracabilite.orientations.empreinte_ligne_bronze` | OK | oui | 0 |  |
| `tracabilite.orientations.batch_id` | OK | oui | "ctb_20261009_45c9e74fa5ed" |  |
| `silver.ref_modes_benevolat.codes_texte_3_chiffres` | OK | oui | 16 |  |
| `silver.ref_types_poste.codes_texte_3_chiffres` | OK | oui | 20 |  |
| `silver.ref_types_public.codes_texte_3_chiffres` | OK | oui | 10 |  |
| `silver.ref_domaines.codes_texte_3_chiffres` | OK | oui | 20 |  |
| `silver.ref_tranches_age.code_003_deux_ids` | INFO | non | 2 |  |
| `silver.v_benevole_mobilite_metier.permis_deduit` | OK | oui | 16 |  |
| `silver.benevoles.permis_conduire_source_preserve` | OK | oui | 16 |  |
| `silver.v_benevole_departement.31` | OK | oui | 324 |  |
| `silver.v_benevole_departement.inconnu_reste_null` | OK | oui | 587 |  |
| `silver.v_association_departement.31` | OK | oui | 142 |  |
| `silver.quality_events.total` | INFO | non | {"CAR_WITHOUT_LICENSE": 16, "LICENSE_REQUIRED_TYPE_UNSPECIFIED": 25, "LICENSE_TYPE_WITHOUT_LICENSE": 2, "LICENSE_WITH_UN |  |

## Types inférés des colonnes Bronze

| Table | Colonne | Type inféré |
|---|---|---|
| benevoles | `benevole_id` | identifiant pseudonymisé (hash) |
| benevoles | `annee_accueil` | année (entier) |
| benevoles | `types_souhaites` | multivalué (codes séparés par |) |
| benevoles | `modes_souhaites` | multivalué (codes séparés par |) |
| benevoles | `permis_conduire` | booléen 0/1 |
| benevoles | `type_permis` | catégoriel texte (3 modalités) |
| benevoles | `vehicule_personnel` | booléen 0/1 |
| benevoles | `experience_benevolat_declaree` | booléen 0/1 |
| benevoles | `zone_residence` | catégoriel texte (2 modalités) |
| associations | `association_id` | identifiant pseudonymisé (hash) |
| associations | `association_alias` | catégoriel texte (158 modalités) |
| associations | `domaine_code` | catégoriel texte (20 modalités) |
| associations | `domaine_libelle` | catégoriel texte (20 modalités) |
| associations | `taille_salaries` | catégoriel texte (4 modalités) |
| associations | `taille_benevoles` | catégoriel texte (4 modalités) |
| associations | `cotisation_benevole_demandee` | booléen 0/1 |
| associations | `zone_siege` | catégoriel texte (2 modalités) |
| associations | `statut_actuel` | booléen 0/1 |
| postes | `poste_id` | identifiant pseudonymisé (hash) |
| postes | `association_id` | identifiant pseudonymisé (hash) |
| postes | `type_code` | code texte 3 chiffres (zéros initiaux) |
| postes | `type_libelle` | catégoriel texte (19 modalités) |
| postes | `mode_code` | code texte 3 chiffres (zéros initiaux) |
| postes | `mode_libelle` | catégoriel texte (3 modalités) |
| postes | `publics_codes` | multivalué (codes séparés par |) |
| postes | `contact_public` | booléen 0/1 |
| postes | `competence_pro_souhaitee` | booléen 0/1 |
| postes | `permis_requis` | booléen 0/1 |
| postes | `type_permis_requis` | booléen 0/1 |
| postes | `vehicule_requis` | booléen 0/1 |
| postes | `formation_assuree` | booléen 0/1 |
| postes | `frais_rembourses` | booléen 0/1 |
| postes | `capacite_postes` | catégoriel texte (2 modalités) |
| postes | `statut_actuel` | booléen 0/1 |
| orientations | `orientation_id` | identifiant pseudonymisé (hash) |
| orientations | `benevole_id` | identifiant pseudonymisé (hash) |
| orientations | `poste_id` | identifiant pseudonymisé (hash) |
| orientations | `association_id` | identifiant pseudonymisé (hash) |
| orientations | `annee_orientation` | année (entier) |
