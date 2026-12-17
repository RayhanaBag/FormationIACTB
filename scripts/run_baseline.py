#!/usr/bin/env python3
"""Exécute la baseline explicable en mode PRODUCTION (catalogue actuel) pour tous les bénévoles.

Sorties :
  outputs/recommandations_baseline.csv   3 à 5 associations distinctes par bénévole, scores décomposés, raisons, alertes
  outputs/exemples_classement.md         deux exemples réels lisibles par un conseiller
  reports/baseline/resume_baseline.json  statistiques de la liste produite (couverture, diversité, alertes)

Usage : .venv\\Scripts\\python.exe scripts\\run_baseline.py [benevole_id ...]
Rappel : SUGGESTIONS à valider par un conseiller ; aucune orientation n'est déclenchée.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ctb.paths import OUTPUTS, REPORTS, load_config  # noqa: E402
from ctb.ranking import catalogue_associations, params_from_config, recommend  # noqa: E402
from ctb.silver import load_silver  # noqa: E402
from ctb.utils import write_csv, write_json  # noqa: E402


def pick_examples(s) -> list[str]:
    """Exemples déterministes : 1er bénévole (ordre d'id) du 31 avec ≥2 types souhaités,
    puis 1er bénévole de zone inconnue dont le permis est déduit du véhicule."""
    b = s.benevoles.merge(s.mobilite, on="benevole_id")
    nt = s.types_souhaites.groupby("benevole_id").size()
    b = b.assign(nt=b["benevole_id"].map(nt))
    ex1 = b[(b["zone_residence"] == "31") & (b["nt"] >= 2)].sort_values("benevole_id").iloc[0]["benevole_id"]
    ex2 = b[(b["zone_residence"] != "31") & (b["permis_deduit_du_vehicule"] == 1)].sort_values("benevole_id").iloc[0]["benevole_id"]
    return [ex1, ex2]


def profile_md(s, bid: str) -> list[str]:
    b = s.benevoles.set_index("benevole_id").loc[bid]
    m = s.mobilite.set_index("benevole_id").loc[bid]
    tl = dict(zip(s.ref_types["code"], s.ref_types["libelle"]))
    ml = dict(zip(s.ref_modes["code"], s.ref_modes["libelle"]))
    types = sorted(s.types_souhaites.loc[s.types_souhaites["benevole_id"] == bid, "type_code"])
    modes = sorted(s.modes_souhaites.loc[s.modes_souhaites["benevole_id"] == bid, "mode_code"])
    return [
        f"- Bénévole pseudonymisé `{bid[:12]}…` (accueil {b['annee_accueil']})",
        f"- Types souhaités : {', '.join(f'{c} {tl[c]}' for c in types)}",
        f"- Modes souhaités : {', '.join(f'{c} {ml[c]}' for c in modes)}",
        f"- Zone : `{b['zone_residence']}` · permis déclaré={b['permis_conduire']} · véhicule déclaré={b['vehicule_personnel']}"
        f" · permis effectif (règle métier)={m['permis_effectif_metier']}"
        + (" **(déduit du véhicule)**" if m["permis_deduit_du_vehicule"] else ""),
    ]


def main(argv: list[str]) -> None:
    cfg = load_config()
    s = load_silver()
    params = params_from_config(cfg, "production")
    rec = recommend(s, params)
    assert rec.groupby("benevole_id")["association_id"].nunique().between(params.k_min, params.k_max).all()
    assert not rec.duplicated(["benevole_id", "association_id"]).any()
    write_csv(OUTPUTS / "recommandations_baseline.csv", rec)

    n_cat = len(catalogue_associations(s, params.catalogue))
    first = rec[rec["rang"] == 1]
    resume = {
        "methode": params.nom,
        "statut": "HYPOTHESE_EXPERIMENTALE - suggestions à valider par un conseiller",
        "parametres": {k: v for k, v in vars(params).items() if k != "extra"},
        "catalogue": params.catalogue,
        "n_associations_catalogue": n_cat,
        "n_benevoles": int(rec["benevole_id"].nunique()),
        "n_lignes": len(rec),
        "taille_liste": rec.groupby("benevole_id").size().value_counts().to_dict(),
        "couverture_associations": rec["association_id"].nunique() / n_cat,
        "nb_associations_recommandees": int(rec["association_id"].nunique()),
        "part_top5_associations_dans_expositions": float(rec["association_id"].value_counts().head(5).sum() / len(rec)),
        "domaines_distincts_moyen_par_liste": float(rec.groupby("benevole_id")["domaine_code"].nunique().mean()),
        "part_recos_avec_type_match": float((rec["pts_type"] > 0).mean()),
        "part_recos_avec_mode_match": float((rec["pts_mode"] > 0).mean()),
        "part_recos_sans_aucune_correspondance_type_mode": float(((rec["pts_type"] == 0) & (rec["pts_mode"] == 0)).mean()),
        "part_recos_meme_departement": float((rec["meme_departement"].fillna(0) == 1).mean()),
        "part_recos_avec_ex_aequo": float((rec["nb_candidats_meme_score"] > 1).mean()),
        "nb_moyen_ex_aequo_rang1": float(first["nb_candidats_meme_score"].mean()),
        "part_recos_departement_non_determinable": float(rec["meme_departement"].isna().mean()),
        "part_recos_poste_inactif_snapshot": float((rec["poste_statut_snapshot"] == 0).mean()),
        "part_recos_mobilite_a_verifier": float(rec["alertes"].str.contains("non déclaré", regex=False).mean()),
        "part_rang1_score_max_theorique": float((first["score_final"] >= params.w_type + params.w_mode + params.w_mobilite
                                                 + params.w_departement + (params.w_statut if params.use_statut else 0) - 1e-9).mean()),
    }
    write_json(REPORTS / "baseline" / "resume_baseline.json", resume)

    examples = argv or pick_examples(s)
    md = ["# Exemples réels de classement — baseline explicable", "",
          "> Données réelles du TP (pseudonymisées). Suggestions **à valider par le conseiller** : aucune orientation automatique.",
          f"> Méthode `{params.nom}`, catalogue `{params.catalogue}` ({n_cat} associations), pondérations expérimentales de `configs/ranking.yaml`.",
          "> Score = type + mode + mobilité + même département + statut snapshot − pénalité domaine répété.", ""]
    for i, bid in enumerate(examples, 1):
        md += [f"## Exemple {i}", ""] + profile_md(s, bid) + [""]
        md += ["| Rang | Association | Domaine | Poste proposé (type · mode) | Score | Détail | Ex aequo | Raisons | Alertes |",
               "|---:|---|---|---|---:|---|---:|---|---|"]
        for r in rec[rec["benevole_id"] == bid].sort_values("rang").itertuples():
            det = (f"type {r.pts_type:g} · mode {r.pts_mode:g} · mob. {r.pts_mobilite:g} · dépt {r.pts_departement:g}"
                   f" · statut {r.pts_statut:g}" + (f" · pénalité −{r.penalite_diversite:g}" if r.penalite_diversite else ""))
            md.append(f"| {r.rang} | `{r.association_id[:10]}…` | {r.domaine_libelle} | `{r.poste_id[:10]}…` {r.type_libelle} · {r.mode_libelle}"
                      f" | {r.score_final:.2f} | {det} | {r.nb_candidats_meme_score} | {r.raisons or '—'} | {r.alertes} |")
        md.append("")
    (OUTPUTS / "exemples_classement.md").write_text("\n".join(md), encoding="utf-8", newline="\n")
    print(pd.Series({k: v for k, v in resume.items() if not isinstance(v, dict)}).to_string())


if __name__ == "__main__":
    main(sys.argv[1:])
