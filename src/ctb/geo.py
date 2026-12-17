"""Règles géographiques : source unique = scripts/geo_departement.py.

Le module historique (bibliothèque standard uniquement) est chargé par son chemin
pour ne pas dupliquer la règle : seuls les codes départementaux explicites sont
retenus ; 'inconnue_ou_hors31' reste inconnu (jamais une adresse ni une distance).
"""
from __future__ import annotations

import importlib.util

from .paths import ROOT

_spec = importlib.util.spec_from_file_location("ctb_geo_departement", ROOT / "scripts" / "geo_departement.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

department_from_zone = _mod.department_from_zone
department_comparison = _mod.department_comparison

__all__ = ["department_from_zone", "department_comparison"]
