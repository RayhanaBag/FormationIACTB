"""Protocole d'évaluation hors ligne : split temporel par bénévole, variantes, références.

Ce que mesure ce protocole : la capacité d'une méthode à RETROUVER, dans une liste de
5 associations distinctes, les associations que les conseillers ont historiquement
proposées (avec accord du bénévole). Ce n'est PAS une performance de production :
- le catalogue est la photo du 09/10/2026 (associations/postes peut-être inexistants
  ou fermés à la date de la décision ; aucune date de création) ;
- aucune liste réellement présentée, aucun refus : un non-choix n'est pas un négatif ;
- l'année est la seule granularité temporelle.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..features.build import post_pairs
from ..ranking.baseline import RankingParams, catalogue_associations, params_from_config, score_candidates, select_top
from ..silver import Silver
from ..utils import stable_uniform
from .metrics import hit_at_k, list_diversity, ndcg_at_k, precision_at_k, random_expectations, recall_at_k, recall_norm_at_k

METRICS = {
    "recall": recall_at_k,
    "recall_norm": recall_norm_at_k,
    "precision_obs": precision_at_k,
    "hit": hit_at_k,
    "ndcg": ndcg_at_k,
}


def variants(cfg: dict) -> dict[str, RankingParams]:
    """Variantes de la baseline métier (ablation), toutes SANS statut snapshot sauf le diagnostic."""
    base = params_from_config(cfg, "evaluation")
    pen = base.penalite_domaine
    return {
        "B0_type_mode": params_from_config(cfg, "evaluation", w_mobilite=0.0, w_departement=0.0, penalite_domaine=0.0, nom="B0_type_mode"),
        "B1_type_mode_mobilite": params_from_config(cfg, "evaluation", w_departement=0.0, penalite_domaine=0.0, nom="B1_type_mode_mobilite"),
        "B2_plus_departement": params_from_config(cfg, "evaluation", penalite_domaine=0.0, nom="B2_plus_departement"),
        "B3_plus_diversite": params_from_config(cfg, "evaluation", penalite_domaine=pen, nom="B3_plus_diversite"),
        # Diagnostic de fuite : NON éligible à la sélection.
        "DIAG_fuite_statut_snapshot": params_from_config(cfg, "evaluation", use_statut=True, nom="DIAG_fuite_statut_snapshot"),
    }


def baseline_lists(s: Silver, params: RankingParams, benevoles: list[str], pp: pd.DataFrame) -> dict[str, list[str]]:
    sc = score_candidates(s, params, pp=pp, benevoles=benevoles)
    top = select_top(sc, params)
    return {b: g.sort_values("rang")["association_id"].tolist() for b, g in top.groupby("benevole_id")}


def popularity_lists(train_pos: pd.DataFrame, universe: list[str], benevoles: list[str], seed: str, k: int) -> dict[str, list[str]]:
    """Référence « popularité » : nb de décisions positives par association dans le TRAIN seulement."""
    cnt = train_pos.groupby("association_id")["decision_id"].nunique()
    out = {}
    uni = pd.Series(universe)
    for b in benevoles:
        tie = stable_uniform(seed + "|pop", pd.Series([b] * len(uni)), uni)
        df = pd.DataFrame({"a": universe, "c": uni.map(cnt).fillna(0).to_numpy(), "t": tie})
        out[b] = df.sort_values(["c", "t"], ascending=[False, True])["a"].head(k).tolist()
    return out


def per_decision(lists: dict[str, list[str]], dec: pd.DataFrame, positives: dict[str, set], ks: list[int]) -> pd.DataFrame:
    rows = []
    for r in dec.itertuples():
        ranked = lists[r.benevole_id]
        pos = positives[r.decision_id]
        row = {"decision_id": r.decision_id, "benevole_id": r.benevole_id, "n_pos": len(pos)}
        for k in ks:
            for m, f in METRICS.items():
                row[f"{m}_at_{k}"] = f(ranked, pos, k)
        rows.append(row)
    return pd.DataFrame(rows)


def bootstrap_ci(per_dec: pd.DataFrame, col: str, n_iter: int, seed: int) -> tuple[float, float]:
    """IC 95 % par rééchantillonnage des BÉNÉVOLES (décisions d'un même bénévole liées)."""
    g = per_dec.groupby("benevole_id")[col].agg(["sum", "count"])
    sums, cnts = g["sum"].to_numpy(), g["count"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(n_iter, len(g)))
    stats = sums[idx].sum(1) / cnts[idx].sum(1)
    return float(np.percentile(stats, 2.5)), float(np.percentile(stats, 97.5))


def bootstrap_diff_ci(a: pd.DataFrame, b: pd.DataFrame, col: str, n_iter: int, seed: int) -> tuple[float, float, float]:
    """Différence appariée (a − b) de la moyenne de `col`, IC 95 % par bénévole."""
    m = a[["decision_id", "benevole_id", col]].merge(b[["decision_id", col]], on="decision_id", suffixes=("_a", "_b"))
    m["d"] = m[f"{col}_a"] - m[f"{col}_b"]
    g = m.groupby("benevole_id")["d"].agg(["sum", "count"])
    sums, cnts = g["sum"].to_numpy(), g["count"].to_numpy()
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(g), size=(n_iter, len(g)))
    stats = sums[idx].sum(1) / cnts[idx].sum(1)
    return float(m["d"].mean()), float(np.percentile(stats, 2.5)), float(np.percentile(stats, 97.5))


