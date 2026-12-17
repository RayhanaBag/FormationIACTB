"""Métriques de liste courte (associations dédupliquées).

Toutes les métriques comparent une liste ordonnée d'associations DISTINCTES aux
associations historiquement orientées pour une décision. Un non-choix historique
n'est PAS une preuve d'inadéquation : la « précision » est donc une précision
OBSERVÉE, sous l'hypothèse (non vérifiable) que tout le catalogue était disponible.
"""
from __future__ import annotations

import math
from collections import Counter
from math import comb

import numpy as np


def recall_at_k(ranked: list[str], positives: set[str], k: int) -> float:
    """|top-k ∩ positifs| / |positifs|."""
    if not positives:
        return float("nan")
    return len(set(ranked[:k]) & positives) / len(positives)


def recall_norm_at_k(ranked: list[str], positives: set[str], k: int) -> float:
    """|top-k ∩ positifs| / min(k, |positifs|) : atteint 1 même si |positifs| > k."""
    if not positives:
        return float("nan")
    return len(set(ranked[:k]) & positives) / min(k, len(positives))


def precision_at_k(ranked: list[str], positives: set[str], k: int) -> float:
    """Précision observée : |top-k ∩ positifs| / k."""
    return len(set(ranked[:k]) & positives) / k


def hit_at_k(ranked: list[str], positives: set[str], k: int) -> float:
    return float(bool(set(ranked[:k]) & positives))


def ndcg_at_k(ranked: list[str], positives: set[str], k: int) -> float:
    """NDCG binaire, gains 1 pour une association orientée."""
    if not positives:
        return float("nan")
    dcg = sum(1.0 / math.log2(i + 2) for i, a in enumerate(ranked[:k]) if a in positives)
    idcg = sum(1.0 / math.log2(i + 2) for i in range(min(k, len(positives))))
    return dcg / idcg


def random_expectations(n_candidates: int, n_pos: int, k: int) -> dict:
    """Espérances exactes d'un classement aléatoire uniforme (référence analytique)."""
    k = min(k, n_candidates)
    exp_hits = k * n_pos / n_candidates
    p_hit = 1 - comb(n_candidates - n_pos, k) / comb(n_candidates, k)
    return {
        "recall": exp_hits / n_pos,
        "recall_norm": exp_hits / min(k, n_pos),
        "precision": exp_hits / k,
        "hit": p_hit,
    }


def list_diversity(lists: dict[str, list[str]], domaine_of: dict[str, str], n_catalogue: int, k: int) -> dict:
    """Couverture, concentration et diversité intra-liste des recommandations."""
    counts: Counter = Counter()
    doms = []
    for ranked in lists.values():
        top = ranked[:k]
        counts.update(top)
        doms.append(len({domaine_of.get(a) for a in top}) / max(1, len(top)))
    total = sum(counts.values())
    top5 = sum(c for _, c in counts.most_common(5))
    vals = np.sort(np.array([counts.get(a, 0) for a in domaine_of.keys()], dtype=float))
    n = len(vals)
    gini = float((2 * np.arange(1, n + 1) - n - 1).dot(vals) / (n * vals.sum())) if vals.sum() > 0 else float("nan")
    return {
        "couverture_associations": len(counts) / n_catalogue,
        "nb_associations_recommandees": len(counts),
        "part_top5_associations": top5 / total if total else float("nan"),
        "gini_expositions": gini,
        "diversite_domaines_intra_liste": float(np.mean(doms)) if doms else float("nan"),
    }
