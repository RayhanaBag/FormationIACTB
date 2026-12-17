"""Baseline de classement explicable des associations (aide au conseiller).

Algorithme (toutes les pondérations viennent de configs/ranking.yaml, HYPOTHÈSES) :
1. candidats = couples bénévole × poste du catalogue choisi (aucune exclusion
   sur préférences, permis ou véhicule) ;
2. score_poste = w_type·type_match + w_mode·mode_match + w_mob·mobilite_compatible
                 [+ w_statut·(poste ET association actifs au 09/10/2026) en production] ;
3. poste représentatif = argmax score_poste par association (départage par hash) ;
4. score_association = score_poste(représentatif) + w_dept·[même département connu] ;
   un département inconnu vaut 0 (neutre, jamais pénalisé) ;
5. sélection gloutonne de k associations DISTINCTES avec pénalité de domaine répété ;
6. explication : raisons et alertes (données inconnues, disponibilité non vérifiée).
"""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..features.build import post_pairs, select_representative
from ..silver import Silver
from ..utils import stable_uniform


@dataclass
class RankingParams:
    w_type: float = 1.0
    w_mode: float = 1.0
    w_mobilite: float = 0.5
    w_departement: float = 0.5
    w_statut: float = 0.25
    use_statut: bool = False
    penalite_domaine: float = 0.25
    k_min: int = 3
    k_max: int = 5
    seed: str = "ctb-2026-12-17"
    catalogue: str = "elargi"
    nom: str = "baseline_metier"
    extra: dict = field(default_factory=dict)


def params_from_config(cfg: dict, mode: str = "production", **overrides) -> RankingParams:
    """mode='production' (catalogue actuel, statut autorisé) ou 'evaluation' (sans statut)."""
    w = cfg["poids"]
    section = cfg[mode]
    p = RankingParams(
        w_type=float(w["type_match"]),
        w_mode=float(w["mode_match"]),
        w_mobilite=float(w["mobilite_compatible"]),
        w_departement=float(w["meme_departement"]),
        w_statut=float(w["statut_snapshot_actif"]),
        use_statut=bool(section["utiliser_statut_snapshot"]),
        penalite_domaine=float(cfg["diversite"]["penalite_domaine_repete"]),
        k_min=int(cfg["liste"]["k_min"]),
        k_max=int(cfg["liste"]["k_max"]),
        seed=str(cfg["departage"]["graine"]),
        catalogue=str(section["catalogue"]),
        nom=f"{cfg.get('version', 'baseline')}_{mode}",
    )
    for k, v in overrides.items():
        setattr(p, k, v)
    return p


CATALOGUES = {
    "elargi": lambda a: pd.Series(True, index=a.index),
    "associations_actives_tous_postes": lambda a: a["statut_actuel"] == 1,
}


def catalogue_associations(s: Silver, name: str) -> set[str]:
    """Associations du catalogue (toujours restreint aux associations ayant ≥1 poste)."""
    a = s.associations[s.associations["association_id"].isin(s.postes["association_id"])]
    if name == "snapshot_actif":
        act = s.postes.loc[s.postes["statut_actuel"] == 1, "association_id"]
        return set(a.loc[(a["statut_actuel"] == 1) & a["association_id"].isin(act), "association_id"])
    return set(a.loc[CATALOGUES[name](a), "association_id"])


def score_candidates(s: Silver, params: RankingParams, pp: pd.DataFrame | None = None,
                     benevoles: list[str] | None = None) -> pd.DataFrame:
    """Score de toutes les associations du catalogue pour chaque bénévole (avant sélection)."""
    if pp is None:
        pp = post_pairs(s, params.seed)
    pp = pp[pp["association_id"].isin(catalogue_associations(s, params.catalogue))]
    if benevoles is not None:
        pp = pp[pp["benevole_id"].isin(set(benevoles))]
    pp = pp.copy()
    pp["pts_type"] = params.w_type * pp["f_type_match"]
    pp["pts_mode"] = params.w_mode * pp["f_mode_match"]
    pp["pts_mobilite"] = params.w_mobilite * pp["f_mobilite_compatible"]
    pp["pts_statut"] = (params.w_statut * pp["f_poste_et_association_actifs_snapshot"]) if params.use_statut else 0.0
    pp["score_poste"] = pp["pts_type"] + pp["pts_mode"] + pp["pts_mobilite"] + pp["pts_statut"]
    rep = select_representative(pp, "score_poste")

    # Libellé officiel du référentiel (identique au libellé source : 0 divergence contrôlée en Silver).
    a = s.associations.drop(columns=["domaine_libelle"]).merge(
        s.ref_domaines.rename(columns={"code": "domaine_code", "libelle": "domaine_libelle"}), on="domaine_code", how="left"
    )
    a = a[["association_id", "domaine_code", "domaine_libelle", "zone_siege"]]
    b = s.benevoles[["benevole_id", "zone_residence"]]
    sc = rep.merge(a, on="association_id", how="left").merge(b, on="benevole_id", how="left")
    from ..geo import department_from_zone

    db = sc["zone_residence"].map(department_from_zone)
    da = sc["zone_siege"].map(department_from_zone)
    known = db.notna() & da.notna()
    sc["departement_benevole"] = db
    sc["departement_siege"] = da
    sc["meme_departement"] = pd.array(np.where(known, (db == da).astype(int), pd.NA), dtype="Int64")
    sc["pts_departement"] = params.w_departement * sc["meme_departement"].fillna(0).astype(float)
    sc["score_association"] = sc["score_poste"] + sc["pts_departement"]
    sc["departage_association"] = stable_uniform(params.seed, sc["benevole_id"], sc["association_id"])
    return sc.reset_index(drop=True)


