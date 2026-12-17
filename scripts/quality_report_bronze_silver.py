#!/usr/bin/env python3
"""Rapport qualité Bronze + Silver : contrôles réellement exécutés et leurs résultats.

Ne modifie aucune donnée. Sorties :
  reports/05_qualite_bronze_silver.json   résultats machine
  reports/05_qualite_bronze_silver.md     rapport lisible
Usage : .venv\\Scripts\\python.exe scripts\\quality_report_bronze_silver.py
Code retour 1 si un contrôle BLOQUANT échoue.
"""
from __future__ import annotations

import hashlib
import io
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd  # noqa: E402

from ctb.paths import BRONZE, REPORTS, SILVER_DB  # noqa: E402
from ctb.utils import write_json  # noqa: E402

EXPECTED_ROWS = {"benevoles": 911, "associations": 158, "postes": 277, "orientations": 1749}
PK = {"benevoles": "benevole_id", "associations": "association_id", "postes": "poste_id", "orientations": "orientation_id"}
MULTI = {("benevoles", "types_souhaites"): "types_poste", ("benevoles", "modes_souhaites"): "modes_benevolat",
         ("postes", "publics_codes"): "types_public"}
results: list[dict] = []


def check(nom: str, ok: bool, valeur, bloquant: bool = True, detail: str = "") -> None:
    results.append({"controle": nom, "statut": ("OK" if bloquant else "INFO") if ok else ("ECHEC" if bloquant else "ALERTE"),
                    "bloquant": bloquant, "valeur": valeur, "detail": detail})


def infer_type(s: pd.Series) -> str:
    if s.isin(["0", "1"]).all():
        return "booléen 0/1"
    if s.str.fullmatch(r"\d{4}").all() and s.astype(int).between(1990, 2100).all():
        return "année (entier)"
    if s.str.contains("|", regex=False).any():
        return "multivalué (codes séparés par |)"
    if s.str.fullmatch(r"[A-Z]_[0-9a-f]{32}").all():
        return "identifiant pseudonymisé (hash)"
    if s.str.fullmatch(r"\d{3}").all():
        return "code texte 3 chiffres (zéros initiaux)"
    return f"catégoriel texte ({s.nunique()} modalités)"


