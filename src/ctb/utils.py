"""Utilitaires déterministes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd


def stable_uniform(seed: str, *cols: pd.Series) -> np.ndarray:
    """Nombre pseudo-aléatoire reproductible dans [0, 1) par ligne.

    Sert UNIQUEMENT au départage d'ex-aequo : sha256(graine|col1|col2...).
    Ne porte aucune information de pertinence (contrairement à un tri par identifiant,
    qui favoriserait systématiquement les mêmes associations).
    """
    keys = cols[0].astype(str)
    for c in cols[1:]:
        keys = keys + "|" + c.astype(str)
    prefix = (seed + "|").encode()
    return np.fromiter(
        (int.from_bytes(hashlib.sha256(prefix + k.encode()).digest()[:8], "big") / 2**64 for k in keys),
        dtype=float,
        count=len(keys),
    )


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fp:
        for chunk in iter(lambda: fp.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, obj) -> None:
    """JSON UTF-8, fins de ligne LF, ordre de clés stable : octet-identique entre OS."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2, default=_default) + "\n", encoding="utf-8", newline="\n")


def write_csv(path: Path, df: pd.DataFrame) -> None:
    """CSV UTF-8 à fins de ligne LF (déterministe entre Windows et Linux)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8", lineterminator="\n")


def _default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    raise TypeError(type(o))
