"""Chemins du projet et chargement de la configuration."""
from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
BRONZE = DATA / "bronze"
SILVER = DATA / "silver"
GOLD = DATA / "gold"
GOLD_CANON = GOLD / "canonique"
SILVER_DB = SILVER / "ctb_silver.sqlite"
REPORTS = ROOT / "reports"
OUTPUTS = ROOT / "outputs"
DOCS = ROOT / "docs"
CONFIGS = ROOT / "configs"


def load_config(path: Path | str | None = None) -> dict:
    """Charge configs/ranking.yaml (ou un autre fichier YAML)."""
    p = Path(path) if path else CONFIGS / "ranking.yaml"
    with p.open(encoding="utf-8") as fp:
        return yaml.safe_load(fp)
