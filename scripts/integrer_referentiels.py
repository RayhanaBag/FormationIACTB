#!/usr/bin/env python3
"""Intégrer les paramètres CTB en Silver sans altérer leur copie Bronze.

Usage: python scripts/build_bronze_silver.py
       python scripts/integrer_referentiels.py
       python scripts/build_gold_prototype.py
       python scripts/check_outputs.py
"""
from __future__ import annotations
import csv
import hashlib
import io
import json
from pathlib import Path
import sqlite3

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'data/bronze/parametres'
SILVER=ROOT/'data/silver'
REPORTS=ROOT/'reports'
NAMES=['annees_cotisation','categorie_professionnelle','domaines','modes_benevolat','mots_cles',
       'niveau_etude','prescripteur','situation_sociale','tranches_age','types_poste','types_public']
SOURCE='backup/ctb_repo.sql (source déclarée par l’archive de paramètres du 17/12/2026)'

def sha(bs):return hashlib.sha256(bs).hexdigest()

def main():
    report=json.loads((BASE/'verification.json').read_text(encoding='utf-8'))
    refs={}
    for name in NAMES:
        raw=(BASE/f'{name}.csv').read_bytes()
        rows=list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
        expected=report['tables'][name]
        if sha(raw)!=expected['sha256'] or len(rows)!=expected['lignes']:
            raise AssertionError(f'Intégrité / nombre de lignes incohérent pour {name}')
        if len(set(r['id'] for r in rows))!=len(rows):
            raise AssertionError(f'IDs doublonnés dans {name}')
        refs[name]=rows
    # The source itself records a real collision; avoid making code the PK for age ranges.
    duplicates={}
    for name,rows in refs.items():
        if name=='annees_cotisation':continue
        cnt={}
        for r in rows:cnt[r['code']]=cnt.get(r['code'],0)+1
        collisions={c:n for c,n in cnt.items() if n>1}
        if collisions:duplicates[name]=collisions
    if duplicates!={'tranches_age':{'003':2}}:
        raise AssertionError(f'Doublons de codes inattendus : {duplicates}')
    con=sqlite3.connect(SILVER/'ctb_silver.sqlite')
    con.execute('PRAGMA foreign_keys = ON')
    try:
        con.execute('BEGIN')
        for name in NAMES:
            tab='ref_'+name
            con.execute(f'DROP VIEW IF EXISTS v_{tab}')
            con.execute(f'DROP TABLE IF EXISTS {tab}')
            if name=='annees_cotisation':
                fields=['id','annee']
                con.execute(f'CREATE TABLE {tab}(id INTEGER PRIMARY KEY, annee INTEGER NOT NULL UNIQUE, source_sha256 TEXT NOT NULL)')
            elif name=='tranches_age':
                fields=['id','code','libelle','description','is_active','trancheInferieure','trancheSuperieure']
                con.execute(f'''CREATE TABLE {tab}(id INTEGER PRIMARY KEY,code TEXT NOT NULL,libelle TEXT NOT NULL,
                   description TEXT,is_active INTEGER NOT NULL CHECK(is_active IN (0,1)),
                   trancheInferieure INTEGER NOT NULL,trancheSuperieure INTEGER NOT NULL,
                   source_sha256 TEXT NOT NULL)''')
            else:
                fields=['id','code','libelle','description','is_active']
                con.execute(f'''CREATE TABLE {tab}(id INTEGER PRIMARY KEY,code TEXT NOT NULL UNIQUE,libelle TEXT NOT NULL,
                  description TEXT,is_active INTEGER NOT NULL CHECK(is_active IN (0,1)),source_sha256 TEXT NOT NULL)''')
            source_hash=report['tables'][name]['sha256']
            batch=[]
            for r in refs[name]:
                row=[r[f] if r[f]!='' else None for f in fields]
                # Preserve all reference codes as exact strings, with leading zeros.
                batch.append(tuple(row+[source_hash]))
            con.executemany(f'INSERT INTO {tab}({",".join(fields)},source_sha256) VALUES({",".join("?" for _ in range(len(fields)+1))})',batch)
        con.executescript('''
        CREATE VIEW IF NOT EXISTS v_associations_referentiel AS
        SELECT a.*,r.libelle AS domaine_libelle_reference,r.is_active AS domaine_reference_actif
        FROM associations a LEFT JOIN ref_domaines r ON a.domaine_code=r.code;
        CREATE VIEW IF NOT EXISTS v_postes_referentiel AS
        SELECT p.*,t.libelle AS type_libelle_reference,m.libelle AS mode_libelle_reference,
          m.description AS mode_description_reference,t.is_active AS type_reference_actif,m.is_active AS mode_reference_actif
        FROM postes p LEFT JOIN ref_types_poste t ON p.type_code=t.code
                      LEFT JOIN ref_modes_benevolat m ON p.mode_code=m.code;
        CREATE VIEW IF NOT EXISTS v_benevole_types_referentiel AS
        SELECT t.benevole_id,t.type_code,r.libelle AS type_libelle_reference,r.is_active AS type_reference_actif
        FROM benevole_types_souhaites t LEFT JOIN ref_types_poste r ON t.type_code=r.code;
        CREATE VIEW IF NOT EXISTS v_benevole_modes_referentiel AS
        SELECT m.benevole_id,m.mode_code,r.libelle AS mode_libelle_reference,r.description AS mode_description_reference,
               r.is_active AS mode_reference_actif
        FROM benevole_modes_souhaites m LEFT JOIN ref_modes_benevolat r ON m.mode_code=r.code;
        CREATE VIEW IF NOT EXISTS v_poste_publics_referentiel AS
        SELECT p.poste_id,p.public_code,r.libelle AS public_libelle_reference,r.is_active AS public_reference_actif
        FROM poste_publics p LEFT JOIN ref_types_public r ON p.public_code=r.code;
        ''')
        # All active referential codes used by the educational CSVs must map unambiguously.
        tests={
          'association_domaine_non_reference':'''SELECT COUNT(*) FROM associations a LEFT JOIN ref_domaines r ON a.domaine_code=r.code WHERE r.id IS NULL''',
          'poste_type_non_reference':'''SELECT COUNT(*) FROM postes p LEFT JOIN ref_types_poste r ON p.type_code=r.code WHERE r.id IS NULL''',
          'poste_mode_non_reference':'''SELECT COUNT(*) FROM postes p LEFT JOIN ref_modes_benevolat r ON p.mode_code=r.code WHERE r.id IS NULL''',
          'souhait_type_non_reference':'''SELECT COUNT(*) FROM benevole_types_souhaites p LEFT JOIN ref_types_poste r ON p.type_code=r.code WHERE r.id IS NULL''',
          'souhait_mode_non_reference':'''SELECT COUNT(*) FROM benevole_modes_souhaites p LEFT JOIN ref_modes_benevolat r ON p.mode_code=r.code WHERE r.id IS NULL''',
          'poste_public_non_reference':'''SELECT COUNT(*) FROM poste_publics p LEFT JOIN ref_types_public r ON p.public_code=r.code WHERE r.id IS NULL''',
          'poste_type_libelle_ecart':'''SELECT COUNT(*) FROM postes p JOIN ref_types_poste r ON p.type_code=r.code WHERE p.type_libelle != r.libelle''',
          'poste_mode_libelle_ecart':'''SELECT COUNT(*) FROM postes p JOIN ref_modes_benevolat r ON p.mode_code=r.code WHERE p.mode_libelle != r.libelle''',
          'association_domaine_libelle_ecart':'''SELECT COUNT(*) FROM associations a JOIN ref_domaines r ON a.domaine_code=r.code WHERE a.domaine_libelle != r.libelle'''
        }
        testres={n:con.execute(q).fetchone()[0] for n,q in tests.items()}
        if any(testres.values()):raise AssertionError(f'Codes or labels mismatch: {testres}')
        counts={n:con.execute(f'SELECT COUNT(*) FROM ref_{n}').fetchone()[0] for n in NAMES}
        for name in NAMES:
            tab='ref_'+name
            cur=con.execute(f'SELECT * FROM {tab} ORDER BY id')
            with (SILVER/f'{tab}.csv').open('w',encoding='utf-8',newline='') as f:
                wr=csv.writer(f);wr.writerow([c[0] for c in cur.description]);wr.writerows(cur)
        for name in ('v_associations_referentiel','v_postes_referentiel','v_benevole_types_referentiel',
                     'v_benevole_modes_referentiel','v_poste_publics_referentiel'):
            cur=con.execute(f'SELECT * FROM {name}')
            with (SILVER/f'{name}.csv').open('w',encoding='utf-8',newline='') as f:
                wr=csv.writer(f);wr.writerow([c[0] for c in cur.description]);wr.writerows(cur)
        # No source table is mutated. Deleting source columns or rewriting unknown codes is forbidden.
        con.commit()
    except Exception:
        con.rollback();raise
    finally:con.close()
    summary={
      'source':SOURCE,
      'codes_reference_sha256_validated':True,
      'n_referentiels':len(refs),
      'counts':counts,
      'duplicate_codes':duplicates,
      'normalization_codes':'Codes texte, zéros initiaux conservés ; tranches_age jointure par id uniquement',
      'reference_crosscheck':testres,
      'notable_mappings':{
        '001':'Poste Permanent (missions récurrentes) dans modes_benevolat',
        '004':'Collectes alimentaires semaine dans modes_benevolat',
        '005':'Collectes alimentaires week-end dans modes_benevolat',
        '016':'Coopérateur (Actionnaire de la coopérative) dans modes_benevolat'
      },
      'caveats':['Le mode Poste Permanent renseigne un type de poste, pas la disponibilité actuelle ni une date de début.',
                 'Le code tranches_age=003 est non unique: IDs 3 et 4.',
                 'Les référentiels ne contiennent aucune adresse, date de mission, ni accord/refus historique supplémentaire.']}
    (REPORTS/'04_validation_referentiels.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')  # [2026-12-17] fins de ligne LF deterministes (Windows/Linux)
    print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
