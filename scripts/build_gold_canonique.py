#!/usr/bin/env python3
"""Construit le Gold CANONIQUE (data/gold/canonique/) et le dictionnaire des features.

Entrée : data/silver/ctb_silver.sqlite (+ configs/ranking.yaml pour le split et la graine)
Sorties :
  data/gold/canonique/contextes_decision.csv            grain : décision (bénévole × année) ou profil sans orientation
  data/gold/canonique/positifs_decision_association.csv grain : décision × association orientée (label positif)
  data/gold/canonique/candidats_benevole_association.csv grain : bénévole × association ayant ≥1 poste (NON ÉTIQUETÉ)
  data/gold/canonique/gold_canonique_metadata.json      grain, clés, volumes, empreintes, risques de fuite
  docs/dictionnaires/dictionnaire_features.md           généré depuis ctb.features.specs

Usage (Windows PowerShell) : .venv\\Scripts\\python.exe scripts\\build_gold_canonique.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ctb.features import EXCLUDED, FEATURES, FEATURES_BY_NAME, build_candidates, build_decisions  # noqa: E402
from ctb.paths import DOCS, GOLD_CANON, SILVER_DB, load_config  # noqa: E402
from ctb.silver import load_silver  # noqa: E402
from ctb.utils import sha256_file, write_csv, write_json  # noqa: E402


def main() -> None:
    cfg = load_config()
    s = load_silver()
    seed = str(cfg["departage"]["graine"])
    cand = build_candidates(s, seed)
    dec, pos = build_decisions(s, cfg["evaluation"]["split"])

    # ---------- Contrôles bloquants ----------
    n_ben, n_assoc_postes = len(s.benevoles), s.postes["association_id"].nunique()
    assert len(cand) == n_ben * n_assoc_postes == 911 * 102, len(cand)
    assert not cand.duplicated(["benevole_id", "association_id"]).any()
    assert len(pos) == 1705 and not pos.duplicated(["decision_id", "association_id"]).any()
    assert pos["nb_evenements_orientation"].sum() == 1749
    assert (dec["type_contexte"] == "DECISION_OBSERVEE").sum() == 878
    assert (dec["type_contexte"] == "PROFIL_SANS_ORIENTATION").sum() == 911 - s.orientations["benevole_id"].nunique()
    assert pos["association_id"].isin(cand["association_id"]).all(), "un positif hors univers de candidats"
    # Le poste représentatif appartient bien à l'association candidate.
    p2a = s.postes.set_index("poste_id")["association_id"]
    assert (cand["poste_representatif_id"].map(p2a) == cand["association_id"]).all()
    # Aucun négatif fabriqué ; colonnes toutes documentées.
    assert set(cand["label_etat"]) == {"NON_ETIQUETE"}
    undocumented = [c for c in cand.columns if c not in FEATURES_BY_NAME]
    assert not undocumented, f"colonnes non documentées : {undocumented}"
    # Règle métier 2 : 16 inférences de permis, donnée source préservée.
    b16 = cand.drop_duplicates("benevole_id")
    assert int(b16["permis_deduit_du_vehicule"].sum()) == 16
    assert ((b16["permis_deduit_du_vehicule"] == 1) <= (b16["permis_conduire"] == 0)).all()
    # Pas de département inventé.
    assert set(cand["departement_benevole"].dropna()) <= {"31"} and set(cand["departement_siege"].dropna()) <= {"31"}

    GOLD_CANON.mkdir(parents=True, exist_ok=True)
    write_csv(GOLD_CANON / "contextes_decision.csv", dec)
    write_csv(GOLD_CANON / "positifs_decision_association.csv", pos)
    write_csv(GOLD_CANON / "candidats_benevole_association.csv", cand)

    split_tab = dec[dec["type_contexte"] == "DECISION_OBSERVEE"].groupby("split_temporel").agg(
        decisions=("decision_id", "size"), benevoles=("benevole_id", "nunique"),
        positifs=("nb_associations_positives", "sum")).reset_index().to_dict(orient="records")
    meta = {
        "statut": "Gold canonique v1 (17/12/2026) - base de la baseline et de l'évaluation ; aucune performance de production",
        "entrees": {"silver_sqlite_contenu": "data/silver/ctb_silver.sqlite", "config": "configs/ranking.yaml"},
        "tables": {
            "contextes_decision": {
                "grain": "une décision = benevole_id × annee_orientation ; + un profil par bénévole sans orientation",
                "cle": ["decision_id"], "lignes": len(dec),
                "jointures": "benevole_id -> silver.benevoles",
                "note": "annee_orientation = seule granularité temporelle ; split par bénévole selon sa première année d'orientation"},
            "positifs_decision_association": {
                "grain": "décision × association orientée", "cle": ["decision_id", "association_id"], "lignes": len(pos),
                "label": "ACCORD_BENEVOLE_OBSERVE_SANS_PREUVE_DE_MISSION",
                "jointures": "decision_id -> contextes_decision ; association_id -> silver.associations",
                "note": "1 749 événements agrégés ; plusieurs postes d'une même association = une seule association"},
            "candidats_benevole_association": {
                "grain": "bénévole × association ayant ≥1 poste (univers élargi de 102 associations)",
                "cle": ["benevole_id", "association_id"], "lignes": len(cand),
                "label": "NON_ETIQUETE (absence d'orientation != refus)",
                "jointures": "benevole_id -> silver.benevoles ; association_id -> silver.associations ; poste_representatif_id -> silver.postes",
                "selection_candidats": "toutes les associations ayant au moins un poste ; aucun filtre sur préférences, permis, véhicule ou statut ; "
                                        "les drapeaux catalogue_* permettent de restreindre au catalogue de production",
                "poste_representatif": "argmax f_type_match + f_mode_match + 0,5·f_mobilite_compatible ; départage sha256 ; statut snapshot exclu"},
        },
        "effectifs_split": split_tab,
        "valeurs_manquantes": {
            "departement_benevole": int(cand.drop_duplicates("benevole_id")["departement_benevole"].isna().sum()),
            "departement_siege (sur 102 associations)": int(cand.drop_duplicates("association_id")["departement_siege"].isna().sum()),
            "meme_departement": "vide si un département est inconnu ; jamais imputé",
            "annee_orientation": "vide pour les profils sans orientation",
        },
        "risques_fuite": [
            {"risque": "statut_actuel (09/10/2026) utilisé pour des décisions 2022-2026", "traitement": "colonnes *_snapshot marquées PRODUCTION_SEULE ; exclues de l'évaluation ; diagnostic quantifié"},
            {"risque": "poste choisi historiquement", "traitement": "jamais utilisé : poste représentatif calculé sur le profil et le catalogue uniquement"},
            {"risque": "popularité calculée sur toute la période", "traitement": "non incluse au Gold ; référence calculée sur le train seulement"},
            {"risque": "catalogue anachronique (postes créés après une décision)", "traitement": "non corrigeable : pas de date de création ; limite documentée"},
            {"risque": "souhaits modifiés après l'orientation", "traitement": "non vérifiable : profil = état de l'export ; limite documentée"},
            {"risque": "bénévole présent dans plusieurs ensembles", "traitement": "split par bénévole (4 bénévoles ont 2 années d'orientation)"},
        ],
        "empreintes_sorties_sha256": {p.name: sha256_file(p) for p in sorted(GOLD_CANON.glob("*.csv"))},
    }
    write_json(GOLD_CANON / "gold_canonique_metadata.json", meta)
    write_feature_dictionary(cand)
    print(pd.Series({"contextes": len(dec), "positifs": len(pos), "candidats": len(cand), "features_documentees": len(FEATURES)}).to_string())


def write_feature_dictionary(cand: pd.DataFrame) -> None:
    lines = [
        "# Dictionnaire des features — Gold canonique `candidats_benevole_association.csv`",
        "",
        "> Fichier **généré** par `scripts/build_gold_canonique.py` depuis `src/ctb/features/specs.py` : ne pas éditer à la main.",
        "",
        "**Grain :** une ligne = un bénévole × une association ayant au moins un poste (911 × 102 = 92 922 lignes).",
        "**Label :** aucun dans cette table (`label_etat = NON_ETIQUETE`). Les positifs sont dans `positifs_decision_association.csv`.",
        "",
        "Usages : `CLE` identifiant (jamais une mesure de pertinence) · `CLASSEMENT` entre dans le score baseline · "
        "`EXPLICATION` affiché au conseiller · `DESCRIPTIF` disponible pour une future modélisation · "
        "`PRODUCTION_SEULE` statut du 09/10/2026, **interdit en évaluation historique** · `INDISPONIBLE` information non calculable.",
        "",
        "| Feature | Famille | Usage | Source | Formule / définition | Disponibilité temporelle | Valeurs manquantes | Exemple de valeurs |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for f in FEATURES:
        vals = cand[f.nom].dropna().astype(str).value_counts()
        ex = ", ".join(f"`{v}`" for v in vals.index[:3]) if len(vals) <= 50 or not f.nom.endswith("_id") else "identifiant"
        if f.nom.endswith("_id"):
            ex = "identifiant pseudonymisé"
        lines.append(f"| `{f.nom}` | {f.famille} | {f.usage} | {f.source} | {f.formule} | {f.disponibilite} | {f.manquants} | {ex} |")
    lines += ["", "## Variables écartées", "", "| Variable | Raison |", "|---|---|"]
    lines += [f"| {v} | {r} |" for v, r in EXCLUDED]
    lines += ["", "## Familles demandées et statut", "",
              "| Famille | Statut |", "|---|---|",
              "| Types de missions souhaités | Calculée (`rep_type_match`, `f_type_match_any`, parts) |",
              "| Modes de bénévolat | Calculée avec les 16 modes officiels ; les postes n'utilisent que 001-003 (`modes_souhaites_absents_du_catalogue`) |",
              "| Domaines d'activité | **Non calculable** comme affinité (pas de souhait de domaine) ; domaine conservé pour l'explication et la diversité |",
              "| Publics | **Non calculable** comme affinité (pas de souhait de public) ; publics du poste affichés |",
              "| Permis / véhicule | Calculée, règle métier 2 (permis déduit du véhicule tracé), jamais éliminatoire |",
              "| Départements | Calculée (`meme_departement`), inconnu conservé comme vide |",
              "| Caractéristiques associations / postes | Conservées (tailles, cotisation, formation, frais, capacité quasi constante) |",
              "| Disponibilité | **Non établie** : seuls les statuts du 09/10/2026 existent, usage production seulement |",
              "| Diversité | `domaine_code` utilisé par la pénalité de domaine répété |", ""]
    out = DOCS / "dictionnaires" / "dictionnaire_features.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
