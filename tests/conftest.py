"""Fixtures partagées : données réelles (Silver/Gold) et mini-jeux synthétiques pour les règles."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ctb.paths import GOLD_CANON, load_config  # noqa: E402
from ctb.silver import Silver, load_silver  # noqa: E402


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def cfg() -> dict:
    return load_config()


@pytest.fixture(scope="session")
def silver() -> Silver:
    return load_silver()


@pytest.fixture(scope="session")
def gold_candidats() -> pd.DataFrame:
    return pd.read_csv(GOLD_CANON / "candidats_benevole_association.csv", dtype=str, keep_default_na=False)


@pytest.fixture(scope="session")
def gold_positifs() -> pd.DataFrame:
    return pd.read_csv(GOLD_CANON / "positifs_decision_association.csv", dtype={"association_id": str})


@pytest.fixture(scope="session")
def gold_contextes() -> pd.DataFrame:
    return pd.read_csv(GOLD_CANON / "contextes_decision.csv")


def make_silver(benevoles, associations, postes, types, modes, publics=None, orientations=None) -> Silver:
    """Mini-Silver synthétique (aucune donnée réelle) pour tester les règles isolément."""
    b = pd.DataFrame(benevoles)
    b = b.assign(**{c: b.get(c, 0) for c in ("experience_benevolat_declaree",)})
    mob = pd.DataFrame({
        "benevole_id": b["benevole_id"],
        "permis_declare": b["permis_conduire"],
        "vehicule_declare": b["vehicule_personnel"],
        "permis_effectif_metier": ((b["permis_conduire"] == 1) | (b["vehicule_personnel"] == 1)).astype(int),
        "permis_deduit_du_vehicule": ((b["vehicule_personnel"] == 1) & (b["permis_conduire"] == 0)).astype(int),
    })
    p = pd.DataFrame(postes)
    for c in ("contact_public", "competence_pro_souhaitee", "formation_assuree", "frais_rembourses"):
        p[c] = p.get(c, 0)
    p["capacite_postes"] = "1-9"
    pub = pd.DataFrame(publics) if publics is not None else pd.DataFrame({"poste_id": p["poste_id"], "public_code": "001"})
    o = pd.DataFrame(orientations) if orientations is not None else pd.DataFrame(
        columns=["orientation_id", "benevole_id", "poste_id", "association_id", "annee_orientation"])
    modes_ref = pd.DataFrame({"code": ["001", "002", "003", "004", "005"],
                              "libelle": ["Poste Permanent", "Poste Mission", "Poste Ponctuel",
                                          "Collectes alimentaires semaine", "Collectes alimentaires week-end"],
                              "description": ["Missions récurrentes", None, None, None, None]})
    return Silver(
        benevoles=b, associations=pd.DataFrame(associations), postes=p, orientations=o,
        types_souhaites=pd.DataFrame(types, columns=["benevole_id", "type_code"]),
        modes_souhaites=pd.DataFrame(modes, columns=["benevole_id", "mode_code"]),
        poste_publics=pub, mobilite=mob,
        ref_types=pd.DataFrame({"code": ["001", "002", "003"], "libelle": ["TYPE A", "TYPE B", "TYPE C"]}),
        ref_modes=modes_ref,
        ref_publics=pd.DataFrame({"code": ["001"], "libelle": ["PUBLIC X"]}),
        ref_domaines=pd.DataFrame({"code": ["D01", "D02"], "libelle": ["DOM 1", "DOM 2"]}),
    )


@pytest.fixture
def mini_silver() -> Silver:
    """3 bénévoles, 6 associations (domaines D01/D02), 7 postes."""
    ben = [
        # b1 : 31, véhicule sans permis (règle 2), souhaite type 001 / mode 001
        {"benevole_id": "B1", "annee_accueil": 2024, "permis_conduire": 0, "type_permis": "0", "vehicule_personnel": 1, "zone_residence": "31"},
        # b2 : zone inconnue, ni permis ni véhicule
        {"benevole_id": "B2", "annee_accueil": 2025, "permis_conduire": 0, "type_permis": "0", "vehicule_personnel": 0, "zone_residence": "inconnue_ou_hors31"},
        # b3 : souhaite uniquement des modes absents du catalogue (004/005)
        {"benevole_id": "B3", "annee_accueil": 2025, "permis_conduire": 1, "type_permis": "0", "vehicule_personnel": 1, "zone_residence": "31"},
    ]
    asso = [
        {"association_id": f"A{i}", "association_alias": f"Asso {i}", "domaine_code": d, "domaine_libelle": f"DOM {d[-1]}",
         "taille_salaries": "0", "taille_benevoles": "1-9", "cotisation_benevole_demandee": 0, "zone_siege": z, "statut_actuel": st}
        for i, d, z, st in [(1, "D01", "31", 1), (2, "D01", "31", 1), (3, "D01", "31", 1), (4, "D02", "inconnue_ou_hors31", 1),
                            (5, "D02", "31", 0), (6, "D01", "31", 1)]
    ]
    post = [
        {"poste_id": "P1", "association_id": "A1", "type_code": "001", "mode_code": "001", "permis_requis": 1, "vehicule_requis": 1, "statut_actuel": 1},
        {"poste_id": "P2", "association_id": "A2", "type_code": "001", "mode_code": "001", "permis_requis": 0, "vehicule_requis": 0, "statut_actuel": 0},
        {"poste_id": "P3", "association_id": "A3", "type_code": "002", "mode_code": "002", "permis_requis": 0, "vehicule_requis": 0, "statut_actuel": 1},
        {"poste_id": "P4", "association_id": "A4", "type_code": "001", "mode_code": "001", "permis_requis": 0, "vehicule_requis": 0, "statut_actuel": 1},
        {"poste_id": "P5", "association_id": "A5", "type_code": "001", "mode_code": "001", "permis_requis": 0, "vehicule_requis": 0, "statut_actuel": 1},
        {"poste_id": "P6", "association_id": "A6", "type_code": "003", "mode_code": "003", "permis_requis": 1, "vehicule_requis": 0, "statut_actuel": 1},
        {"poste_id": "P7", "association_id": "A1", "type_code": "002", "mode_code": "001", "permis_requis": 0, "vehicule_requis": 0, "statut_actuel": 1},
    ]
    types = [("B1", "001"), ("B2", "001"), ("B2", "003"), ("B3", "002")]
    modes = [("B1", "001"), ("B2", "001"), ("B3", "004"), ("B3", "005")]
    return make_silver(ben, asso, post, types, modes)
