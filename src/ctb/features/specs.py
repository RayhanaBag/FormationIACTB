"""Registre des features du Gold canonique : provenance, formule, usage, risque de fuite.

Ce registre est la source unique du dictionnaire docs/dictionnaires/dictionnaire_features.md
(généré par scripts/build_gold_canonique.py) et est vérifié par les tests
(chaque colonne du Gold canonique doit y être décrite).

Usages :
- CLE                : identifiant, jamais utilisé comme mesure de pertinence
- CLASSEMENT         : entre dans le score de la baseline (poids dans configs/ranking.yaml)
- EXPLICATION        : affiché au conseiller, pas de poids
- DESCRIPTIF         : caractéristique disponible pour une future modélisation
- PRODUCTION_SEULE   : état au 09/10/2026 ; INTERDIT en évaluation historique (fuite temporelle)
- INDISPONIBLE       : indicateur explicite d'information non calculable (toujours 0)
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Feature:
    nom: str
    famille: str
    source: str
    formule: str
    usage: str
    disponibilite: str
    manquants: str = "aucun"


PROFIL = "profil déclaré du bénévole (date de saisie exacte inconnue)"
CATALOGUE = "catalogue de postes du snapshot 09/10/2026 (sans date de création)"
SNAPSHOT = "statut au 09/10/2026 uniquement, inconnu à la date des décisions passées"
CONST = "constante (information absente des sources)"

FEATURES: list[Feature] = [
    # --- Clés ---
    Feature("benevole_id", "clé", "silver.benevoles", "identifiant pseudonymisé", "CLE", PROFIL),
    Feature("association_id", "clé", "silver.associations", "identifiant pseudonymisé", "CLE", CATALOGUE),
    Feature("poste_representatif_id", "clé", "silver.postes",
            "argmax sur les postes de l'association de f_type_match + f_mode_match + 0,5·f_mobilite_compatible ; "
            "départage sha256(graine|benevole|poste). Statut snapshot NON utilisé.", "CLE", CATALOGUE),
    Feature("snapshot_ref", "traçabilité", "constante", "'2026-10-09'", "EXPLICATION", CONST),
    Feature("label_etat", "label", "constante", "'NON_ETIQUETE' : un candidat sans orientation n'est pas un refus", "EXPLICATION", CONST),
    # --- Type / mode ---
    Feature("n_postes_association", "caractéristique association", "silver.postes", "nombre de postes de l'association", "DESCRIPTIF", CATALOGUE),
    Feature("n_postes_type_match", "type souhaité", "silver.benevole_types_souhaites × silver.postes",
            "#postes de l'association dont type_code ∈ types souhaités", "DESCRIPTIF", PROFIL),
    Feature("n_postes_mode_match", "mode souhaité", "silver.benevole_modes_souhaites × silver.postes",
            "#postes dont mode_code ∈ modes souhaités", "DESCRIPTIF", PROFIL),
    Feature("n_postes_type_mode_match", "type & mode", "idem", "#postes vérifiant les deux correspondances", "DESCRIPTIF", PROFIL),
    Feature("f_type_match_any", "type souhaité", "idem", "1 si au moins un poste de l'association correspond à un type souhaité", "DESCRIPTIF", PROFIL),
    Feature("f_mode_match_any", "mode souhaité", "idem", "1 si au moins un poste correspond à un mode souhaité", "DESCRIPTIF", PROFIL),
    Feature("f_type_mode_match_any", "type & mode", "idem", "1 si au moins un poste vérifie type ET mode", "DESCRIPTIF", PROFIL),
    Feature("f_type_match_part", "type souhaité", "idem", "n_postes_type_match / n_postes_association", "DESCRIPTIF", PROFIL),
    Feature("f_mode_match_part", "mode souhaité", "idem", "n_postes_mode_match / n_postes_association", "DESCRIPTIF", PROFIL),
    Feature("rep_type_match", "type souhaité", "poste représentatif", "1 si type_code du poste représentatif ∈ types souhaités", "CLASSEMENT", PROFIL),
    Feature("rep_mode_match", "mode souhaité", "poste représentatif", "1 si mode_code du poste représentatif ∈ modes souhaités", "CLASSEMENT", PROFIL),
    Feature("rep_type_mode_match", "type & mode", "poste représentatif", "rep_type_match × rep_mode_match", "EXPLICATION", PROFIL),
    Feature("rep_type_code", "caractéristique poste", "silver.postes.type_code", "code texte (zéros conservés)", "EXPLICATION", CATALOGUE),
    Feature("rep_type_libelle", "caractéristique poste", "silver.ref_types_poste", "libellé officiel joint par code", "EXPLICATION", CATALOGUE),
    Feature("rep_mode_code", "caractéristique poste", "silver.postes.mode_code", "code texte", "EXPLICATION", CATALOGUE),
    Feature("rep_mode_libelle", "caractéristique poste", "silver.ref_modes_benevolat", "libellé officiel (16 modes)", "EXPLICATION", CATALOGUE),
    Feature("rep_publics_codes", "public", "silver.poste_publics", "codes publics du poste, triés, séparés par |", "EXPLICATION", CATALOGUE),
    Feature("rep_publics_libelles", "public", "silver.ref_types_public", "libellés officiels correspondants", "EXPLICATION", CATALOGUE),
    Feature("rep_contact_public", "caractéristique poste", "silver.postes", "booléen source", "DESCRIPTIF", CATALOGUE),
    Feature("rep_competence_pro_souhaitee", "caractéristique poste", "silver.postes", "booléen source", "DESCRIPTIF", CATALOGUE),
    Feature("rep_formation_assuree", "caractéristique poste", "silver.postes", "booléen source", "EXPLICATION", CATALOGUE),
    Feature("rep_frais_rembourses", "caractéristique poste", "silver.postes", "booléen source", "EXPLICATION", CATALOGUE),
    Feature("rep_capacite_postes", "caractéristique poste", "silver.postes", "classe source ('1-9' pour 276/277 postes : quasi constante)", "DESCRIPTIF", CATALOGUE),
    # --- Mobilité ---
    Feature("permis_conduire", "mobilité", "silver.benevoles", "valeur DÉCLARÉE conservée telle quelle", "EXPLICATION", PROFIL),
    Feature("vehicule_personnel", "mobilité", "silver.benevoles", "valeur déclarée", "EXPLICATION", PROFIL),
    Feature("permis_effectif_metier", "mobilité", "silver.v_benevole_mobilite_metier",
            "permis_conduire OR vehicule_personnel (règle métier 2 du 17/12/2026)", "EXPLICATION", PROFIL),
    Feature("permis_deduit_du_vehicule", "mobilité", "silver.v_benevole_mobilite_metier",
            "1 si vehicule_personnel=1 et permis_conduire=0 : trace de l'inférence (16 bénévoles)", "EXPLICATION", PROFIL),
    Feature("rep_permis_requis", "mobilité", "silver.postes", "exigence du poste représentatif", "EXPLICATION", CATALOGUE),
    Feature("rep_vehicule_requis", "mobilité", "silver.postes", "exigence du poste représentatif", "EXPLICATION", CATALOGUE),
    Feature("rep_permis_compatible", "mobilité", "dérivée", "1 si permis non requis OU permis_effectif_metier=1", "EXPLICATION", PROFIL),
    Feature("rep_vehicule_compatible", "mobilité", "dérivée", "1 si véhicule non requis OU vehicule_personnel=1", "EXPLICATION", PROFIL),
    Feature("rep_mobilite_compatible", "mobilité", "dérivée",
            "rep_permis_compatible × rep_vehicule_compatible ; bonus, JAMAIS une exclusion", "CLASSEMENT", PROFIL),
    Feature("n_postes_mobilite_compatible", "mobilité", "dérivée", "#postes de l'association compatibles mobilité", "DESCRIPTIF", PROFIL),
    # --- Géographie ---
    Feature("zone_residence", "géographie", "silver.benevoles", "valeur source ('31' ou 'inconnue_ou_hors31')", "EXPLICATION", PROFIL),
    Feature("zone_siege", "géographie", "silver.associations", "valeur source", "EXPLICATION", CATALOGUE),
    Feature("departement_benevole", "géographie", "scripts/geo_departement.py", "code département explicite, sinon vide", "EXPLICATION", PROFIL,
            "vide = non déterminable (587 bénévoles)"),
    Feature("departement_siege", "géographie", "scripts/geo_departement.py", "code département explicite du siège, sinon vide", "EXPLICATION", CATALOGUE,
            "vide = non déterminable"),
    Feature("meme_departement", "géographie", "dérivée", "1 si deux départements connus et égaux, 0 si connus et différents", "CLASSEMENT", PROFIL,
            "vide si au moins un département inconnu (jamais imputé ; contribue 0 au score)"),
    Feature("comparaison_departement", "géographie", "dérivée", "MEME_DEPARTEMENT / DEPARTEMENTS_DIFFERENTS / NON_DETERMINABLE", "EXPLICATION", PROFIL),
    Feature("departement_benevole_inconnu", "géographie", "dérivée", "1 si departement_benevole vide", "EXPLICATION", PROFIL),
    Feature("departement_siege_inconnu", "géographie", "dérivée", "1 si departement_siege vide", "EXPLICATION", CATALOGUE),
    Feature("distance_km_calculable", "géographie", "constante", "0 : aucune adresse ni coordonnée", "INDISPONIBLE", CONST),
    # --- Bénévole ---
    Feature("annee_accueil", "bénévole", "silver.benevoles", "année d'accueil", "DESCRIPTIF", PROFIL),
    Feature("nb_types_souhaites", "bénévole", "silver.benevole_types_souhaites", "#types souhaités", "DESCRIPTIF", PROFIL),
    Feature("nb_modes_souhaites", "bénévole", "silver.benevole_modes_souhaites", "#modes souhaités", "DESCRIPTIF", PROFIL),
    Feature("souhait_mode_semaine", "mode souhaité", "silver.ref_modes_benevolat", "1 si un mode souhaité a 'semaine' dans son libellé officiel", "EXPLICATION", PROFIL),
    Feature("souhait_mode_weekend", "mode souhaité", "silver.ref_modes_benevolat", "1 si un mode souhaité a 'week-end' dans son libellé officiel", "EXPLICATION", PROFIL),
    Feature("souhait_mode_permanent", "mode souhaité", "silver.benevole_modes_souhaites", "1 si le mode 001 (Poste Permanent) est souhaité", "EXPLICATION", PROFIL),
    Feature("modes_souhaites_absents_du_catalogue", "mode souhaité", "dérivée",
            "1 si AUCUN mode souhaité n'existe dans les postes (qui n'utilisent que 001-003) : mode_match impossible", "EXPLICATION", PROFIL),
    Feature("experience_benevolat_declaree", "bénévole", "silver.benevoles", "booléen source", "DESCRIPTIF", PROFIL),
    # --- Association ---
    Feature("domaine_code", "domaine", "silver.associations", "code texte", "EXPLICATION", CATALOGUE),
    Feature("domaine_libelle_reference", "domaine", "silver.ref_domaines", "libellé officiel ; sert aussi à la diversité de la liste", "EXPLICATION", CATALOGUE),
    Feature("taille_salaries", "caractéristique association", "silver.associations", "classe source", "DESCRIPTIF", CATALOGUE),
    Feature("taille_benevoles", "caractéristique association", "silver.associations", "classe source", "DESCRIPTIF", CATALOGUE),
    Feature("cotisation_benevole_demandee", "caractéristique association", "silver.associations", "booléen source", "EXPLICATION", CATALOGUE),
    Feature("n_types_postes_distincts", "caractéristique association", "silver.postes", "#types de postes distincts proposés", "DESCRIPTIF", CATALOGUE),
    # --- Indisponibles ---
    Feature("affinite_domaine_calculable", "domaine", "constante", "0 : aucun souhait de domaine par bénévole dans les sources", "INDISPONIBLE", CONST),
    Feature("affinite_public_calculable", "public", "constante", "0 : aucun souhait de public par bénévole dans les sources", "INDISPONIBLE", CONST),
    Feature("date_debut_poste_disponible", "disponibilité", "constante", "0 : postes.csv ne contient aucune date de début", "INDISPONIBLE", CONST),
    Feature("disponibilite_reelle_verifiee", "disponibilité", "constante", "0 : aucune disponibilité vérifiable à la date de consultation", "INDISPONIBLE", CONST),
    # --- Statut snapshot (production seulement) ---
    Feature("association_statut_snapshot", "disponibilité", "silver.associations.statut_actuel", "1 = active au 09/10/2026", "PRODUCTION_SEULE", SNAPSHOT),
    Feature("rep_poste_statut_snapshot", "disponibilité", "silver.postes.statut_actuel", "1 = poste représentatif actif au 09/10/2026", "PRODUCTION_SEULE", SNAPSHOT),
    Feature("n_postes_actifs_snapshot", "disponibilité", "silver.postes.statut_actuel", "#postes actifs au 09/10/2026", "PRODUCTION_SEULE", SNAPSHOT),
    Feature("catalogue_elargi", "catalogue", "dérivée", "1 pour les 102 associations ayant ≥1 poste", "EXPLICATION", CATALOGUE),
    Feature("catalogue_associations_actives_tous_postes", "catalogue", "dérivée", "1 si association active au 09/10/2026 (53)", "PRODUCTION_SEULE", SNAPSHOT),
    Feature("catalogue_snapshot_actif", "catalogue", "dérivée", "1 si association active ET ≥1 poste actif au 09/10/2026 (48)", "PRODUCTION_SEULE", SNAPSHOT),
]

FEATURES_BY_NAME = {f.nom: f for f in FEATURES}

# Variables volontairement EXCLUES et pourquoi (pour le dictionnaire).
EXCLUDED = [
    ("poste_id choisi historiquement / orientation_id", "Fuite directe de la cible : c'est la décision à retrouver."),
    ("Identifiants (benevole_id, association_id, poste_id) comme prédicteurs", "Arbitraires (hash) : aucune information de pertinence."),
    ("Popularité des associations calculée sur toute la période", "Fuite temporelle : inclut les décisions futures. Autorisée seulement si calculée sur le train (référence d'évaluation)."),
    ("statut_actuel des postes/associations en évaluation historique", "Photo du 09/10/2026 : les orientations 2026 visent presque toutes des postes actifs, effet de récence, pas de pertinence."),
    ("type_permis / type_permis_requis", "Code 0 non documenté (291 bénévoles avec permis et type 0 ; 277/277 postes à 0) : aucune traduction arbitraire."),
    ("Tranche d'âge, catégorie pro., niveau d'étude, situation sociale, prescripteur, mots-clés", "Référentiels fournis mais colonnes absentes des CSV pédagogiques ; code tranche d'âge 003 ambigu."),
    ("Textes libres, noms, adresses", "Exclus des sources (protection des personnes) ; aucune adéquation sémantique revendiquée."),
    ("annee_orientation comme feature", "Définit le contexte et le split ; utilisée seulement pour le découpage temporel."),
]
