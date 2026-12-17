#!/usr/bin/env python3
"""Génère puis exécute les 4 notebooks (résultats calculés sur les données réelles).

Usage : .venv\\Scripts\\python.exe scripts\\make_notebooks.py
Les notebooks sont réécrits et réexécutés à chaque appel (source = ce script).
"""
from __future__ import annotations

from pathlib import Path

import nbformat as nbf
from nbconvert.preprocessors import ExecutePreprocessor

ROOT = Path(__file__).resolve().parents[1]
NB = ROOT / "notebooks"

SETUP = '''import sys, json, sqlite3
from pathlib import Path
import pandas as pd, numpy as np
import matplotlib.pyplot as plt
ROOT = Path.cwd().parent
sys.path.insert(0, str(ROOT / "src"))
pd.set_option("display.max_columns", 50); pd.set_option("display.width", 160)
# Style : une série = bleu, références = gris ; grille discrète, étiquettes directes.
BLUE, GREY, INK, INK2 = "#257de0", "#9c9c9c", "#191919", "#666666"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#cccccc",
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True,
                     "grid.color": "#eeeeee", "grid.linewidth": 0.8, "axes.axisbelow": True, "font.size": 10,
                     "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlecolor": INK, "figure.dpi": 100})
def label_bars(ax, bars, fmt="{:.0f}", horizontal=False):
    for b in bars:
        v = b.get_width() if horizontal else b.get_height()
        if horizontal:
            ax.text(v, b.get_y() + b.get_height() / 2, " " + fmt.format(v), va="center", color=INK, fontsize=9)
        else:
            ax.text(b.get_x() + b.get_width() / 2, v, fmt.format(v), ha="center", va="bottom", color=INK, fontsize=9)
'''


def md(t):
    return nbf.v4.new_markdown_cell(t)


def code(t):
    return nbf.v4.new_code_cell(t)


