"""Bronze (immuabilité, volumes, clés) et Silver (intégrité, traçabilité, règles)."""
from __future__ import annotations

import hashlib
import json
import sqlite3

import pandas as pd
import pytest

EXPECTED = {"benevoles": 911, "associations": 158, "postes": 277, "orientations": 1749}
PK = {"benevoles": "benevole_id", "associations": "association_id", "postes": "poste_id", "orientations": "orientation_id"}


@pytest.fixture(scope="module")
def manifest(root):
    return json.loads((root / "data/bronze/manifest.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def bronze(root):
    return {t: pd.read_csv(root / f"data/bronze/{t}.csv", dtype=str, keep_default_na=False) for t in EXPECTED}


@pytest.fixture(scope="module")
def cx(root):
    c = sqlite3.connect(root / "data/silver/ctb_silver.sqlite")
    yield c
    c.close()


@pytest.mark.parametrize("table", EXPECTED)
def test_bronze_sha256_matches_manifest(root, manifest, table):
    raw = (root / f"data/bronze/{table}.csv").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == manifest["files"][f"{table}.csv"]["sha256"]


def test_bronze_sha256_matches_original_archive_values(manifest):
    # Empreintes publiées dans l'archive du 17/12/2026 : la source n'a pas bougé.
    assert manifest["files"]["benevoles.csv"]["sha256"].startswith("5fcf6764579b61c8")
    assert manifest["files"]["orientations.csv"]["sha256"].startswith("b1907ecb72906ded")
    assert manifest["batch_id"] == "ctb_20261009_45c9e74fa5ed"


@pytest.mark.parametrize("table,n", EXPECTED.items())
def test_bronze_volumes_and_primary_keys(bronze, table, n):
    df = bronze[table]
    assert len(df) == n
    assert df[PK[table]].is_unique
    assert (df != "").all().all(), "cellule vide inattendue"


def test_bronze_parametres_checksums(root):
    ver = json.loads((root / "data/bronze/parametres/verification.json").read_text(encoding="utf-8"))
    assert len(ver["tables"]) == 11
    for t, info in ver["tables"].items():
        raw = (root / f"data/bronze/parametres/{t}.csv").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == info["sha256"], t


def test_foreign_keys_bronze(bronze):
    b, a, p, o = (bronze[t] for t in ("benevoles", "associations", "postes", "orientations"))
    assert o["benevole_id"].isin(b["benevole_id"]).all()
    assert o["poste_id"].isin(p["poste_id"]).all()
    assert p["association_id"].isin(a["association_id"]).all()
    m = o.merge(p[["poste_id", "association_id"]], on="poste_id", suffixes=("", "_p"))
    assert (m["association_id"] == m["association_id_p"]).all()


def test_silver_integrity(cx):
    assert cx.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    assert cx.execute("PRAGMA foreign_key_check").fetchall() == []
    for t, n in EXPECTED.items():
        assert cx.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] == n


def test_silver_link_tables_equal_bronze_tokens(cx, bronze):
    for t, c, link in (("benevoles", "types_souhaites", "benevole_types_souhaites"),
                       ("benevoles", "modes_souhaites", "benevole_modes_souhaites"),
                       ("postes", "publics_codes", "poste_publics")):
        assert cx.execute(f"SELECT COUNT(*) FROM {link}").fetchone()[0] == bronze[t][c].str.split("|").map(len).sum()


@pytest.mark.parametrize("table", EXPECTED)
def test_silver_row_traceability_to_bronze(root, cx, table):
    lines = (root / f"data/bronze/{table}.csv").read_bytes().splitlines(keepends=True)
    for pk, num, h in cx.execute(f"SELECT {PK[table]}, raw_row_number, raw_row_sha256 FROM {table}"):
        assert hashlib.sha256(lines[num - 1]).hexdigest() == h
        assert lines[num - 1].decode().startswith(pk + ",")


def test_rule_vehicle_implies_licence_with_trace(cx):
    rows = cx.execute("""SELECT b.permis_conduire, b.vehicule_personnel, v.permis_effectif_metier, v.permis_deduit_du_vehicule
                         FROM benevoles b JOIN v_benevole_mobilite_metier v USING(benevole_id)""").fetchall()
    deduced = [r for r in rows if r[3] == 1]
    assert len(deduced) == 16
    assert all(r[0] == 0 and r[1] == 1 and r[2] == 1 for r in deduced)  # source conservée, inférence tracée
    assert all(r[2] == int(r[0] == 1 or r[1] == 1) for r in rows)


def test_department_views_do_not_invent(cx):
    assert cx.execute("SELECT COUNT(*) FROM v_benevole_departement WHERE departement_residence='31'").fetchone()[0] == 324
    assert cx.execute("SELECT COUNT(*) FROM v_benevole_departement WHERE departement_residence IS NULL").fetchone()[0] == 587
    assert cx.execute("SELECT COUNT(DISTINCT departement_siege) FROM v_association_departement").fetchone()[0] == 1


def test_quality_events_preserved(cx):
    assert cx.execute("SELECT COUNT(*) FROM quality_events").fetchone()[0] == 570
