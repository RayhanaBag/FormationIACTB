#!/usr/bin/env python3
"""Exécute pytest et écrit reports/06_tests_executes.md (+ junit XML).

Usage : .venv\\Scripts\\python.exe scripts\\run_tests_report.py
Code retour = celui de pytest.
"""
from __future__ import annotations

import platform
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "tests"


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    junit = OUT / "junit.xml"
    rc = subprocess.call([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", f"--junitxml={junit}"], cwd=ROOT)
    root = ET.parse(junit).getroot()
    suite = root if root.tag == "testsuite" else root.find("testsuite")
    rows, by_file = [], {}
    for tc in suite.iter("testcase"):
        status = "ÉCHEC" if tc.find("failure") is not None or tc.find("error") is not None else (
            "IGNORÉ" if tc.find("skipped") is not None else "OK")
        f = tc.get("classname", "").replace("tests.", "")
        by_file.setdefault(f, [0, 0])
        by_file[f][0] += 1
        by_file[f][1] += status == "OK"
        rows.append((f, tc.get("name"), status, float(tc.get("time", 0))))
    import pandas, numpy, yaml, dvc  # noqa: E401
    L = ["# CTB — 06. Rapport des tests exécutés", "",
         "> Fichier **généré** par `scripts/run_tests_report.py` (pytest).", "",
         f"- Exécution : {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} · Python {platform.python_version()} · "
         f"pandas {pandas.__version__} · numpy {numpy.__version__} · DVC {dvc.__version__} · {platform.system()} {platform.release()}",
         f"- Résultat : **{suite.get('tests')} tests, {int(suite.get('failures', 0))} échecs, {int(suite.get('errors', 0))} erreurs, "
         f"{int(suite.get('skipped', 0))} ignorés** en {float(suite.get('time', 0)):.1f} s", "",
         "## Par fichier", "", "| Fichier | Tests | OK | Objet |", "|---|---:|---:|---|"]
    objet = {
        "test_bronze_silver": "Bronze immuable (SHA-256), volumes, clés primaires/étrangères, intégrité et traçabilité Silver, règles mobilité/département",
        "test_referentiels": "16 modes officiels, codes texte, ambiguïté tranche d'âge 003, codes tous mappés",
        "test_gold_features": "Grain Gold, positifs, split par bénévole, colonnes documentées, sémantique département, absence de fuite, règles sur mini-jeu",
        "test_ranking": "3-5 associations distinctes, pas d'exclusion, département inconnu neutre, statut ignoré en évaluation, explications, configuration",
        "test_metrics_reproducibility": "Recall/Precision/NDCG/hit sur liste fictive, références aléatoires, couverture, reproductibilité Gold et fins de ligne",
    }
    for f, (n, ok) in sorted(by_file.items()):
        L.append(f"| `tests/{f}.py` | {n} | {ok} | {objet.get(f, '')} |")
    L += ["", "## Détail", "", "| Fichier | Test | Statut | Durée (s) |", "|---|---|---|---:|"]
    L += [f"| {f} | `{n}` | {s} | {t:.2f} |" for f, n, s, t in rows]
    L.append("")
    (ROOT / "reports" / "06_tests_executes.md").write_text("\n".join(L), encoding="utf-8", newline="\n")
    print(f"pytest rc={rc} ; rapport : reports/06_tests_executes.md")
    return rc


if __name__ == "__main__":
    sys.exit(main())