NOTEBOOKS = {
    "01_exploration.ipynb": [
        md("""# 01 — Exploration des données Bronze

**Objectif :** comprendre les quatre tables sources avant toute modélisation : volumes, grain, relations, valeurs rares ou ambiguës.
Les fichiers Bronze sont lus **en lecture seule**, en texte (`dtype=str`) pour conserver les zéros initiaux des codes."""),
        code(SETUP + '''
B = ROOT / "data" / "bronze"
tables = {t: pd.read_csv(B / f"{t}.csv", dtype=str, keep_default_na=False) for t in ["benevoles", "associations", "postes", "orientations"]}
pd.DataFrame({t: {"lignes": len(d), "colonnes": d.shape[1], "clé unique": d.iloc[:, 0].is_unique} for t, d in tables.items()}).T'''),
        md("""## Grain de chaque table
| Table | Grain | Clé |
|---|---|---|
| benevoles | une fiche bénévole (souhaits multivalués `a|b`) | `benevole_id` |
| associations | une association référencée | `association_id` |
| postes | une mission proposée par une association | `poste_id` |
| orientations | un **événement** d'orientation vers un poste | `orientation_id` |"""),
        code('''b, a, p, o = (tables[t] for t in ["benevoles", "associations", "postes", "orientations"])
rel = {
  "orientations.benevole_id -> benevoles": (~o.benevole_id.isin(b.benevole_id)).sum(),
  "orientations.poste_id -> postes": (~o.poste_id.isin(p.poste_id)).sum(),
  "postes.association_id -> associations": (~p.association_id.isin(a.association_id)).sum(),
  "orientations.association_id != association du poste": (o.merge(p[["poste_id","association_id"]], on="poste_id", suffixes=("","_p")).pipe(lambda m: (m.association_id != m.association_id_p).sum())),
}
pd.Series(rel, name="anomalies")'''),
        md("Les quatre relations attendues par la consigne sont vérifiées : **0 anomalie**. Regardons la temporalité (année seulement, pas d'horodatage)."),
        code('''per_year = o.annee_orientation.value_counts().sort_index()
fig, ax = plt.subplots(figsize=(6, 3))
bars = ax.bar(per_year.index, per_year.values, color=BLUE, width=0.6)
label_bars(ax, bars); ax.set_title("Orientations par année (événements)"); ax.set_ylabel("événements")
plt.show(); per_year'''),
        code('''ev_per_dec = o.groupby(["benevole_id", "annee_orientation"]).association_id.nunique()
print("événements :", len(o), "| paires bénévole-association :", o[["benevole_id","association_id"]].drop_duplicates().shape[0],
      "| décisions (bénévole × année) :", len(ev_per_dec))
print("bénévoles orientés sur 2 années différentes :", (o.groupby("benevole_id").annee_orientation.nunique() > 1).sum())
ev_per_dec.value_counts().sort_index().rename("décisions par nb d'associations distinctes")'''),
        md("Une décision contient souvent **2 à 3 associations** : Recall@3 ne peut pas atteindre 1 pour les décisions à plus de 3 positifs, d'où une variante normalisée en évaluation."),
        code('''top = o.association_id.value_counts()
print(f"Concentration : les 5 associations les plus orientées = {top.head(5).sum()} / {len(o)} = {top.head(5).sum()/len(o):.2%}")
print("associations ayant au moins un poste :", p.association_id.nunique(), "/", len(a), "| associations orientées :", o.association_id.nunique())
print("modes utilisés par les postes :", sorted(p.mode_code.unique()), "| capacité :", p.capacite_postes.value_counts().to_dict())
print("zones bénévoles :", b.zone_residence.value_counts().to_dict(), "| zones sièges :", a.zone_siege.value_counts().to_dict())'''),
        md("""## Constats pour la suite
- Seul le département `31` est explicite ; `inconnue_ou_hors31` reste **inconnu** (jamais remplacé).
- Les postes n'utilisent que les modes `001`–`003` : un bénévole souhaitant uniquement `004`–`015` ne peut avoir de correspondance de mode.
- `capacite_postes` est quasi constante (1 poste sur 277 hors `1-9`) : peu informative.
- Forte concentration historique (44 % des événements sur 5 associations) : à surveiller via la couverture."""),
    ],
    "02_qualite_silver.ipynb": [
        md("""# 02 — Qualité et transformation Silver

**Objectif :** vérifier la base Silver (SQLite) reconstruite par `build_bronze_silver.py` + `integrer_referentiels.py` : intégrité, traçabilité ligne à ligne vers le Bronze, référentiels et règles métier."""),
        code(SETUP + '''
cx = sqlite3.connect(ROOT / "data/silver/ctb_silver.sqlite")
q = lambda s: pd.read_sql_query(s, cx)
q("SELECT name, type FROM sqlite_master WHERE type IN ('table','view') ORDER BY type, name")'''),
        code('''rep = json.loads((ROOT / "reports/05_qualite_bronze_silver.json").read_text(encoding="utf-8"))
print({k: rep[k] for k in ["nb_controles", "ok", "info", "alertes", "echecs_bloquants"]})
pd.DataFrame(rep["controles"]).groupby("statut").size()'''),
        md("## Traçabilité Bronze → Silver\nChaque ligne Silver porte `batch_id`, `raw_row_number`, `raw_row_sha256`. On recalcule l'empreinte de la ligne physique Bronze :"),
        code('''import hashlib
res = {}
for t, pk in [("benevoles","benevole_id"),("associations","association_id"),("postes","poste_id"),("orientations","orientation_id")]:
    lines = (ROOT / f"data/bronze/{t}.csv").read_bytes().splitlines(keepends=True)
    df = q(f"SELECT {pk} AS pk, raw_row_number, raw_row_sha256 FROM {t}")
    res[t] = sum(hashlib.sha256(lines[n-1]).hexdigest() != h for n, h in zip(df.raw_row_number, df.raw_row_sha256))
pd.Series(res, name="lignes non traçables")'''),
        md("## Référentiels : 16 modes officiels et ambiguïté du code `003` des tranches d'âge"),
        code('''display(q("SELECT code, libelle, description FROM ref_modes_benevolat"))
q("SELECT id, code, libelle, trancheInferieure, trancheSuperieure FROM ref_tranches_age")'''),
        md("Les tranches `id=3` et `id=4` partagent le code `003` : **aucune jointure par code** sur cette table, la clé est `id` (ambiguïté préservée et documentée)."),
        md("## Règle métier 2 : véhicule déclaré sans permis"),
        code('''q("""SELECT b.permis_conduire AS permis_declare, b.vehicule_personnel AS vehicule_declare,
            v.permis_effectif_metier, v.permis_deduit_du_vehicule, COUNT(*) AS n
     FROM benevoles b JOIN v_benevole_mobilite_metier v USING(benevole_id) GROUP BY 1,2,3,4""")'''),
        md("16 bénévoles : la donnée source `permis_conduire=0` est **conservée** ; la vue métier dérive `permis_effectif_metier=1` avec le marqueur `permis_deduit_du_vehicule=1`."),
        code('''q("SELECT code, level, COUNT(*) n FROM quality_events GROUP BY code, level ORDER BY n DESC")'''),
        md("Les 570 signalements sont des **alertes non éliminatoires** (orientation hors souhait, exigence non déclarée…) : ils montrent que les conseillers ne traitent pas ces critères comme des filtres, ce qui conforte les règles métier 1 et 2."),
    ],
    "03_feature_engineering.ipynb": [
        md("""# 03 — Gold canonique et feature engineering

**Grain :** `candidats_benevole_association.csv` = bénévole × association ayant ≥1 poste (911 × 102). Les positifs sont **séparés** (`positifs_decision_association.csv`, grain décision × association) ; un candidat sans orientation reste **NON_ETIQUETE**."""),
        code(SETUP + '''
G = ROOT / "data/gold/canonique"
cand = pd.read_csv(G / "candidats_benevole_association.csv", dtype={"rep_type_code": str, "rep_mode_code": str, "domaine_code": str})
pos = pd.read_csv(G / "positifs_decision_association.csv"); dec = pd.read_csv(G / "contextes_decision.csv")
print(cand.shape, pos.shape, dec.shape)
from ctb.features import FEATURES
pd.DataFrame([f.__dict__ for f in FEATURES]).groupby(["usage"]).size().rename("nb features")'''),
        md("## Signal descriptif : les associations orientées correspondent-elles davantage aux souhaits ?\nComparaison **descriptive** (pas un modèle) entre couples positifs (bénévole, association orientée) et l'ensemble des candidats non étiquetés."),
        code('''pp = pos[["benevole_id","association_id"]].drop_duplicates().assign(positif=1)
m = cand.merge(pp, on=["benevole_id","association_id"], how="left").fillna({"positif": 0})
cols = ["rep_type_match","rep_mode_match","rep_type_mode_match","rep_mobilite_compatible","f_type_match_any"]
t = m.groupby("positif")[cols].mean().T.rename(columns={0.0: "candidats non étiquetés", 1.0: "couples orientés"})
t["ratio"] = t["couples orientés"] / t["candidats non étiquetés"]; t.round(3)'''),
        md("Les couples orientés correspondent bien plus souvent au type souhaité : la correspondance type/mode est un signal légitime. La mobilité est compatible dans l'immense majorité des cas (peu de postes l'exigent)."),
        md("## Risque de fuite : le statut du 09/10/2026\nSi l'on regarde la part des positifs dont l'association est encore **active au snapshot**, par année d'orientation :"),
        code('''import sqlite3
a = pd.read_sql_query("SELECT association_id, statut_actuel FROM associations", sqlite3.connect(ROOT / "data/silver/ctb_silver.sqlite"))
share = pos.merge(a, on="association_id").groupby("annee_orientation").statut_actuel.mean()
fig, ax = plt.subplots(figsize=(6, 3))
bars = ax.bar(share.index, share.values * 100, color=BLUE, width=0.6)
label_bars(ax, bars, "{:.0f} %"); ax.set_ylim(0, 110); ax.set_ylabel("% des positifs")
ax.set_title("Positifs dont l'association est active au 09/10/2026")
plt.show(); share.round(3)'''),
        md("Plus la décision est récente, plus l'association est encore active : le statut encode la **date** de la décision, pas sa pertinence. Il est donc **interdit en évaluation historique** (usage `PRODUCTION_SEULE`) ; l'effet est quantifié dans le notebook 04."),
        code('''print("bénévoles au département inconnu :", cand.drop_duplicates("benevole_id").departement_benevole.isna().sum())
print(cand.comparaison_departement.value_counts())
print("bénévoles dont aucun mode souhaité n'existe dans le catalogue :", cand.drop_duplicates("benevole_id").modes_souhaites_absents_du_catalogue.sum())'''),
        md("Le dictionnaire complet (formules, sources, usages, manquants) est généré dans `docs/dictionnaires/dictionnaire_features.md`."),
    ],
    "04_evaluation_ranking.ipynb": [
        md("""# 04 — Baseline et évaluation du classement

**Protocole :** split temporel **par bénévole** (année de première orientation) : train 2022-2024 · validation 2025 · test 2026. Univers = 102 associations ayant ≥1 poste, **sans statut**. Les poids de la baseline sont des hypothèses fixées a priori ; la validation sert à comparer les variantes d'ablation, le test n'est consulté qu'une fois.

> Ces chiffres mesurent la capacité à **retrouver les associations proposées par les conseillers**, sous l'hypothèse non vérifiable que tout le catalogue de 2026 était disponible. Ce ne sont **pas** des performances de production."""),
        code(SETUP + '''
R = json.loads((ROOT / "reports/evaluation/resultats_evaluation.json").read_text(encoding="utf-8"))
res = pd.DataFrame(R["resultats"])
print("Variante retenue sur validation :", R["methode_selectionnee_sur_validation"], "| effectifs :", R["effectifs_split"])
res[["methode","split","n_decisions","recall_at_3","recall_at_5","hit_at_5","ndcg_at_5","couverture_associations_at_5","part_top5_associations_at_5"]].round(3)'''),
        code('''t = res[res.split == "test"].set_index("methode")
order = [R["methode_selectionnee_sur_validation"], "REF_popularite_train", "DIAG_fuite_statut_snapshot", "REF_aleatoire_analytique"]
t = t.loc[order]
fig, ax = plt.subplots(figsize=(7, 2.8))
colors = [BLUE, GREY, GREY, GREY]
bars = ax.barh(range(len(t)), t.recall_at_5 * 100, color=colors, height=0.55)
for i, (m, r) in enumerate(t.iterrows()):
    x_lab = r.recall_at_5 * 100
    if isinstance(r.get("recall_at_5_ic95"), list):
        lo, hi = r["recall_at_5_ic95"]; ax.plot([lo*100, hi*100], [i, i], color=INK, lw=1.2); x_lab = hi * 100
    ax.text(x_lab + 1, i, f"{r.recall_at_5*100:.1f} %", va="center", color=INK, fontsize=9)
ax.set_yticks(range(len(t))); ax.set_yticklabels(["Baseline retenue (B1)", "Réf. popularité (train)", "Diagnostic fuite statut", "Réf. aléatoire"])
ax.set_xlim(0, 72); ax.invert_yaxis(); ax.set_xlabel("Recall@5 sur le test 2026 (%) — trait : IC 95 % bootstrap par bénévole")
ax.set_title("Recall@5 (test 2026)"); plt.show()'''),
        md("""**Lecture :**
- La baseline retrouve environ un tiers des associations orientées dans 5 propositions, **6 à 7 fois plus que le hasard**.
- La référence popularité fait mieux en rappel mais **propose les 5 mêmes associations à tout le monde** (couverture ≈ 5 %) : elle reproduit la concentration historique au lieu d'adapter la liste au bénévole.
- Le diagnostic « statut snapshot » gagne ~13 points : c'est une **fuite** (effet de récence), pas un gain légitime en historique."""),
        code('''pd.DataFrame({**R["differences_appariees_validation"], **R["differences_appariees_test"]}).T.round(4)'''),
        md("Ablation : la mobilité apporte un gain significatif ; le département n'apporte rien de mesurable (seul `31` connu) ; la pénalité de diversité a un coût non significatif. Département et diversité restent dans la configuration de production pour des **raisons métier** (règles 7 et 9), pas de rappel."),
        md("## Exemple réel de liste de production"),
        code('''rec = pd.read_csv(ROOT / "outputs/recommandations_baseline.csv")
ex = rec[rec.benevole_id == rec.benevole_id.sort_values().iloc[0]]
ex[["rang","domaine_libelle","type_libelle","mode_libelle","score_final","nb_candidats_meme_score","raisons","alertes"]]'''),
        md("Le nombre d'ex aequo est élevé : avec quelques signaux binaires, de nombreuses associations ont le même score. C'est la principale limite de la baseline, affichée au conseiller plutôt que masquée."),
    ],
}


def main() -> None:
    NB.mkdir(exist_ok=True)
    for name, cells in NOTEBOOKS.items():
        nb = nbf.v4.new_notebook()
        nb.cells = cells
        nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
        ExecutePreprocessor(timeout=600, kernel_name="python3").preprocess(nb, {"metadata": {"path": str(NB)}})
        nbf.write(nb, NB / name)
        print("exécuté :", name)


if __name__ == "__main__":
    main()
