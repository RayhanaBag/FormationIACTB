"""Gold canonique et features : grain, labels, règles métier, absence de fuite."""
from __future__ import annotations

import pandas as pd

from ctb.features import FEATURES, FEATURES_BY_NAME, build_candidates, build_decisions, post_pairs
from ctb.features.build import CANDIDATE_COLUMNS
from ctb.silver import Silver


# ---------------- Gold réel ----------------
def test_gold_candidates_grain(gold_candidats):
    assert len(gold_candidats) == 911 * 102
    assert not gold_candidats.duplicated(["benevole_id", "association_id"]).any()
    assert set(gold_candidats["label_etat"]) == {"NON_ETIQUETE"}


def test_gold_positives_grain_and_events(gold_positifs, gold_candidats):
    assert len(gold_positifs) == 1705
    assert not gold_positifs.duplicated(["decision_id", "association_id"]).any()
    assert gold_positifs["nb_evenements_orientation"].sum() == 1749
    assert gold_positifs["association_id"].isin(set(gold_candidats["association_id"])).all()
    assert set(gold_positifs["orientation_observee"]) == {1}


def test_gold_contexts_and_split_by_volunteer(gold_contextes):
    obs = gold_contextes[gold_contextes["type_contexte"] == "DECISION_OBSERVEE"]
    assert len(obs) == 878
    assert (gold_contextes["type_contexte"] == "PROFIL_SANS_ORIENTATION").sum() == 37
    # tous les événements d'un bénévole dans le même ensemble
    assert obs.groupby("benevole_id")["split_temporel"].nunique().max() == 1
    counts = obs.groupby("split_temporel").size().to_dict()
    assert counts == {"train": 565, "validation": 187, "test": 126}


def test_every_gold_column_is_documented(gold_candidats):
    assert list(gold_candidats.columns) == CANDIDATE_COLUMNS
    assert set(CANDIDATE_COLUMNS) == set(FEATURES_BY_NAME)
    assert all(f.formule and f.source and f.usage for f in FEATURES)


def test_snapshot_status_columns_flagged_production_only():
    for c in ("association_statut_snapshot", "rep_poste_statut_snapshot", "n_postes_actifs_snapshot"):
        assert FEATURES_BY_NAME[c].usage == "PRODUCTION_SEULE"
    assert all(f.usage != "CLASSEMENT" for f in FEATURES if f.usage == "CLE" or f.nom.endswith("_id"))


def test_department_semantics_real(gold_candidats):
    g = gold_candidats
    unknown = (g["departement_benevole"] == "") | (g["departement_siege"] == "")
    assert (g.loc[unknown, "meme_departement"] == "").all()
    assert (g.loc[unknown, "comparaison_departement"] == "NON_DETERMINABLE").all()
    assert set(g.loc[~unknown, "meme_departement"]) == {"1"}
    assert set(g["departement_benevole"]) <= {"", "31"}
    assert set(g["distance_km_calculable"]) == {"0"}


def test_unavailable_information_flags(gold_candidats):
    for c in ("affinite_domaine_calculable", "affinite_public_calculable", "date_debut_poste_disponible", "disponibilite_reelle_verifiee"):
        assert set(gold_candidats[c]) == {"0"}


def test_representative_post_belongs_to_association(gold_candidats, silver):
    p2a = silver.postes.set_index("poste_id")["association_id"]
    assert (gold_candidats["poste_representatif_id"].map(p2a) == gold_candidats["association_id"]).all()


def test_no_leakage_features_independent_of_orientations(silver):
    """Les features de candidats ne doivent pas changer si l'on retire toutes les orientations."""
    no_orient = Silver(**{**silver.__dict__, "orientations": silver.orientations.head(0)})
    a = build_candidates(silver, "seed")
    b = build_candidates(no_orient, "seed")
    pd.testing.assert_frame_equal(a, b)


def test_no_leakage_features_independent_of_status(silver):
    """Le poste représentatif canonique et les correspondances ne dépendent pas du statut snapshot."""
    flipped = Silver(**{**silver.__dict__, "postes": silver.postes.assign(statut_actuel=1 - silver.postes["statut_actuel"])})
    a = build_candidates(silver, "seed")
    b = build_candidates(flipped, "seed")
    assert (a["poste_representatif_id"] == b["poste_representatif_id"]).all()


