"""Baseline de classement : 3-5 associations distinctes, pas d'exclusion, explications, configuration."""
from __future__ import annotations

import pandas as pd
import pytest

from ctb.ranking import RankingParams, params_from_config, recommend, score_candidates, select_top


def p(**kw) -> RankingParams:
    base = dict(w_type=1, w_mode=1, w_mobilite=0.5, w_departement=0.5, w_statut=0.25, use_statut=False,
                penalite_domaine=0.0, k_min=3, k_max=5, seed="t", catalogue="elargi")
    base.update(kw)
    return RankingParams(**base)


def test_returns_between_3_and_5_distinct_associations(mini_silver):
    rec = recommend(mini_silver, p())
    for _, g in rec.groupby("benevole_id"):
        assert 3 <= len(g) <= 5
        assert g["association_id"].is_unique
        assert list(g["rang"]) == list(range(1, len(g) + 1))
    assert set(rec["statut_recommandation"]) == {"SUGGESTION_A_VALIDER_PAR_LE_CONSEILLER"}


def test_one_representative_post_per_association(mini_silver):
    rec = recommend(mini_silver, p())
    r = rec[(rec["benevole_id"] == "B1") & (rec["association_id"] == "A1")].iloc[0]
    assert r["poste_id"] == "P1"  # type+mode+mobilité (permis déduit du véhicule) > P7


def test_incompatible_mobility_not_excluded(mini_silver):
    sc = score_candidates(mini_silver, p())
    # B2 n'a ni permis ni véhicule : A6 (permis requis) reste candidate, simplement sans bonus.
    r = sc[(sc["benevole_id"] == "B2") & (sc["association_id"] == "A6")].iloc[0]
    assert r["f_mobilite_compatible"] == 0 and r["pts_mobilite"] == 0
    assert r["pts_type"] == 1


def test_unknown_department_neutral(mini_silver):
    sc = score_candidates(mini_silver, p()).set_index(["benevole_id", "association_id"])
    assert sc.loc[("B2", "A2"), "pts_departement"] == 0  # bénévole inconnu : 0, pas de pénalité
    assert sc.loc[("B1", "A2"), "pts_departement"] == 0.5
    assert sc.loc[("B1", "A4"), "pts_departement"] == 0  # siège inconnu


def test_status_ignored_unless_enabled(mini_silver):
    off = score_candidates(mini_silver, p(use_statut=False))
    on = score_candidates(mini_silver, p(use_statut=True))
    assert (off["pts_statut"] == 0).all()
    assert on["pts_statut"].max() == 0.25


def test_weights_are_configurable(mini_silver):
    sc = score_candidates(mini_silver, p(w_type=3.0, w_mode=0.0)).set_index(["benevole_id", "association_id"])
    assert sc.loc[("B1", "A2"), "pts_type"] == 3.0 and sc.loc[("B1", "A2"), "pts_mode"] == 0


def test_diversity_penalty_promotes_other_domain(mini_silver):
    sc = score_candidates(mini_silver, p(w_departement=0, w_mobilite=0))
    no_div = select_top(sc, p(penalite_domaine=0.0, k_max=3))
    div = select_top(sc, p(penalite_domaine=5.0, k_max=3))
    dom_no = no_div[no_div["benevole_id"] == "B1"]["domaine_code"].nunique()
    dom_div = div[div["benevole_id"] == "B1"]["domaine_code"].nunique()
    assert dom_div >= dom_no and dom_div == 2


def test_deterministic(mini_silver):
    a = recommend(mini_silver, p())
    b = recommend(mini_silver, p())
    pd.testing.assert_frame_equal(a, b)


def test_explanations_and_alerts(mini_silver):
    rec = recommend(mini_silver, p())
    b2 = rec[rec["benevole_id"] == "B2"]
    assert b2["alertes"].str.contains("Département du bénévole inconnu").all()
    assert rec["alertes"].str.contains("Disponibilité non vérifiée").all()
    b1a1 = rec[(rec["benevole_id"] == "B1") & (rec["association_id"] == "A1")].iloc[0]
    assert "permis déduit du véhicule" in b1a1["raisons"]
    assert "Type de mission souhaité" in b1a1["raisons"]


def test_config_file_loads_and_is_flagged_experimental(cfg):
    assert cfg["statut"].startswith("HYPOTHESE_EXPERIMENTALE")
    prod = params_from_config(cfg, "production")
    ev = params_from_config(cfg, "evaluation")
    assert prod.use_statut is True and ev.use_statut is False
    assert prod.w_type == prod.w_mode  # aucune priorité type/mode validée
    assert 3 <= prod.k_min <= prod.k_max <= 5


@pytest.mark.slow
def test_real_data_every_volunteer_gets_5_distinct(silver, cfg):
    rec = recommend(silver, params_from_config(cfg, "production"))
    assert rec["benevole_id"].nunique() == 911
    assert (rec.groupby("benevole_id")["association_id"].nunique() == 5).all()
    assert rec["association_id"].isin(silver.associations.loc[silver.associations["statut_actuel"] == 1, "association_id"]).all()