def summarize(name: str, split: str, pdec: pd.DataFrame, lists: dict, domaine_of: dict, n_cat: int, ks: list[int],
              cfg_eval: dict, eligible: bool, note: str = "") -> dict:
    out = {"methode": name, "split": split, "n_decisions": len(pdec), "n_benevoles": pdec["benevole_id"].nunique(),
           "eligible_selection": eligible, "note": note}
    for k in ks:
        for m in METRICS:
            out[f"{m}_at_{k}"] = float(pdec[f"{m}_at_{k}"].mean())
    for k in ks:
        lo, hi = bootstrap_ci(pdec, f"recall_at_{k}", cfg_eval["bootstrap_iterations"], cfg_eval["bootstrap_graine"])
        out[f"recall_at_{k}_ic95"] = [lo, hi]
    used = {b: lists[b] for b in pdec["benevole_id"].unique()}
    out.update({f"{k2}_at_{max(ks)}": v for k2, v in list_diversity(used, domaine_of, n_cat, max(ks)).items()})
    return out


def random_summary(split: str, dec: pd.DataFrame, n_cat: int, ks: list[int]) -> dict:
    out = {"methode": "REF_aleatoire_analytique", "split": split, "n_decisions": len(dec),
           "n_benevoles": dec["benevole_id"].nunique(), "eligible_selection": False,
           "note": "Espérance exacte d'un tirage uniforme de k associations distinctes"}
    for k in ks:
        e = [random_expectations(n_cat, int(n), k) for n in dec["nb_associations_positives"]]
        for m in ("recall", "recall_norm", "precision", "hit"):
            key = "precision_obs" if m == "precision" else m
            out[f"{key}_at_{k}"] = float(np.mean([x[m] for x in e]))
    return out