def main() -> int:
    man = json.loads((BRONZE / "manifest.json").read_text(encoding="utf-8"))
    raw, df = {}, {}
    for name in EXPECTED_ROWS:
        raw[name] = (BRONZE / f"{name}.csv").read_bytes()
        df[name] = pd.read_csv(io.BytesIO(raw[name]), dtype=str, keep_default_na=False, encoding="utf-8")
        info = man["files"][f"{name}.csv"]
        check(f"bronze.{name}.sha256_manifeste", hashlib.sha256(raw[name]).hexdigest() == info["sha256"], info["sha256"][:16] + "…")
        check(f"bronze.{name}.volume", len(df[name]) == EXPECTED_ROWS[name] == info["rows"], len(df[name]))
        check(f"bronze.{name}.colonnes", list(df[name].columns) == info["columns"], len(df[name].columns))
        check(f"bronze.{name}.pk_unique", df[name][PK[name]].is_unique, int(df[name][PK[name]].duplicated().sum()))
        other = [c for c in df[name].columns if c != PK[name]]
        dup = int(df[name].duplicated(other).sum())
        check(f"bronze.{name}.doublons_stricts_hors_pk", True, dup, bloquant=False,
              detail="lignes identiques sur toutes les colonnes hors clé (non supprimées ; information)")
        check(f"bronze.{name}.cellules_vides", int((df[name] == "").sum().sum()) == 0, int((df[name] == "").sum().sum()))
        check(f"bronze.{name}.bom_absent", not raw[name].startswith(b"\xef\xbb\xbf"), raw[name][:3].hex(), bloquant=False)
        check(f"bronze.{name}.fins_de_ligne", True, "CRLF" if b"\r\n" in raw[name] else "LF", bloquant=False)
    params = BRONZE / "parametres"
    ver = json.loads((params / "verification.json").read_text(encoding="utf-8"))
    refs = {}
    for t, info in ver["tables"].items():
        b = (params / f"{t}.csv").read_bytes()
        refs[t] = pd.read_csv(io.BytesIO(b), dtype=str, keep_default_na=False)
        check(f"bronze.parametres.{t}.sha256", hashlib.sha256(b).hexdigest() == info["sha256"], info["sha256"][:16] + "…")
        check(f"bronze.parametres.{t}.volume", len(refs[t]) == info["lignes"], len(refs[t]))
    dup003 = refs["tranches_age"]["code"].value_counts()
    check("bronze.parametres.tranches_age.code_003_ambigu_preserve", int(dup003.get("003", 0)) == 2, int(dup003.get("003", 0)),
          bloquant=False, detail="ids 3 (40-55 ans) et 4 (>55 ans) partagent le code 003 : jointure par id uniquement")

    b, a, p, o = df["benevoles"], df["associations"], df["postes"], df["orientations"]
    check("relation.orientations.benevole_id->benevoles", o["benevole_id"].isin(b["benevole_id"]).all(), int((~o["benevole_id"].isin(b["benevole_id"])).sum()))
    check("relation.orientations.poste_id->postes", o["poste_id"].isin(p["poste_id"]).all(), int((~o["poste_id"].isin(p["poste_id"])).sum()))
    check("relation.postes.association_id->associations", p["association_id"].isin(a["association_id"]).all(), int((~p["association_id"].isin(a["association_id"])).sum()))
    check("relation.orientations.association_id->associations", o["association_id"].isin(a["association_id"]).all(), int((~o["association_id"].isin(a["association_id"])).sum()))
    m = o.merge(p[["poste_id", "association_id"]], on="poste_id", suffixes=("", "_poste"))
    check("relation.orientations.association=association_du_poste", (m["association_id"] == m["association_id_poste"]).all(), int((m["association_id"] != m["association_id_poste"]).sum()))
    ob = o.merge(b[["benevole_id", "annee_accueil"]], on="benevole_id")
    delta = ob["annee_orientation"].astype(int) - ob["annee_accueil"].astype(int)
    check("coherence.annee_orientation>=annee_accueil", (delta >= 0).all(), {"egale": int((delta == 0).sum()), "posterieure": int((delta > 0).sum()), "anterieure": int((delta < 0).sum())})
    yrs = sorted(set(o["annee_orientation"]) | set(b["annee_accueil"]))
    check("coherence.annees_dans_2022_2026", set(yrs) <= {str(y) for y in range(2022, 2027)}, yrs)
    pairs = o.drop_duplicates(["benevole_id", "association_id"]).shape[0]
    check("granularite.paires_benevole_association", pairs == 1705, pairs, bloquant=False, detail="1 749 événements -> 1 705 paires")
    triples = o.drop_duplicates(["benevole_id", "association_id", "annee_orientation"]).shape[0]
    check("granularite.triplets_benevole_association_annee", triples == 1705, triples, bloquant=False)
    multi_post = int(o.duplicated(["benevole_id", "poste_id"]).sum())
    check("doublons.orientation_meme_benevole_meme_poste", True, multi_post, bloquant=False, detail="événements répétés sur le même poste (conservés)")
    for (t, c), ref in MULTI.items():
        tok = df[t][c].str.split("|").explode()
        codes = set(refs[ref]["code"])
        check(f"multivalue.{t}.{c}.jetons_vides", (tok != "").all(), int((tok == "").sum()))
        check(f"multivalue.{t}.{c}.doublons_internes", not df[t][c].str.split("|").map(lambda x: len(x) != len(set(x))).any(), 0)
        check(f"multivalue.{t}.{c}.codes_hors_referentiel", tok.isin(codes).all(), sorted(set(tok) - codes))
    for t, c, ref in (("associations", "domaine_code", "domaines"), ("postes", "type_code", "types_poste"), ("postes", "mode_code", "modes_benevolat")):
        check(f"referentiel.{t}.{c}", df[t][c].isin(set(refs[ref]["code"])).all(), sorted(set(df[t][c]) - set(refs[ref]["code"])))
    for t, cols in (("benevoles", ["permis_conduire", "vehicule_personnel", "experience_benevolat_declaree"]),
                    ("associations", ["cotisation_benevole_demandee", "statut_actuel"]),
                    ("postes", ["contact_public", "competence_pro_souhaitee", "permis_requis", "vehicule_requis", "formation_assuree", "frais_rembourses", "statut_actuel"])):
        for c in cols:
            check(f"booleen.{t}.{c}", df[t][c].isin(["0", "1"]).all(), df[t][c].value_counts().to_dict())
    check("zones.benevoles", set(b["zone_residence"]) <= {"31", "inconnue_ou_hors31"}, b["zone_residence"].value_counts().to_dict(), bloquant=False)
    check("zones.associations", set(a["zone_siege"]) <= {"31", "inconnue_ou_hors31"}, a["zone_siege"].value_counts().to_dict(), bloquant=False)
    check("mobilite.vehicule_sans_permis", True, int(((b["vehicule_personnel"] == "1") & (b["permis_conduire"] == "0")).sum()), bloquant=False,
          detail="règle métier 2 : permis réputé (inférence tracée en Silver, donnée source conservée)")
    check("codes.type_permis_0_non_documente", True, b["type_permis"].value_counts().to_dict(), bloquant=False, detail="sens du code 0 inconnu : non traduit")
    check("catalogue.capacite_postes", True, p["capacite_postes"].value_counts().to_dict(), bloquant=False, detail="quasi constante")
    check("catalogue.modes_utilises_par_postes", True, sorted(set(p["mode_code"])), bloquant=False, detail="souhaits 004-015 sans poste correspondant")
    types = {t: {c: infer_type(d[c]) for c in d.columns} for t, d in df.items()}

    # ---------------- SILVER ----------------
    cx = sqlite3.connect(SILVER_DB)
    q = lambda sql: cx.execute(sql).fetchall()  # noqa: E731
    check("silver.integrity_check", q("PRAGMA integrity_check")[0][0] == "ok", q("PRAGMA integrity_check")[0][0])
    check("silver.foreign_key_check", q("PRAGMA foreign_key_check") == [], len(q("PRAGMA foreign_key_check")))
    for t, n in EXPECTED_ROWS.items():
        check(f"silver.{t}.volume", q(f"SELECT COUNT(*) FROM {t}")[0][0] == n, q(f"SELECT COUNT(*) FROM {t}")[0][0])
    for (t, c), _ in MULTI.items():
        link = {"types_souhaites": "benevole_types_souhaites", "modes_souhaites": "benevole_modes_souhaites", "publics_codes": "poste_publics"}[c]
        n_tok = int(df[t][c].str.split("|").map(len).sum())
        check(f"silver.{link}.volume=nb_jetons_bronze", q(f"SELECT COUNT(*) FROM {link}")[0][0] == n_tok, n_tok)
    # Traçabilité ligne à ligne : raw_row_sha256 et raw_row_number recalculés sur le Bronze.
    for t in EXPECTED_ROWS:
        lines = raw[t].splitlines(keepends=True)
        rows = q(f"SELECT {PK[t]}, raw_row_number, raw_row_sha256, batch_id FROM {t}")
        bad = sum(1 for pk, num, h, _ in rows if hashlib.sha256(lines[num - 1]).hexdigest() != h or not lines[num - 1].decode().startswith(pk + ","))
        check(f"tracabilite.{t}.empreinte_ligne_bronze", bad == 0, bad)
        check(f"tracabilite.{t}.batch_id", {r[3] for r in rows} == {man["batch_id"]}, man["batch_id"])
    for ref, n in {"modes_benevolat": 16, "types_poste": 20, "types_public": 10, "domaines": 20}.items():
        codes = [r[0] for r in q(f"SELECT code FROM ref_{ref}")]
        check(f"silver.ref_{ref}.codes_texte_3_chiffres", len(codes) == n and all(len(c) == 3 for c in codes), n)
    check("silver.ref_tranches_age.code_003_deux_ids", q("SELECT COUNT(*) FROM ref_tranches_age WHERE code='003'")[0][0] == 2, 2, bloquant=False)
    check("silver.v_benevole_mobilite_metier.permis_deduit", q("SELECT COUNT(*) FROM v_benevole_mobilite_metier WHERE permis_deduit_du_vehicule=1")[0][0] == 16, 16)
    check("silver.benevoles.permis_conduire_source_preserve",
          q("SELECT COUNT(*) FROM benevoles b JOIN v_benevole_mobilite_metier v USING(benevole_id) WHERE v.permis_deduit_du_vehicule=1 AND b.permis_conduire=0")[0][0] == 16, 16)
    check("silver.v_benevole_departement.31", q("SELECT COUNT(*) FROM v_benevole_departement WHERE departement_residence='31'")[0][0] == 324, 324)
    check("silver.v_benevole_departement.inconnu_reste_null", q("SELECT COUNT(*) FROM v_benevole_departement WHERE departement_residence IS NULL")[0][0] == 587, 587)
    check("silver.v_association_departement.31", q("SELECT COUNT(*) FROM v_association_departement WHERE departement_siege='31'")[0][0] == 142, 142)
    qe = dict(q("SELECT code, COUNT(*) FROM quality_events GROUP BY code"))
    check("silver.quality_events.total", sum(qe.values()) == 570, qe, bloquant=False)
    cx.close()

    failed = [r for r in results if r["statut"] == "ECHEC"]
    summary = {"nb_controles": len(results), "ok": sum(r["statut"] == "OK" for r in results),
               "info": sum(r["statut"] == "INFO" for r in results),
               "alertes": sum(r["statut"] == "ALERTE" for r in results), "echecs_bloquants": len(failed),
               "batch_id": man["batch_id"], "types_inferes": types, "controles": results}
    write_json(REPORTS / "05_qualite_bronze_silver.json", summary)
    write_md(summary)
    print(f"{summary['nb_controles']} contrôles : {summary['ok']} OK, {summary['info']} INFO, {summary['alertes']} alertes, {summary['echecs_bloquants']} échecs bloquants")
    return 1 if failed else 0


