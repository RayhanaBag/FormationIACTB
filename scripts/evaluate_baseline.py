#!/usr/bin/env python3
"""Évaluation hors ligne de la baseline (split temporel par bénévole).

Protocole (configs/ranking.yaml > evaluation) :
- train 2022-2024 : sert UNIQUEMENT à la référence « popularité » (aucun paramètre appris
  par la baseline métier, dont les poids sont des hypothèses fixées a priori) ;
- validation 2025 : comparaison des variantes d'ablation B0..B3, sélection sur Recall@5 ;
- test 2026 : consulté une seule fois pour la variante retenue + références.

Sorties : reports/evaluation/resultats_evaluation.json, metriques.csv, metriques_par_decision.csv
Usage   : .venv\\Scripts\\python.exe scripts\\evaluate_baseline.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ctb.evaluation.protocol import run  # noqa: E402
from ctb.paths import GOLD_CANON, REPORTS, load_config  # noqa: E402
from ctb.silver import load_silver  # noqa: E402
from ctb.utils import write_csv, write_json  # noqa: E402


def main() -> None:
    cfg = load_config()
    s = load_silver()
    dec = pd.read_csv(GOLD_CANON / "contextes_decision.csv", dtype={"benevole_id": str})
    pos = pd.read_csv(GOLD_CANON / "positifs_decision_association.csv", dtype={"association_id": str})
    res = run(s, dec, pos, cfg)
    per = res.pop("_per_decision")
    out = REPORTS / "evaluation"
    rows = pd.DataFrame(res["resultats"])
    rows = rows.drop(columns=[c for c in rows.columns if c.endswith("_ic95")])
    write_csv(out / "metriques.csv", rows.round(4))
    allpd = pd.concat([df.assign(methode=m, split=sp) for (m, sp), df in per.items()], ignore_index=True)
    allpd = allpd.drop(columns=["benevole_id"])  # pas de donnée bénévole dans les rapports
    write_csv(out / "metriques_par_decision.csv", allpd.round(4))
    res["avertissement"] = ("Résultats EXPÉRIMENTAUX sur données historiques : taux de retrouvement des associations "
                            "proposées par les conseillers, sous l'hypothèse non vérifiable que les 102 associations "
                            "du catalogue 09/10/2026 étaient disponibles. Ce n'est pas une performance de production.")
    write_json(out / "resultats_evaluation.json", res)
    cols = ["methode", "split", "n_decisions", "recall_at_3", "recall_at_5", "recall_norm_at_5", "hit_at_5",
            "precision_obs_at_5", "ndcg_at_5", "couverture_associations_at_5", "part_top5_associations_at_5"]
    print(rows[[c for c in cols if c in rows.columns]].round(3).to_string(index=False))
    print("Sélection sur validation :", res["methode_selectionnee_sur_validation"])
    for k, v in {**res["differences_appariees_validation"], **res["differences_appariees_test"]}.items():
        print(k, {"diff": round(v["diff"], 4), "ic95": [round(x, 4) for x in v["ic95"]]})


if __name__ == "__main__":
    main()
