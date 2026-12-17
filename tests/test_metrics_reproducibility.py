"""Métriques top-k (exemples calculés à la main) et contrôles de reproductibilité."""
from __future__ import annotations

import json
import math

import pandas as pd
import pytest

from ctb.evaluation import hit_at_k, list_diversity, ndcg_at_k, precision_at_k, random_expectations, recall_at_k, recall_norm_at_k
from ctb.features import build_candidates
from ctb.paths import GOLD_CANON
from ctb.utils import sha256_file, stable_uniform

# Liste fictive (consigne §6) : le conseiller a orienté vers A et D ; la méthode propose B, A, C, E, D.
RANKED = ["B", "A", "C", "E", "D"]
POS = {"A", "D"}


def test_recall_precision_hit_on_fictive_list():
    assert recall_at_k(RANKED, POS, 3) == 0.5
    assert recall_at_k(RANKED, POS, 5) == 1.0
    assert precision_at_k(RANKED, POS, 3) == pytest.approx(1 / 3)
    assert precision_at_k(RANKED, POS, 5) == pytest.approx(2 / 5)
    assert hit_at_k(RANKED, POS, 1) == 0.0 and hit_at_k(RANKED, POS, 3) == 1.0


def test_ndcg_on_fictive_list():
    dcg = 1 / math.log2(3) + 1 / math.log2(6)
    idcg = 1 + 1 / math.log2(3)
    assert ndcg_at_k(RANKED, POS, 5) == pytest.approx(dcg / idcg)


def test_recall_norm_when_more_positives_than_k():
    pos = {"A", "B", "C", "D", "E", "F", "G"}
    assert recall_at_k(RANKED, pos, 5) == pytest.approx(5 / 7)
    assert recall_norm_at_k(RANKED, pos, 5) == 1.0


def test_random_expectations():
    e = random_expectations(102, 2, 5)
    assert e["recall"] == pytest.approx(5 / 102)
    # P(aucun positif) = C(100,5)/C(102,5) = (97·96)/(102·101)
    assert e["hit"] == pytest.approx(1 - (97 * 96) / (102 * 101))


def test_coverage_and_concentration():
    lists = {"b1": ["A", "B"], "b2": ["A", "C"]}
    d = list_diversity(lists, {"A": "D1", "B": "D1", "C": "D2", "Z": "D3"}, n_catalogue=4, k=2)
    assert d["couverture_associations"] == 0.75 and d["nb_associations_recommandees"] == 3
    assert d["diversite_domaines_intra_liste"] == 0.75


def test_stable_uniform_is_deterministic_and_seed_dependent():
    s = pd.Series(["x", "y"])
    a = stable_uniform("g", s, s)
    assert (a == stable_uniform("g", s, s)).all()
    assert (a != stable_uniform("h", s, s)).any()
    assert ((0 <= a) & (a < 1)).all()


def test_gold_metadata_hashes_match_files():
    meta = json.loads((GOLD_CANON / "gold_canonique_metadata.json").read_text(encoding="utf-8"))
    for name, h in meta["empreintes_sorties_sha256"].items():
        assert sha256_file(GOLD_CANON / name) == h, name


def test_gold_rebuild_in_memory_equals_file(silver, cfg):
    """Reconstruire le Gold depuis Silver redonne exactement le fichier versionné."""
    rebuilt = build_candidates(silver, str(cfg["departage"]["graine"]))
    on_disk = pd.read_csv(GOLD_CANON / "candidats_benevole_association.csv", dtype=str, keep_default_na=False)
    as_str = rebuilt.astype(object).where(rebuilt.notna(), "").astype(str)
    # même représentation textuelle que to_csv (floats éventuels)
    for c in rebuilt.columns:
        if rebuilt[c].dtype.kind == "f":
            as_str[c] = rebuilt[c].map(lambda v: "" if pd.isna(v) else repr(float(v)))
    pd.testing.assert_frame_equal(as_str.reset_index(drop=True), on_disk, check_dtype=False)


def test_written_text_artifacts_use_lf(root):
    for f in ("reports/quality_checks.json", "reports/04_validation_referentiels.json", "data/gold/prototype_metadata.json",
              "data/bronze/manifest.json", "data/gold/canonique/gold_canonique_metadata.json"):
        assert b"\r\n" not in (root / f).read_bytes(), f