def write_md(sm: dict) -> None:
    L = ["# CTB — 05. Rapport qualité Bronze & Silver (contrôles exécutés)", "",
         "> Fichier **généré** par `scripts/quality_report_bronze_silver.py`. Aucune donnée n'est modifiée par ce script.", "",
         f"**Lot :** `{sm['batch_id']}` · **{sm['nb_controles']} contrôles** : {sm['ok']} OK (bloquants passés), {sm['info']} INFO (constats documentés), {sm['alertes']} ALERTE, "
         f"**{sm['echecs_bloquants']} échec bloquant**.", "",
         "Statuts : `OK` contrôle bloquant passé · `INFO` constat non bloquant documenté (volume, code ambigu, point métier) · `ALERTE` contrôle non bloquant en écart · `ECHEC` contrôle bloquant en échec.", "",
         "| Contrôle | Statut | Bloquant | Valeur observée | Commentaire |", "|---|---|---|---|---|"]
    for r in sm["controles"]:
        v = json.dumps(r["valeur"], ensure_ascii=False)
        L.append(f"| `{r['controle']}` | {r['statut']} | {'oui' if r['bloquant'] else 'non'} | {v[:120]} | {r['detail']} |")
    L += ["", "## Types inférés des colonnes Bronze", "", "| Table | Colonne | Type inféré |", "|---|---|---|"]
    for t, cols in sm["types_inferes"].items():
        L += [f"| {t} | `{c}` | {ty} |" for c, ty in cols.items()]
    L.append("")
    (REPORTS / "05_qualite_bronze_silver.md").write_text("\n".join(L), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    sys.exit(main())
