"""Lecture de la couche Silver (SQLite) en DataFrames typés.

Les codes de référentiel sont lus en TEXTE (zéros initiaux préservés).
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .paths import SILVER_DB


@dataclass
class Silver:
    benevoles: pd.DataFrame
    associations: pd.DataFrame
    postes: pd.DataFrame
    orientations: pd.DataFrame
    types_souhaites: pd.DataFrame
    modes_souhaites: pd.DataFrame
    poste_publics: pd.DataFrame
    mobilite: pd.DataFrame
    ref_types: pd.DataFrame
    ref_modes: pd.DataFrame
    ref_publics: pd.DataFrame
    ref_domaines: pd.DataFrame


def load_silver(db: Path | str = SILVER_DB) -> Silver:
    cx = sqlite3.connect(db)
    try:
        q = lambda sql: pd.read_sql_query(sql, cx)  # noqa: E731
        s = Silver(
            benevoles=q("SELECT * FROM benevoles ORDER BY benevole_id"),
            associations=q("SELECT * FROM associations ORDER BY association_id"),
            postes=q("SELECT * FROM postes ORDER BY poste_id"),
            orientations=q("SELECT * FROM orientations ORDER BY orientation_id"),
            types_souhaites=q("SELECT * FROM benevole_types_souhaites"),
            modes_souhaites=q("SELECT * FROM benevole_modes_souhaites"),
            poste_publics=q("SELECT * FROM poste_publics"),
            mobilite=q("SELECT * FROM v_benevole_mobilite_metier ORDER BY benevole_id"),
            ref_types=q("SELECT code, libelle FROM ref_types_poste"),
            ref_modes=q("SELECT code, libelle, description FROM ref_modes_benevolat"),
            ref_publics=q("SELECT code, libelle FROM ref_types_public"),
            ref_domaines=q("SELECT code, libelle FROM ref_domaines"),
        )
    finally:
        cx.close()
    return s