# ---------------- Règles sur mini-jeu synthétique ----------------
def test_vehicle_without_licence_is_licence_compatible(mini_silver):
    pp = post_pairs(mini_silver, "s")
    r = pp[(pp["benevole_id"] == "B1") & (pp["poste_id"] == "P1")].iloc[0]  # P1 exige permis + véhicule
    assert r["permis_effectif_metier"] == 1 and r["permis_deduit_du_vehicule"] == 1
    assert r["f_permis_compatible"] == 1 and r["f_vehicule_compatible"] == 1
    r2 = pp[(pp["benevole_id"] == "B2") & (pp["poste_id"] == "P1")].iloc[0]
    assert r2["f_mobilite_compatible"] == 0


def test_no_candidate_excluded_by_preferences_or_mobility(mini_silver):
    cand = build_candidates(mini_silver, "s")
    assert len(cand) == 3 * 6  # tous les couples bénévole × association ayant un poste
    assert (cand.loc[cand["benevole_id"] == "B3", "f_mode_match_any"] == 0).all()
    assert (cand.loc[cand["benevole_id"] == "B3", "modes_souhaites_absents_du_catalogue"] == 1).all()


def test_type_mode_matching_and_aggregates(mini_silver):
    cand = build_candidates(mini_silver, "s").set_index(["benevole_id", "association_id"])
    r = cand.loc[("B1", "A1")]
    assert r["n_postes_association"] == 2 and r["n_postes_type_match"] == 1 and r["n_postes_mode_match"] == 2
    assert r["poste_representatif_id"] == "P1" and r["rep_type_mode_match"] == 1
    assert cand.loc[("B2", "A6"), "rep_type_match"] == 1  # type 003 souhaité par B2


def test_unknown_department_is_na_not_mismatch(mini_silver):
    cand = build_candidates(mini_silver, "s").set_index(["benevole_id", "association_id"])
    assert pd.isna(cand.loc[("B2", "A1"), "meme_departement"])
    assert cand.loc[("B2", "A1"), "comparaison_departement"] == "NON_DETERMINABLE"
    assert pd.isna(cand.loc[("B1", "A4"), "meme_departement"])
    assert cand.loc[("B1", "A1"), "meme_departement"] == 1


def test_week_and_weekend_flags(mini_silver):
    cand = build_candidates(mini_silver, "s").drop_duplicates("benevole_id").set_index("benevole_id")
    assert cand.loc["B3", "souhait_mode_semaine"] == 1 and cand.loc["B3", "souhait_mode_weekend"] == 1
    assert cand.loc["B1", "souhait_mode_permanent"] == 1


def test_decisions_aggregate_multiple_posts_same_association(mini_silver):
    s = mini_silver
    s.orientations = pd.DataFrame([
        {"orientation_id": "O1", "benevole_id": "B1", "poste_id": "P1", "association_id": "A1", "annee_orientation": 2024},
        {"orientation_id": "O2", "benevole_id": "B1", "poste_id": "P7", "association_id": "A1", "annee_orientation": 2024},
        {"orientation_id": "O3", "benevole_id": "B1", "poste_id": "P3", "association_id": "A3", "annee_orientation": 2025},
    ])
    dec, pos = build_decisions(s, {"train_annees": [2024], "validation_annees": [2025], "test_annees": []})
    assert len(pos) == 2  # A1 (2 événements agrégés) + A3
    a1 = pos[pos["association_id"] == "A1"].iloc[0]
    assert a1["nb_evenements_orientation"] == 2 and a1["nb_postes_distincts"] == 2
    # B1 assigné au split de sa PREMIÈRE année (2024 -> train) pour ses deux décisions
    assert set(dec.loc[dec["benevole_id"] == "B1", "split_temporel"]) == {"train"}
    assert set(dec.loc[dec["benevole_id"] != "B1", "type_contexte"]) == {"PROFIL_SANS_ORIENTATION"}