def select_top(sc: pd.DataFrame, params: RankingParams) -> pd.DataFrame:
    """Sélection gloutonne de k associations distinctes, pénalité de domaine répété."""
    out = []
    for bid, g in sc.groupby("benevole_id", sort=True):
        g = g.reset_index(drop=True)
        scores = g["score_association"].to_numpy(float)
        tie = g["departage_association"].to_numpy(float)
        dom = g["domaine_code"].to_numpy()
        k = min(params.k_max, len(g))
        chosen: list[int] = []
        counts: Counter = Counter()
        pen_applied = []
        for _ in range(k):
            pen = params.penalite_domaine * np.array([counts[d] for d in dom], dtype=float)
            adj = scores - pen
            adj[chosen] = -np.inf
            order = np.lexsort((tie, -adj))
            i = int(order[0])
            chosen.append(i)
            pen_applied.append(pen[i])
            counts[dom[i]] += 1
        sel = g.iloc[chosen].copy()
        # Transparence : nombre de candidats ayant exactement le même score (départage pseudo-aléatoire).
        sel["nb_candidats_meme_score"] = [int(np.isclose(scores, scores[i]).sum()) for i in chosen]
        sel["rang"] = np.arange(1, len(chosen) + 1)
        sel["penalite_diversite"] = pen_applied
        sel["score_final"] = sel["score_association"] - sel["penalite_diversite"]
        sel["liste_incomplete"] = int(len(chosen) < params.k_min)
        out.append(sel)
    return pd.concat(out, ignore_index=True) if out else sc.head(0)


def _explain(r: pd.Series, s_ctx: dict) -> tuple[str, str]:
    raisons, alertes = [], []
    if r["f_type_match"]:
        raisons.append(f"Type de mission souhaité : « {s_ctx['type_lib'].get(r['type_code'], r['type_code'])} »")
    if r["f_mode_match"]:
        raisons.append(f"Mode de bénévolat souhaité : « {s_ctx['mode_lib'].get(r['mode_code'], r['mode_code'])} »")
    if not r["f_type_match"] and not r["f_mode_match"]:
        alertes.append("Aucune correspondance type/mode avec les souhaits : proposé pour compléter la liste, à vérifier")
    if pd.notna(r["meme_departement"]) and r["meme_departement"] == 1:
        raisons.append(f"Siège dans le même département ({r['departement_siege']}) : indicateur de proximité, pas une distance")
    if pd.isna(r["departement_benevole"]):
        alertes.append("Département du bénévole inconnu (« inconnue_ou_hors31 ») : proximité non évaluée")
    elif pd.isna(r["departement_siege"]):
        alertes.append("Département du siège inconnu : proximité non évaluée")
    req = []
    if r["permis_requis"]:
        req.append("permis")
    if r["vehicule_requis"]:
        req.append("véhicule")
    if req:
        if r["f_mobilite_compatible"]:
            txt = f"Exigence {' + '.join(req)} du poste compatible avec la déclaration"
            if r["permis_requis"] and r["permis_deduit_du_vehicule"]:
                txt += " (permis déduit du véhicule déclaré, règle métier)"
            raisons.append(txt)
        else:
            alertes.append(f"Le poste demande {' + '.join(req)} non déclaré : à vérifier avec le bénévole (non éliminatoire)")
    alertes.append("Disponibilité non vérifiée : aucune date de début de mission dans les données")
    if r["poste_statut_snapshot"] == 0:
        alertes.append("Poste inactif au 09/10/2026 : peut être proposé (récurrent ou à venir) sous réserve de confirmation")
    if r["association_statut_snapshot"] == 0:
        alertes.append("Association inactive au 09/10/2026 : statut à contrôler")
    if r.get("penalite_diversite", 0) > 0:
        raisons.append("Domaine déjà présent dans la liste : rang ajusté pour diversifier")
    if r.get("nb_candidats_meme_score", 1) > 1:
        alertes.append(f"{int(r['nb_candidats_meme_score'])} associations du catalogue ont ce même score : "
                       "ordre entre ex aequo tiré au hasard (reproductible), pas une préférence")
    return " ; ".join(raisons), " ; ".join(alertes)


def recommend(s: Silver, params: RankingParams, benevoles: list[str] | None = None,
              pp: pd.DataFrame | None = None) -> pd.DataFrame:
    """Liste courte expliquée de 3 à 5 associations distinctes par bénévole."""
    sc = score_candidates(s, params, pp=pp, benevoles=benevoles)
    top = select_top(sc, params)
    ctx = {
        "type_lib": dict(zip(s.ref_types["code"], s.ref_types["libelle"])),
        "mode_lib": dict(zip(s.ref_modes["code"], s.ref_modes["libelle"])),
    }
    exp = top.apply(lambda r: _explain(r, ctx), axis=1, result_type="expand")
    top["raisons"] = exp[0]
    top["alertes"] = exp[1]
    top["type_libelle"] = top["type_code"].map(ctx["type_lib"])
    top["mode_libelle"] = top["mode_code"].map(ctx["mode_lib"])
    top["statut_recommandation"] = "SUGGESTION_A_VALIDER_PAR_LE_CONSEILLER"
    top["methode"] = params.nom
    cols = [
        "benevole_id", "rang", "association_id", "poste_id", "domaine_code", "domaine_libelle", "type_code",
        "type_libelle", "mode_code", "mode_libelle", "score_final", "score_association", "pts_type", "pts_mode",
        "pts_mobilite", "pts_departement", "pts_statut", "penalite_diversite", "nb_candidats_meme_score", "meme_departement",
        "poste_statut_snapshot", "association_statut_snapshot", "liste_incomplete", "raisons", "alertes",
        "statut_recommandation", "methode",
    ]
    return top[cols]
