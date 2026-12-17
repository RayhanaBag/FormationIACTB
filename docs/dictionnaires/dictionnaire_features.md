# Dictionnaire des features — Gold canonique `candidats_benevole_association.csv`

> Fichier **généré** par `scripts/build_gold_canonique.py` depuis `src/ctb/features/specs.py` : ne pas éditer à la main.

**Grain :** une ligne = un bénévole × une association ayant au moins un poste (911 × 102 = 92 922 lignes).
**Label :** aucun dans cette table (`label_etat = NON_ETIQUETE`). Les positifs sont dans `positifs_decision_association.csv`.

Usages : `CLE` identifiant (jamais une mesure de pertinence) · `CLASSEMENT` entre dans le score baseline · `EXPLICATION` affiché au conseiller · `DESCRIPTIF` disponible pour une future modélisation · `PRODUCTION_SEULE` statut du 09/10/2026, **interdit en évaluation historique** · `INDISPONIBLE` information non calculable.

| Feature | Famille | Usage | Source | Formule / définition | Disponibilité temporelle | Valeurs manquantes | Exemple de valeurs |
|---|---|---|---|---|---|---|---|
| `benevole_id` | clé | CLE | silver.benevoles | identifiant pseudonymisé | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | identifiant pseudonymisé |
| `association_id` | clé | CLE | silver.associations | identifiant pseudonymisé | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | identifiant pseudonymisé |
| `poste_representatif_id` | clé | CLE | silver.postes | argmax sur les postes de l'association de f_type_match + f_mode_match + 0,5·f_mobilite_compatible ; départage sha256(graine|benevole|poste). Statut snapshot NON utilisé. | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | identifiant pseudonymisé |
| `snapshot_ref` | traçabilité | EXPLICATION | constante | '2026-10-09' | constante (information absente des sources) | aucun | `2026-10-09` |
| `label_etat` | label | EXPLICATION | constante | 'NON_ETIQUETE' : un candidat sans orientation n'est pas un refus | constante (information absente des sources) | aucun | `NON_ETIQUETE` |
| `n_postes_association` | caractéristique association | DESCRIPTIF | silver.postes | nombre de postes de l'association | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `1`, `2`, `3` |
| `n_postes_type_match` | type souhaité | DESCRIPTIF | silver.benevole_types_souhaites × silver.postes | #postes de l'association dont type_code ∈ types souhaités | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1`, `2` |
| `n_postes_mode_match` | mode souhaité | DESCRIPTIF | silver.benevole_modes_souhaites × silver.postes | #postes dont mode_code ∈ modes souhaités | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1`, `2`, `3` |
| `n_postes_type_mode_match` | type & mode | DESCRIPTIF | idem | #postes vérifiant les deux correspondances | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1`, `2` |
| `f_type_match_any` | type souhaité | DESCRIPTIF | idem | 1 si au moins un poste de l'association correspond à un type souhaité | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1` |
| `f_mode_match_any` | mode souhaité | DESCRIPTIF | idem | 1 si au moins un poste correspond à un mode souhaité | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1`, `0` |
| `f_type_mode_match_any` | type & mode | DESCRIPTIF | idem | 1 si au moins un poste vérifie type ET mode | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1` |
| `f_type_match_part` | type souhaité | DESCRIPTIF | idem | n_postes_type_match / n_postes_association | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0.0`, `1.0`, `0.5` |
| `f_mode_match_part` | mode souhaité | DESCRIPTIF | idem | n_postes_mode_match / n_postes_association | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1.0`, `0.0`, `0.5` |
| `rep_type_match` | type souhaité | CLASSEMENT | poste représentatif | 1 si type_code du poste représentatif ∈ types souhaités | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1` |
| `rep_mode_match` | mode souhaité | CLASSEMENT | poste représentatif | 1 si mode_code du poste représentatif ∈ modes souhaités | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1`, `0` |
| `rep_type_mode_match` | type & mode | EXPLICATION | poste représentatif | rep_type_match × rep_mode_match | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1` |
| `rep_type_code` | caractéristique poste | EXPLICATION | silver.postes.type_code | code texte (zéros conservés) | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `002`, `001`, `009` |
| `rep_type_libelle` | caractéristique poste | EXPLICATION | silver.ref_types_poste | libellé officiel joint par code | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `ACCUEIL-PERMANENCE  dans les associations`, `FORMATION-ENSEIGNEMENT`, `ADMINISTRATION-COMPTABILITE-SECRETARIAT` |
| `rep_mode_code` | caractéristique poste | EXPLICATION | silver.postes.mode_code | code texte | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `001`, `002`, `003` |
| `rep_mode_libelle` | caractéristique poste | EXPLICATION | silver.ref_modes_benevolat | libellé officiel (16 modes) | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `Poste Permanent`, `Poste Mission`, `Poste Ponctuel` |
| `rep_publics_codes` | public | EXPLICATION | silver.poste_publics | codes publics du poste, triés, séparés par | | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `001`, `005`, `006` |
| `rep_publics_libelles` | public | EXPLICATION | silver.ref_types_public | libellés officiels correspondants | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `Tous Publics`, `Enfants-Adolescents`, `Familles-Adultes` |
| `rep_contact_public` | caractéristique poste | DESCRIPTIF | silver.postes | booléen source | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `1`, `0` |
| `rep_competence_pro_souhaitee` | caractéristique poste | DESCRIPTIF | silver.postes | booléen source | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `0`, `1` |
| `rep_formation_assuree` | caractéristique poste | EXPLICATION | silver.postes | booléen source | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `0`, `1` |
| `rep_frais_rembourses` | caractéristique poste | EXPLICATION | silver.postes | booléen source | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `0`, `1` |
| `rep_capacite_postes` | caractéristique poste | DESCRIPTIF | silver.postes | classe source ('1-9' pour 276/277 postes : quasi constante) | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `1-9`, `10-49` |
| `permis_conduire` | mobilité | EXPLICATION | silver.benevoles | valeur DÉCLARÉE conservée telle quelle | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1` |
| `vehicule_personnel` | mobilité | EXPLICATION | silver.benevoles | valeur déclarée | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1` |
| `permis_effectif_metier` | mobilité | EXPLICATION | silver.v_benevole_mobilite_metier | permis_conduire OR vehicule_personnel (règle métier 2 du 17/12/2026) | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1` |
| `permis_deduit_du_vehicule` | mobilité | EXPLICATION | silver.v_benevole_mobilite_metier | 1 si vehicule_personnel=1 et permis_conduire=0 : trace de l'inférence (16 bénévoles) | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1` |
| `rep_permis_requis` | mobilité | EXPLICATION | silver.postes | exigence du poste représentatif | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `0`, `1` |
| `rep_vehicule_requis` | mobilité | EXPLICATION | silver.postes | exigence du poste représentatif | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `0`, `1` |
| `rep_permis_compatible` | mobilité | EXPLICATION | dérivée | 1 si permis non requis OU permis_effectif_metier=1 | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1`, `0` |
| `rep_vehicule_compatible` | mobilité | EXPLICATION | dérivée | 1 si véhicule non requis OU vehicule_personnel=1 | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1`, `0` |
| `rep_mobilite_compatible` | mobilité | CLASSEMENT | dérivée | rep_permis_compatible × rep_vehicule_compatible ; bonus, JAMAIS une exclusion | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1`, `0` |
| `n_postes_mobilite_compatible` | mobilité | DESCRIPTIF | dérivée | #postes de l'association compatibles mobilité | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1`, `2`, `3` |
| `zone_residence` | géographie | EXPLICATION | silver.benevoles | valeur source ('31' ou 'inconnue_ou_hors31') | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `inconnue_ou_hors31`, `31` |
| `zone_siege` | géographie | EXPLICATION | silver.associations | valeur source | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `31`, `inconnue_ou_hors31` |
| `departement_benevole` | géographie | EXPLICATION | scripts/geo_departement.py | code département explicite, sinon vide | profil déclaré du bénévole (date de saisie exacte inconnue) | vide = non déterminable (587 bénévoles) | `31` |
| `departement_siege` | géographie | EXPLICATION | scripts/geo_departement.py | code département explicite du siège, sinon vide | catalogue de postes du snapshot 09/10/2026 (sans date de création) | vide = non déterminable | `31` |
| `meme_departement` | géographie | CLASSEMENT | dérivée | 1 si deux départements connus et égaux, 0 si connus et différents | profil déclaré du bénévole (date de saisie exacte inconnue) | vide si au moins un département inconnu (jamais imputé ; contribue 0 au score) | `1` |
| `comparaison_departement` | géographie | EXPLICATION | dérivée | MEME_DEPARTEMENT / DEPARTEMENTS_DIFFERENTS / NON_DETERMINABLE | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `NON_DETERMINABLE`, `MEME_DEPARTEMENT` |
| `departement_benevole_inconnu` | géographie | EXPLICATION | dérivée | 1 si departement_benevole vide | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1`, `0` |
| `departement_siege_inconnu` | géographie | EXPLICATION | dérivée | 1 si departement_siege vide | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `0`, `1` |
| `distance_km_calculable` | géographie | INDISPONIBLE | constante | 0 : aucune adresse ni coordonnée | constante (information absente des sources) | aucun | `0` |
| `annee_accueil` | bénévole | DESCRIPTIF | silver.benevoles | année d'accueil | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `2024`, `2023`, `2025` |
| `nb_types_souhaites` | bénévole | DESCRIPTIF | silver.benevole_types_souhaites | #types souhaités | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1`, `2`, `3` |
| `nb_modes_souhaites` | bénévole | DESCRIPTIF | silver.benevole_modes_souhaites | #modes souhaités | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1`, `3`, `2` |
| `souhait_mode_semaine` | mode souhaité | EXPLICATION | silver.ref_modes_benevolat | 1 si un mode souhaité a 'semaine' dans son libellé officiel | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1` |
| `souhait_mode_weekend` | mode souhaité | EXPLICATION | silver.ref_modes_benevolat | 1 si un mode souhaité a 'week-end' dans son libellé officiel | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1` |
| `souhait_mode_permanent` | mode souhaité | EXPLICATION | silver.benevole_modes_souhaites | 1 si le mode 001 (Poste Permanent) est souhaité | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `1`, `0` |
| `modes_souhaites_absents_du_catalogue` | mode souhaité | EXPLICATION | dérivée | 1 si AUCUN mode souhaité n'existe dans les postes (qui n'utilisent que 001-003) : mode_match impossible | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0` |
| `experience_benevolat_declaree` | bénévole | DESCRIPTIF | silver.benevoles | booléen source | profil déclaré du bénévole (date de saisie exacte inconnue) | aucun | `0`, `1` |
| `domaine_code` | domaine | EXPLICATION | silver.associations | code texte | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `D08`, `D06`, `D09` |
| `domaine_libelle_reference` | domaine | EXPLICATION | silver.ref_domaines | libellé officiel ; sert aussi à la diversité de la liste | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `SOCIAL`, `CULTURE`, `FORMATION` |
| `taille_salaries` | caractéristique association | DESCRIPTIF | silver.associations | classe source | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `0`, `1-9`, `10-49` |
| `taille_benevoles` | caractéristique association | DESCRIPTIF | silver.associations | classe source | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `10-49`, `50+`, `1-9` |
| `cotisation_benevole_demandee` | caractéristique association | EXPLICATION | silver.associations | booléen source | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `0`, `1` |
| `n_types_postes_distincts` | caractéristique association | DESCRIPTIF | silver.postes | #types de postes distincts proposés | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `1.0`, `2.0`, `3.0` |
| `affinite_domaine_calculable` | domaine | INDISPONIBLE | constante | 0 : aucun souhait de domaine par bénévole dans les sources | constante (information absente des sources) | aucun | `0` |
| `affinite_public_calculable` | public | INDISPONIBLE | constante | 0 : aucun souhait de public par bénévole dans les sources | constante (information absente des sources) | aucun | `0` |
| `date_debut_poste_disponible` | disponibilité | INDISPONIBLE | constante | 0 : postes.csv ne contient aucune date de début | constante (information absente des sources) | aucun | `0` |
| `disponibilite_reelle_verifiee` | disponibilité | INDISPONIBLE | constante | 0 : aucune disponibilité vérifiable à la date de consultation | constante (information absente des sources) | aucun | `0` |
| `association_statut_snapshot` | disponibilité | PRODUCTION_SEULE | silver.associations.statut_actuel | 1 = active au 09/10/2026 | statut au 09/10/2026 uniquement, inconnu à la date des décisions passées | aucun | `1`, `0` |
| `rep_poste_statut_snapshot` | disponibilité | PRODUCTION_SEULE | silver.postes.statut_actuel | 1 = poste représentatif actif au 09/10/2026 | statut au 09/10/2026 uniquement, inconnu à la date des décisions passées | aucun | `0`, `1` |
| `n_postes_actifs_snapshot` | disponibilité | PRODUCTION_SEULE | silver.postes.statut_actuel | #postes actifs au 09/10/2026 | statut au 09/10/2026 uniquement, inconnu à la date des décisions passées | aucun | `0.0`, `1.0`, `2.0` |
| `catalogue_elargi` | catalogue | EXPLICATION | dérivée | 1 pour les 102 associations ayant ≥1 poste | catalogue de postes du snapshot 09/10/2026 (sans date de création) | aucun | `1` |
| `catalogue_associations_actives_tous_postes` | catalogue | PRODUCTION_SEULE | dérivée | 1 si association active au 09/10/2026 (53) | statut au 09/10/2026 uniquement, inconnu à la date des décisions passées | aucun | `1`, `0` |
| `catalogue_snapshot_actif` | catalogue | PRODUCTION_SEULE | dérivée | 1 si association active ET ≥1 poste actif au 09/10/2026 (48) | statut au 09/10/2026 uniquement, inconnu à la date des décisions passées | aucun | `0`, `1` |

## Variables écartées

| Variable | Raison |
|---|---|
| poste_id choisi historiquement / orientation_id | Fuite directe de la cible : c'est la décision à retrouver. |
| Identifiants (benevole_id, association_id, poste_id) comme prédicteurs | Arbitraires (hash) : aucune information de pertinence. |
| Popularité des associations calculée sur toute la période | Fuite temporelle : inclut les décisions futures. Autorisée seulement si calculée sur le train (référence d'évaluation). |
| statut_actuel des postes/associations en évaluation historique | Photo du 09/10/2026 : les orientations 2026 visent presque toutes des postes actifs, effet de récence, pas de pertinence. |
| type_permis / type_permis_requis | Code 0 non documenté (291 bénévoles avec permis et type 0 ; 277/277 postes à 0) : aucune traduction arbitraire. |
| Tranche d'âge, catégorie pro., niveau d'étude, situation sociale, prescripteur, mots-clés | Référentiels fournis mais colonnes absentes des CSV pédagogiques ; code tranche d'âge 003 ambigu. |
| Textes libres, noms, adresses | Exclus des sources (protection des personnes) ; aucune adéquation sémantique revendiquée. |
| annee_orientation comme feature | Définit le contexte et le split ; utilisée seulement pour le découpage temporel. |

## Familles demandées et statut

| Famille | Statut |
|---|---|
| Types de missions souhaités | Calculée (`rep_type_match`, `f_type_match_any`, parts) |
| Modes de bénévolat | Calculée avec les 16 modes officiels ; les postes n'utilisent que 001-003 (`modes_souhaites_absents_du_catalogue`) |
| Domaines d'activité | **Non calculable** comme affinité (pas de souhait de domaine) ; domaine conservé pour l'explication et la diversité |
| Publics | **Non calculable** comme affinité (pas de souhait de public) ; publics du poste affichés |
| Permis / véhicule | Calculée, règle métier 2 (permis déduit du véhicule tracé), jamais éliminatoire |
| Départements | Calculée (`meme_departement`), inconnu conservé comme vide |
| Caractéristiques associations / postes | Conservées (tailles, cotisation, formation, frais, capacité quasi constante) |
| Disponibilité | **Non établie** : seuls les statuts du 09/10/2026 existent, usage production seulement |
| Diversité | `domaine_code` utilisé par la pénalité de domaine répété |