def run(s: Silver, dec: pd.DataFrame, pos: pd.DataFrame, cfg: dict) -> dict:
    ev = cfg["evaluation"]
    ks = [int(k) for k in ev["ks"]]
    kmax = max(ks)
    universe = sorted(catalogue_associations(s, ev["catalogue"]))
    n_cat = len(universe)
    dom = s.associations.set_index("association_id")["domaine_code"]
    domaine_of = {a: dom[a] for a in universe}
    observed = dec[dec["type_contexte"] == "DECISION_OBSERVEE"]
    positives = pos.groupby("decision_id")["association_id"].apply(set).to_dict()
    pos_hors_univers = int((~pos["association_id"].isin(universe)).sum())
    seed = str(cfg["departage"]["graine"])
    pp = post_pairs(s, seed)
    train_pos = pos[pos["split_temporel"] == "train"]

    results, per_dec_store = [], {}
    var = variants(cfg)
    for split in ("validation", "test"):
        d = observed[observed["split_temporel"] == split]
        bens = sorted(d["benevole_id"].unique())
        names = list(var) if split == "validation" else None
        if split == "test":
            names = [selected, "DIAG_fuite_statut_snapshot"]
        for name in names:
            lists = baseline_lists(s, var[name], bens, pp)
            pdec = per_decision(lists, d, positives, ks)
            per_dec_store[(name, split)] = pdec
            results.append(summarize(name, split, pdec, lists, domaine_of, n_cat, ks, ev,
                                     eligible=not name.startswith("DIAG"),
                                     note="fuite temporelle : statut au 09/10/2026" if name.startswith("DIAG") else ""))
        lists = popularity_lists(train_pos, universe, bens, seed, kmax)
        pdec = per_decision(lists, d, positives, ks)
        per_dec_store[("REF_popularite_train", split)] = pdec
        results.append(summarize("REF_popularite_train", split, pdec, lists, domaine_of, n_cat, ks, ev, eligible=False,
                                 note="nb de décisions positives par association, calculé sur le train uniquement"))
        results.append(random_summary(split, d, n_cat, ks))
        if split == "validation":
            metric = ev["metrique_selection"]
            cands = [r for r in results if r["split"] == "validation" and r["eligible_selection"]]
            best = max(r[metric] for r in cands)
            # Égalité : on garde la variante la plus simple (ordre d'ablation).
            selected = next(r["methode"] for r in cands if r[metric] == best)

    # Écarts appariés sur la VALIDATION entre chaque variante et la variante retenue.
    val_diffs = {}
    for name in var:
        if name == selected:
            continue
        for k in ks:
            d0, lo, hi = bootstrap_diff_ci(per_dec_store[(name, "validation")], per_dec_store[(selected, "validation")],
                                           f"recall_at_{k}", ev["bootstrap_iterations"], ev["bootstrap_graine"])
            val_diffs[f"{name}_moins_{selected}_recall_at_{k}_validation"] = {"diff": d0, "ic95": [lo, hi]}

    diffs = {}
    for ref in ("REF_popularite_train", "DIAG_fuite_statut_snapshot"):
        for k in ks:
            diffs[f"{selected}_moins_{ref}_recall_at_{k}_test"] = bootstrap_diff_ci(
                per_dec_store[(selected, "test")], per_dec_store[(ref, "test")], f"recall_at_{k}",
                ev["bootstrap_iterations"], ev["bootstrap_graine"])

    split_counts = (observed.groupby("split_temporel").agg(decisions=("decision_id", "size"), benevoles=("benevole_id", "nunique"),
                                                          positifs=("nb_associations_positives", "sum")).to_dict(orient="index"))
    # Contexte de fuite : part des positifs dont l'association est active au snapshot, par split.
    act = s.associations.set_index("association_id")["statut_actuel"]
    pos2 = pos.assign(assoc_active_snapshot=pos["association_id"].map(act))
    fuite = pos2.groupby("split_temporel")["assoc_active_snapshot"].mean().round(4).to_dict()

    return {
        "univers_candidats": ev["catalogue"],
        "n_associations_univers": n_cat,
        "positifs_hors_univers": pos_hors_univers,
        "methode_selectionnee_sur_validation": selected,
        "metrique_selection": ev["metrique_selection"],
        "effectifs_split": split_counts,
        "part_positifs_association_active_snapshot_par_split": fuite,
        "resultats": results,
        "differences_appariees_validation": val_diffs,
        "differences_appariees_test": {k: {"diff": v[0], "ic95": [v[1], v[2]]} for k, v in diffs.items()},
        "_per_decision": per_dec_store,
    }
