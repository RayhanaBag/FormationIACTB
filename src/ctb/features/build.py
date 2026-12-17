"""Construction du Gold canonique : contextes de décision, positifs, candidats + features.

Principes (voir docs/architecture/gold_canonique.md) :
- les positifs sont des orientations observées (proposition du conseiller + accord du
  bénévole), au grain décision × association ; aucun négatif n'est fabriqué ;
- les candidats sont NON ÉTIQUETÉS : absence d'orientation != refus ;
- les features de candidats ne dépendent que du profil déclaré du bénévole et du
  catalogue de postes ; jamais du poste historiquement choisi ni du résultat ;
- les statuts du 09/10/2026 sont conservés dans des colonnes explicitement marquées
  « snapshot » et interdites en évaluation historique.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..geo import department_comparison
from ..silver import Silver
from ..utils import stable_uniform


def benevole_profile(s: Silver) -> pd.DataFrame:
    """Profil déclaré du bénévole (une ligne par benevole_id)."""
    b = s.benevoles.merge(
        s.mobilite[["benevole_id", "permis_effectif_metier", "permis_deduit_du_vehicule"]],
        on="benevole_id",
        how="left",
        validate="one_to_one",
    )
    nb_t = s.types_souhaites.groupby("benevole_id").size().rename("nb_types_souhaites")
    nb_m = s.modes_souhaites.groupby("benevole_id").size().rename("nb_modes_souhaites")
    modes = s.modes_souhaites.merge(s.ref_modes, left_on="mode_code", right_on="code", how="left")
    lib = modes["libelle"].str.lower()
    modes = modes.assign(
        sem=lib.str.contains("semaine", regex=False).astype(int),
        we=lib.str.contains("week-end", regex=False).astype(int),
        perm=(modes["mode_code"] == "001").astype(int),
    )
    flags = modes.groupby("benevole_id")[["sem", "we", "perm"]].max().rename(
        columns={"sem": "souhait_mode_semaine", "we": "souhait_mode_weekend", "perm": "souhait_mode_permanent"}
    )
    offre_modes = set(s.postes["mode_code"])
    hors = (
        s.modes_souhaites.assign(dans_offre=s.modes_souhaites["mode_code"].isin(offre_modes))
        .groupby("benevole_id")["dans_offre"]
        .any()
        .map(lambda x: int(not x))
        .rename("modes_souhaites_absents_du_catalogue")
    )
    out = b.join(nb_t, on="benevole_id").join(nb_m, on="benevole_id").join(flags, on="benevole_id").join(hors, on="benevole_id")
    out["departement_benevole"] = out["zone_residence"].map(lambda z: department_comparison(z, z)[0])
    return out


def association_profile(s: Silver) -> pd.DataFrame:
    a = s.associations.merge(
        s.ref_domaines.rename(columns={"code": "domaine_code", "libelle": "domaine_libelle_reference"}),
        on="domaine_code",
        how="left",
        validate="many_to_one",
    )
    agg = s.postes.groupby("association_id").agg(
        n_postes_total=("poste_id", "size"),
        n_postes_actifs_snapshot=("statut_actuel", "sum"),
        n_types_postes_distincts=("type_code", "nunique"),
    )
    a = a.join(agg, on="association_id")
    a["departement_siege"] = a["zone_siege"].map(lambda z: department_comparison(z, z)[0])
    return a


def post_pairs(s: Silver, seed: str) -> pd.DataFrame:
    """Couples bénévole × poste (911 × 277) avec correspondances au niveau poste."""
    b = benevole_profile(s)[["benevole_id", "permis_conduire", "vehicule_personnel", "permis_effectif_metier", "permis_deduit_du_vehicule"]]
    p = s.postes[
        ["poste_id", "association_id", "type_code", "mode_code", "permis_requis", "vehicule_requis", "statut_actuel"]
    ].rename(columns={"statut_actuel": "poste_statut_snapshot"})
    a = s.associations[["association_id", "statut_actuel"]].rename(columns={"statut_actuel": "association_statut_snapshot"})
    p = p.merge(a, on="association_id", how="left", validate="many_to_one")
    pp = b.merge(p, how="cross")
    tw = s.types_souhaites.assign(f_type_match=1)
    mw = s.modes_souhaites.assign(f_mode_match=1)
    pp = pp.merge(tw, on=["benevole_id", "type_code"], how="left").merge(mw, on=["benevole_id", "mode_code"], how="left")
    pp[["f_type_match", "f_mode_match"]] = pp[["f_type_match", "f_mode_match"]].fillna(0).astype(int)
    pp["f_type_mode_match"] = pp["f_type_match"] * pp["f_mode_match"]
    # Règle métier 2 : permis effectif = permis déclaré OU véhicule déclaré ; jamais d'exclusion.
    pp["f_permis_compatible"] = ((pp["permis_requis"] == 0) | (pp["permis_effectif_metier"] == 1)).astype(int)
    pp["f_vehicule_compatible"] = ((pp["vehicule_requis"] == 0) | (pp["vehicule_personnel"] == 1)).astype(int)
    pp["f_mobilite_compatible"] = pp["f_permis_compatible"] * pp["f_vehicule_compatible"]
    pp["f_poste_et_association_actifs_snapshot"] = pp["poste_statut_snapshot"] * pp["association_statut_snapshot"]
    pp["departage"] = stable_uniform(seed, pp["benevole_id"], pp["poste_id"])
    return pp.sort_values(["benevole_id", "poste_id"], kind="mergesort").reset_index(drop=True)


def select_representative(pp: pd.DataFrame, score_col: str) -> pd.DataFrame:
    """Un poste représentatif par (bénévole, association) : score max, puis départage stable.

    Le départage utilise un hash reproductible, jamais l'identifiant comme pertinence.
    """
    ordered = pp.sort_values(
        ["benevole_id", "association_id", score_col, "departage"],
        ascending=[True, True, False, True],
        kind="mergesort",
    )
    return ordered.drop_duplicates(["benevole_id", "association_id"], keep="first")


def build_candidates(s: Silver, seed: str) -> pd.DataFrame:
    """Gold canonique des candidats : bénévole × association ayant ≥1 poste (102).

    Le poste représentatif canonique est choisi SANS statut snapshot :
    score_canonique = f_type_match + f_mode_match + 0,5·f_mobilite_compatible.
    """
    pp = post_pairs(s, seed)
    pp["score_poste_canonique"] = pp["f_type_match"] + pp["f_mode_match"] + 0.5 * pp["f_mobilite_compatible"]
    agg = pp.groupby(["benevole_id", "association_id"]).agg(
        n_postes_association=("poste_id", "size"),
        n_postes_type_match=("f_type_match", "sum"),
        n_postes_mode_match=("f_mode_match", "sum"),
        n_postes_type_mode_match=("f_type_mode_match", "sum"),
        n_postes_mobilite_compatible=("f_mobilite_compatible", "sum"),
    ).reset_index()
    agg["f_type_match_any"] = (agg["n_postes_type_match"] > 0).astype(int)
    agg["f_mode_match_any"] = (agg["n_postes_mode_match"] > 0).astype(int)
    agg["f_type_mode_match_any"] = (agg["n_postes_type_mode_match"] > 0).astype(int)
    agg["f_type_match_part"] = (agg["n_postes_type_match"] / agg["n_postes_association"]).round(4)
    agg["f_mode_match_part"] = (agg["n_postes_mode_match"] / agg["n_postes_association"]).round(4)

    rep = select_representative(pp, "score_poste_canonique")[
        [
            "benevole_id", "association_id", "poste_id", "f_type_match", "f_mode_match", "f_type_mode_match",
            "permis_requis", "vehicule_requis", "f_permis_compatible", "f_vehicule_compatible",
            "f_mobilite_compatible", "poste_statut_snapshot",
        ]
    ].rename(
        columns={
            "poste_id": "poste_representatif_id",
            "f_type_match": "rep_type_match",
            "f_mode_match": "rep_mode_match",
            "f_type_mode_match": "rep_type_mode_match",
            "permis_requis": "rep_permis_requis",
            "vehicule_requis": "rep_vehicule_requis",
            "f_permis_compatible": "rep_permis_compatible",
            "f_vehicule_compatible": "rep_vehicule_compatible",
            "f_mobilite_compatible": "rep_mobilite_compatible",
            "poste_statut_snapshot": "rep_poste_statut_snapshot",
        }
    )
    cand = agg.merge(rep, on=["benevole_id", "association_id"], how="left", validate="one_to_one")

    # Attributs descriptifs du poste représentatif (libellés de référence pour l'explication).
    pub = (
        s.poste_publics.merge(s.ref_publics, left_on="public_code", right_on="code", how="left")
        .sort_values(["poste_id", "public_code"])
        .groupby("poste_id")
        .agg(rep_publics_codes=("public_code", "|".join), rep_publics_libelles=("libelle", "|".join))
    )
    post = (
        s.postes.merge(s.ref_types.rename(columns={"code": "type_code", "libelle": "rep_type_libelle"}), on="type_code", how="left")
        .merge(s.ref_modes[["code", "libelle"]].rename(columns={"code": "mode_code", "libelle": "rep_mode_libelle"}), on="mode_code", how="left")
        .join(pub, on="poste_id")
    )
    post = post[
        [
            "poste_id", "type_code", "rep_type_libelle", "mode_code", "rep_mode_libelle", "rep_publics_codes",
            "rep_publics_libelles", "contact_public", "competence_pro_souhaitee", "formation_assuree",
            "frais_rembourses", "capacite_postes",
        ]
    ].rename(
        columns={
            "poste_id": "poste_representatif_id",
            "type_code": "rep_type_code",
            "mode_code": "rep_mode_code",
            "contact_public": "rep_contact_public",
            "competence_pro_souhaitee": "rep_competence_pro_souhaitee",
            "formation_assuree": "rep_formation_assuree",
            "frais_rembourses": "rep_frais_rembourses",
            "capacite_postes": "rep_capacite_postes",
        }
    )
    cand = cand.merge(post, on="poste_representatif_id", how="left", validate="many_to_one")

    bp = benevole_profile(s)[
        [
            "benevole_id", "annee_accueil", "nb_types_souhaites", "nb_modes_souhaites", "souhait_mode_semaine",
            "souhait_mode_weekend", "souhait_mode_permanent", "modes_souhaites_absents_du_catalogue",
            "experience_benevolat_declaree", "permis_conduire", "vehicule_personnel", "permis_effectif_metier",
            "permis_deduit_du_vehicule", "zone_residence", "departement_benevole",
        ]
    ]
    ap = association_profile(s)[
        [
            "association_id", "domaine_code", "domaine_libelle_reference", "taille_salaries", "taille_benevoles",
            "cotisation_benevole_demandee", "zone_siege", "departement_siege", "statut_actuel",
            "n_postes_actifs_snapshot", "n_types_postes_distincts",
        ]
    ].rename(columns={"statut_actuel": "association_statut_snapshot"})
    cand = cand.merge(bp, on="benevole_id", how="left", validate="many_to_one").merge(
        ap, on="association_id", how="left", validate="many_to_one"
    )

    # Géographie : signal départemental (pas une distance). NA = non déterminable.
    known = cand["departement_benevole"].notna() & cand["departement_siege"].notna()
    cand["meme_departement"] = pd.array(
        np.where(known, (cand["departement_benevole"] == cand["departement_siege"]).astype(int), pd.NA), dtype="Int64"
    )
    cand["comparaison_departement"] = np.select(
        [~known, cand["departement_benevole"] == cand["departement_siege"]],
        ["NON_DETERMINABLE", "MEME_DEPARTEMENT"],
        default="DEPARTEMENTS_DIFFERENTS",
    )
    cand["departement_benevole_inconnu"] = cand["departement_benevole"].isna().astype(int)
    cand["departement_siege_inconnu"] = cand["departement_siege"].isna().astype(int)
    cand["distance_km_calculable"] = 0

    # Indicateurs d'indisponibilité de l'information (jamais imputés).
    cand["affinite_domaine_calculable"] = 0
    cand["affinite_public_calculable"] = 0
    cand["date_debut_poste_disponible"] = 0
    cand["disponibilite_reelle_verifiee"] = 0

    # Catalogues (appartenance), statut = photo du 09/10/2026.
    cand["catalogue_elargi"] = 1
    cand["catalogue_associations_actives_tous_postes"] = (cand["association_statut_snapshot"] == 1).astype(int)
    cand["catalogue_snapshot_actif"] = (
        (cand["association_statut_snapshot"] == 1) & (cand["n_postes_actifs_snapshot"] > 0)
    ).astype(int)
    cand["label_etat"] = "NON_ETIQUETE"
    cand["snapshot_ref"] = "2026-10-09"

    cand = cand.sort_values(["benevole_id", "association_id"], kind="mergesort").reset_index(drop=True)
    return cand[CANDIDATE_COLUMNS]


CANDIDATE_COLUMNS = [
    # clés
    "benevole_id", "association_id", "poste_representatif_id", "snapshot_ref", "label_etat",
    # correspondances type / mode (association, tous postes)
    "n_postes_association", "n_postes_type_match", "n_postes_mode_match", "n_postes_type_mode_match",
    "f_type_match_any", "f_mode_match_any", "f_type_mode_match_any", "f_type_match_part", "f_mode_match_part",
    # poste représentatif canonique
    "rep_type_match", "rep_mode_match", "rep_type_mode_match", "rep_type_code", "rep_type_libelle",
    "rep_mode_code", "rep_mode_libelle", "rep_publics_codes", "rep_publics_libelles",
    "rep_contact_public", "rep_competence_pro_souhaitee", "rep_formation_assuree", "rep_frais_rembourses",
    "rep_capacite_postes",
    # mobilité
    "permis_conduire", "vehicule_personnel", "permis_effectif_metier", "permis_deduit_du_vehicule",
    "rep_permis_requis", "rep_vehicule_requis", "rep_permis_compatible", "rep_vehicule_compatible",
    "rep_mobilite_compatible", "n_postes_mobilite_compatible",
    # géographie
    "zone_residence", "zone_siege", "departement_benevole", "departement_siege", "meme_departement",
    "comparaison_departement", "departement_benevole_inconnu", "departement_siege_inconnu", "distance_km_calculable",
    # bénévole
    "annee_accueil", "nb_types_souhaites", "nb_modes_souhaites", "souhait_mode_semaine", "souhait_mode_weekend",
    "souhait_mode_permanent", "modes_souhaites_absents_du_catalogue", "experience_benevolat_declaree",
    # association
    "domaine_code", "domaine_libelle_reference", "taille_salaries", "taille_benevoles",
    "cotisation_benevole_demandee", "n_types_postes_distincts",
    # non calculables / disponibilité
    "affinite_domaine_calculable", "affinite_public_calculable", "date_debut_poste_disponible",
    "disponibilite_reelle_verifiee",
    # statut snapshot (production uniquement)
    "association_statut_snapshot", "rep_poste_statut_snapshot", "n_postes_actifs_snapshot",
    "catalogue_elargi", "catalogue_associations_actives_tous_postes", "catalogue_snapshot_actif",
]


def build_decisions(s: Silver, split_cfg: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Contextes de décision et positifs observés.

    - contexte = (benevole_id, annee_orientation) : l'année est la granularité temporelle
      maximale disponible (pas d'horodatage précis) ;
    - les 37 bénévoles sans orientation forment des contextes « SANS_ORIENTATION »
      (utilisables pour recommander, pas pour évaluer) ;
    - split : par bénévole, selon l'année de sa PREMIÈRE orientation.
    """
    o = s.orientations
    pos = (
        o.groupby(["benevole_id", "annee_orientation", "association_id"])
        .agg(nb_evenements_orientation=("orientation_id", "size"), nb_postes_distincts=("poste_id", "nunique"))
        .reset_index()
    )
    pos["decision_id"] = pos["benevole_id"] + "|" + pos["annee_orientation"].astype(str)
    pos["orientation_observee"] = 1
    pos["statut_label"] = "ACCORD_BENEVOLE_OBSERVE_SANS_PREUVE_DE_MISSION"

    first = o.groupby("benevole_id")["annee_orientation"].min()
    split_of_year = {}
    for name, key in (("train", "train_annees"), ("validation", "validation_annees"), ("test", "test_annees")):
        for y in split_cfg[key]:
            split_of_year[int(y)] = name
    split_by_ben = first.map(lambda y: split_of_year.get(int(y), "hors_periode"))

    dec = (
        pos.groupby(["decision_id", "benevole_id", "annee_orientation"])
        .agg(
            nb_associations_positives=("association_id", "nunique"),
            nb_evenements_orientation=("nb_evenements_orientation", "sum"),
        )
        .reset_index()
    )
    dec["type_contexte"] = "DECISION_OBSERVEE"
    sans = s.benevoles.loc[~s.benevoles["benevole_id"].isin(o["benevole_id"]), ["benevole_id"]].copy()
    sans["decision_id"] = sans["benevole_id"] + "|SANS_ORIENTATION"
    sans["annee_orientation"] = pd.NA
    sans["nb_associations_positives"] = 0
    sans["nb_evenements_orientation"] = 0
    sans["type_contexte"] = "PROFIL_SANS_ORIENTATION"
    dec = pd.concat([dec, sans[dec.columns]], ignore_index=True)
    dec = dec.merge(s.benevoles[["benevole_id", "annee_accueil"]], on="benevole_id", how="left", validate="many_to_one")
    dec["annee_orientation"] = dec["annee_orientation"].astype("Int64")
    dec["delai_accueil_orientation_annees"] = (dec["annee_orientation"] - dec["annee_accueil"]).astype("Int64")
    dec["annee_premiere_orientation_benevole"] = dec["benevole_id"].map(first).astype("Int64")
    dec["split_temporel"] = dec["benevole_id"].map(split_by_ben).fillna("hors_evaluation")
    dec = dec.sort_values(["decision_id"], kind="mergesort").reset_index(drop=True)
    pos = pos.merge(dec[["decision_id", "split_temporel"]], on="decision_id", how="left", validate="many_to_one")
    pos = pos[
        [
            "decision_id", "benevole_id", "annee_orientation", "association_id", "orientation_observee",
            "nb_evenements_orientation", "nb_postes_distincts", "statut_label", "split_temporel",
        ]
    ].sort_values(["decision_id", "association_id"], kind="mergesort").reset_index(drop=True)
    return dec, pos
