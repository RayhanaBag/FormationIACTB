"""Référentiels officiels : 16 modes, codes texte, ambiguïté du code 003 des tranches d'âge."""
from __future__ import annotations

import sqlite3

import pytest

MODES = {
    "001": "Poste Permanent", "002": "Poste Mission", "003": "Poste Ponctuel",
    "004": "Collectes alimentaires semaine", "005": "Collectes alimentaires week-end",
    "006": "Organisation de manifestations semaine", "007": "Organisation de manifestations week-end",
    "008": "Courriers  Téléphone semaine", "009": "Courriers Téléphone week-end",
    "010": "Emballage cadeaux semaine", "011": "Emballage cadeaux week-end",
    "012": "Quêtes semaine", "013": "Quêtes week-end",
    "014": "Transport-Accompagnement semaine", "015": "Transport-Accompagnement week-end",
    "016": "Coopérateur",
}


@pytest.fixture(scope="module")
def cx(root):
    c = sqlite3.connect(root / "data/silver/ctb_silver.sqlite")
    yield c
    c.close()


def test_sixteen_official_modes_exact_mapping(cx):
    assert dict(cx.execute("SELECT code, libelle FROM ref_modes_benevolat")) == MODES


def test_codes_are_text_with_leading_zeros(cx):
    for t in ("ref_modes_benevolat", "ref_types_poste", "ref_types_public", "ref_domaines"):
        codes = [r[0] for r in cx.execute(f"SELECT code FROM {t}")]
        assert all(isinstance(c, str) for c in codes)
    assert cx.execute("SELECT typeof(code) FROM ref_modes_benevolat WHERE code='001'").fetchone()[0] == "text"


def test_age_range_code_003_ambiguity_preserved(cx):
    rows = cx.execute("SELECT id, libelle FROM ref_tranches_age WHERE code='003' ORDER BY id").fetchall()
    assert [r[0] for r in rows] == [3, 4]  # deux tranches distinctes, non fusionnées
    assert rows[0][1] != rows[1][1]


@pytest.mark.parametrize("table,col,ref", [
    ("associations", "domaine_code", "ref_domaines"), ("postes", "type_code", "ref_types_poste"),
    ("postes", "mode_code", "ref_modes_benevolat"), ("benevole_types_souhaites", "type_code", "ref_types_poste"),
    ("benevole_modes_souhaites", "mode_code", "ref_modes_benevolat"), ("poste_publics", "public_code", "ref_types_public"),
])
def test_all_used_codes_are_mapped(cx, table, col, ref):
    assert cx.execute(f"SELECT COUNT(*) FROM {table} t LEFT JOIN {ref} r ON t.{col}=r.code WHERE r.id IS NULL").fetchone()[0] == 0


def test_source_labels_match_reference(cx):
    assert cx.execute("SELECT COUNT(*) FROM postes p JOIN ref_types_poste r ON p.type_code=r.code WHERE p.type_libelle!=r.libelle").fetchone()[0] == 0
    assert cx.execute("SELECT COUNT(*) FROM postes p JOIN ref_modes_benevolat r ON p.mode_code=r.code WHERE p.mode_libelle!=r.libelle").fetchone()[0] == 0
