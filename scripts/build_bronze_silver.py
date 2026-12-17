#!/usr/bin/env python3
"""CTB: source-faithful Bronze ingestion and lossless-relational Silver build.
Pure Python stdlib; run from any directory. Does not fabricate historical candidate sets.
"""
from __future__ import annotations
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import collections

ROOT=Path(__file__).resolve().parents[1]
BRONZE=ROOT/'data'/'bronze'; SILVER=ROOT/'data'/'silver'; REPORTS=ROOT/'reports'
FILES={ 'associations': 'association_id', 'benevoles':'benevole_id', 'postes':'poste_id', 'orientations':'orientation_id' }
COLUMNS={
 'associations':['association_id','association_alias','domaine_code','domaine_libelle','taille_salaries','taille_benevoles','cotisation_benevole_demandee','zone_siege','statut_actuel'],
 'benevoles':['benevole_id','annee_accueil','types_souhaites','modes_souhaites','permis_conduire','type_permis','vehicule_personnel','experience_benevolat_declaree','zone_residence'],
 'postes':['poste_id','association_id','type_code','type_libelle','mode_code','mode_libelle','publics_codes','contact_public','competence_pro_souhaitee','permis_requis','type_permis_requis','vehicule_requis','formation_assuree','frais_rembourses','capacite_postes','statut_actuel'],
 'orientations':['orientation_id','benevole_id','poste_id','association_id','annee_orientation']}
BOOL_FIELDS={
 'associations':['cotisation_benevole_demandee','statut_actuel'],
 'benevoles':['permis_conduire','vehicule_personnel','experience_benevolat_declaree'],
 'postes':['contact_public','competence_pro_souhaitee','permis_requis','vehicule_requis','formation_assuree','frais_rembourses','statut_actuel'],
 'orientations':[]}

def sha(bs: bytes) -> str: return hashlib.sha256(bs).hexdigest()

def read_source(name):
 raw=(BRONZE/f'{name}.csv').read_bytes()
 # The supplied files consist of one complete CSV record per physical line, without quoting.
 lines=raw.splitlines(keepends=True)
 if any(b'"' in line for line in lines):
  raise ValueError(f'quoted/multiline rows require another raw-row mapping: {name}')
 rows=list(csv.DictReader(raw.decode('utf-8-sig').splitlines()))
 if len(rows)+1 != len(lines): raise ValueError(f'physical CSV lines != records for {name}')
 if not rows: raise ValueError(f'no records: {name}')
 if list(rows[0]) != COLUMNS[name]: raise ValueError(f'schema drift: {name}, {list(rows[0])}')
 for i,row in enumerate(rows, start=2):
  if any(k is None for k in row): raise ValueError(f'extra cells: {name}:{i}')
  if any(v is None or v=='' for v in row.values()): raise ValueError(f'empty cell not accepted without review: {name}:{i}')
  row['_raw_row_number']=i
  row['_raw_row_sha256']=sha(lines[i-1])
 return raw,rows

def main():
 ds={}; manifest_files={}
 for name,pk in FILES.items():
  raw,rs=read_source(name); ds[name]=rs
  if len({r[pk] for r in rs})!=len(rs): raise ValueError(f'primary key duplicate in {name}')
  for r in rs:
   for field in BOOL_FIELDS[name]:
    if r[field] not in ('0','1'):raise ValueError(f'unexpected boolean {name}.{field}={r[field]}')
  manifest_files[f'{name}.csv']={'sha256':sha(raw),'bytes':len(raw),'rows':len(rs),'columns':COLUMNS[name]}
 batch_id='ctb_20261009_'+sha(''.join(v['sha256'] for v in manifest_files.values()).encode())[:12]
 # [2026-12-17] Reproductibilité : l'horodatage d'ingestion n'est renouvelé que si le lot source change
 # (batch_id ou empreintes). Sinon le manifeste reste octet-identique, ce qui évite à DVC/Git
 # de détecter un faux changement à chaque exécution.
 run_ts=datetime.now(timezone.utc).isoformat(timespec='seconds')
 previous=BRONZE/'manifest.json'
 if previous.exists():
  try:
   old=json.loads(previous.read_text(encoding='utf-8'))
   if old.get('batch_id')==batch_id and old.get('files')==manifest_files:run_ts=old.get('run_generated_utc',run_ts)
  except (ValueError,OSError):pass
 manifest={'batch_id':batch_id,'source_business_snapshot_date':'2026-10-09',
    'source_case_document_date':'2026-12-15','run_generated_utc':run_ts,
    'hash_algorithm':'SHA-256', 'row_hash_definition':'SHA-256 of exact physical source row bytes including newline',
    'immutability':'bronze files copied byte-for-byte from user archive; no changes',
    'verification_json_supplied':False,'files':manifest_files}
 (BRONZE/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')  # [2026-12-17] fins de ligne LF deterministes (Windows/Linux)
 A={r['association_id']:r for r in ds['associations']}; B={r['benevole_id']:r for r in ds['benevoles']}; P={r['poste_id']:r for r in ds['postes']}
 errors=[]; notices=[]
 def error(code,desc):errors.append({'code':code,'description':desc})
 def note(code,table,rid,description):
  level='Règle métier validée : permis déduit du véhicule' if code=='CAR_WITHOUT_LICENSE' else 'Signalement non éliminatoire / examen métier'
  notices.append({'code':code,'table':table,'record_id':rid,'description':description,'level':level})
 for p in ds['postes']:
  if p['association_id'] not in A:error('FK_POSTE_ASSOC',p['poste_id'])
 for o in ds['orientations']:
  if o['benevole_id'] not in B:error('FK_ORI_BEN',o['orientation_id'])
  if o['poste_id'] not in P:error('FK_ORI_POS',o['orientation_id'])
  if o['association_id'] not in A:error('FK_ORI_ASSOC',o['orientation_id'])
  if o['poste_id'] in P and o['association_id']!=P[o['poste_id']]['association_id']:
   error('ORIENTATION_ASSOC_NOT_POSTE_ASSOC',o['orientation_id'])
  if o['benevole_id'] in B and int(o['annee_orientation'])<int(B[o['benevole_id']]['annee_accueil']):
   error('ORIENTATION_BEFORE_INTAKE',o['orientation_id'])
 if errors:
  (REPORTS/'blocking_errors.json').write_text(json.dumps(errors,indent=2),encoding='utf-8',newline='\n')  # [2026-12-17] fins de ligne LF deterministes (Windows/Linux)
  raise ValueError('blocking errors, inspect reports/blocking_errors.json')
 for b in ds['benevoles']:
  if b['vehicule_personnel']=='1' and b['permis_conduire']=='0':note('CAR_WITHOUT_LICENSE','benevoles',b['benevole_id'],'Véhicule personnel déclaré et permis non déclaré')
  if b['permis_conduire']=='0' and b['type_permis']!='0':note('LICENSE_TYPE_WITHOUT_LICENSE','benevoles',b['benevole_id'],'Type de permis renseigné sans permis déclaré')
  if b['permis_conduire']=='1' and b['type_permis']=='0':note('LICENSE_WITH_UNSPECIFIED_TYPE','benevoles',b['benevole_id'],'Permis déclaré sans type spécifique renseigné')
 for p in ds['postes']:
  if p['vehicule_requis']=='1' and p['permis_requis']=='0':note('VEHICLE_REQUIRED_LICENSE_NOT_FLAGGED','postes',p['poste_id'],'Véhicule requis mais permis non explicitement requis')
  if p['permis_requis']=='1' and p['type_permis_requis']=='0':note('LICENSE_REQUIRED_TYPE_UNSPECIFIED','postes',p['poste_id'],'Permis requis, type de permis non spécifié')
 for o in ds['orientations']:
  b,p=B[o['benevole_id']],P[o['poste_id']]
  if p['type_code'] not in b['types_souhaites'].split('|'):note('ORIENT_TYPE_NOT_WISHED','orientations',o['orientation_id'],'Orientation type hors souhaits déclarés')
  if p['mode_code'] not in b['modes_souhaites'].split('|'):note('ORIENT_MODE_NOT_WISHED','orientations',o['orientation_id'],'Orientation mode hors souhaits déclarés')
  if p['permis_requis']=='1' and b['permis_conduire']=='0':note('ORIENT_LICENSE_CONFLICT','orientations',o['orientation_id'],'Permis exigé et non déclaré')
  if p['vehicule_requis']=='1' and b['vehicule_personnel']=='0':note('ORIENT_VEHICLE_CONFLICT','orientations',o['orientation_id'],'Véhicule exigé et non déclaré')
 qa_counts=dict(sorted(collections.Counter(e['code'] for e in notices).items()))
 SILVER.mkdir(parents=True,exist_ok=True)
 dest=SILVER/'ctb_silver.sqlite'
 if dest.exists():dest.unlink()
 cx=sqlite3.connect(dest);cx.execute('PRAGMA foreign_keys = ON')
 schema='''
 CREATE TABLE associations(association_id TEXT PRIMARY KEY,association_alias TEXT NOT NULL,domaine_code TEXT NOT NULL,domaine_libelle TEXT NOT NULL,taille_salaries TEXT NOT NULL,taille_benevoles TEXT NOT NULL,cotisation_benevole_demandee INTEGER NOT NULL CHECK(cotisation_benevole_demandee IN (0,1)),zone_siege TEXT NOT NULL,statut_actuel INTEGER NOT NULL CHECK(statut_actuel IN (0,1)),batch_id TEXT NOT NULL,raw_row_number INTEGER NOT NULL,raw_row_sha256 TEXT NOT NULL);
 CREATE TABLE benevoles(benevole_id TEXT PRIMARY KEY,annee_accueil INTEGER NOT NULL,permis_conduire INTEGER NOT NULL CHECK(permis_conduire IN (0,1)),type_permis TEXT NOT NULL,vehicule_personnel INTEGER NOT NULL CHECK(vehicule_personnel IN (0,1)),experience_benevolat_declaree INTEGER NOT NULL CHECK(experience_benevolat_declaree IN (0,1)),zone_residence TEXT NOT NULL,batch_id TEXT NOT NULL,raw_row_number INTEGER NOT NULL,raw_row_sha256 TEXT NOT NULL);
 CREATE TABLE postes(poste_id TEXT PRIMARY KEY,association_id TEXT NOT NULL REFERENCES associations(association_id),type_code TEXT NOT NULL,type_libelle TEXT NOT NULL,mode_code TEXT NOT NULL,mode_libelle TEXT NOT NULL,contact_public INTEGER NOT NULL CHECK(contact_public IN (0,1)),competence_pro_souhaitee INTEGER NOT NULL CHECK(competence_pro_souhaitee IN (0,1)),permis_requis INTEGER NOT NULL CHECK(permis_requis IN (0,1)),type_permis_requis TEXT NOT NULL,vehicule_requis INTEGER NOT NULL CHECK(vehicule_requis IN (0,1)),formation_assuree INTEGER NOT NULL CHECK(formation_assuree IN (0,1)),frais_rembourses INTEGER NOT NULL CHECK(frais_rembourses IN (0,1)),capacite_postes TEXT NOT NULL,statut_actuel INTEGER NOT NULL CHECK(statut_actuel IN (0,1)),batch_id TEXT NOT NULL,raw_row_number INTEGER NOT NULL,raw_row_sha256 TEXT NOT NULL);
 CREATE TABLE orientations(orientation_id TEXT PRIMARY KEY,benevole_id TEXT NOT NULL REFERENCES benevoles(benevole_id),poste_id TEXT NOT NULL REFERENCES postes(poste_id),association_id TEXT NOT NULL REFERENCES associations(association_id),annee_orientation INTEGER NOT NULL,batch_id TEXT NOT NULL,raw_row_number INTEGER NOT NULL,raw_row_sha256 TEXT NOT NULL);
 CREATE TABLE benevole_types_souhaites(benevole_id TEXT NOT NULL REFERENCES benevoles(benevole_id),type_code TEXT NOT NULL,PRIMARY KEY(benevole_id,type_code));
 CREATE TABLE benevole_modes_souhaites(benevole_id TEXT NOT NULL REFERENCES benevoles(benevole_id),mode_code TEXT NOT NULL,PRIMARY KEY(benevole_id,mode_code));
 CREATE TABLE poste_publics(poste_id TEXT NOT NULL REFERENCES postes(poste_id),public_code TEXT NOT NULL,PRIMARY KEY(poste_id,public_code));
 CREATE TABLE quality_events(event_id INTEGER PRIMARY KEY AUTOINCREMENT,code TEXT NOT NULL,table_name TEXT NOT NULL,record_id TEXT NOT NULL,description TEXT NOT NULL,level TEXT NOT NULL);
 CREATE INDEX idx_orient_ben ON orientations(benevole_id);
 CREATE INDEX idx_orient_assoc ON orientations(association_id);
 CREATE INDEX idx_post_assoc ON postes(association_id);
 -- The source zones are retained unchanged; this view only derives a known department.
 -- Unknown/outside-31 is strictly unknown: the original extract does not give a code.
 CREATE VIEW v_benevole_departement AS
 SELECT benevole_id, zone_residence AS zone_source,
 CASE WHEN (LENGTH(zone_residence)=2 AND zone_residence GLOB '[0-9][0-9]' AND CAST(zone_residence AS INTEGER) BETWEEN 1 AND 95 AND zone_residence <> '20') OR zone_residence IN ('2A','2B','971','972','973','974','975','976') THEN zone_residence ELSE NULL END AS departement_residence
 FROM benevoles;
 CREATE VIEW v_association_departement AS
 SELECT association_id, zone_siege AS zone_source,
 CASE WHEN (LENGTH(zone_siege)=2 AND zone_siege GLOB '[0-9][0-9]' AND CAST(zone_siege AS INTEGER) BETWEEN 1 AND 95 AND zone_siege <> '20') OR zone_siege IN ('2A','2B','971','972','973','974','975','976') THEN zone_siege ELSE NULL END AS departement_siege
 FROM associations;
 CREATE VIEW v_benevole_mobilite_metier AS
 SELECT benevole_id, permis_conduire AS permis_declare, vehicule_personnel AS vehicule_declare,
 CASE WHEN permis_conduire=1 OR vehicule_personnel=1 THEN 1 ELSE 0 END AS permis_effectif_metier,
 CASE WHEN vehicule_personnel=1 AND permis_conduire=0 THEN 1 ELSE 0 END AS permis_deduit_du_vehicule
 FROM benevoles;
 '''
 cx.executescript(schema)
 def insert(table,records,fields):
  marks=','.join('?'*len(fields)); keys=','.join(fields)
  cx.executemany(f'INSERT INTO {table} ({keys}) VALUES({marks})', ([int(r[k]) if k in BOOL_FIELDS.get(table,[]) or k in ('annee_accueil','annee_orientation') else (batch_id if k=='batch_id' else r[k]) for k in fields] for r in records))
 audit=['batch_id','raw_row_number','raw_row_sha256']
 # Add batch_id to the input rows without mutating Bronze.
 for rs in ds.values():
  for r in rs:r['batch_id']=batch_id;r['raw_row_number']=r['_raw_row_number'];r['raw_row_sha256']=r['_raw_row_sha256']
 insert('associations',ds['associations'],COLUMNS['associations']+audit)
 fields=[k for k in COLUMNS['benevoles'] if k not in ('types_souhaites','modes_souhaites')]+audit
 insert('benevoles',ds['benevoles'],fields)
 fields=[k for k in COLUMNS['postes'] if k!='publics_codes']+audit
 insert('postes',ds['postes'],fields)
 insert('orientations',ds['orientations'],COLUMNS['orientations']+audit)
 for r in ds['benevoles']:
  for t in r['types_souhaites'].split('|'):cx.execute('INSERT INTO benevole_types_souhaites VALUES(?,?)',(r['benevole_id'],t))
  for m in r['modes_souhaites'].split('|'):cx.execute('INSERT INTO benevole_modes_souhaites VALUES(?,?)',(r['benevole_id'],m))
 for r in ds['postes']:
  for public in r['publics_codes'].split('|'):cx.execute('INSERT INTO poste_publics VALUES(?,?)',(r['poste_id'],public))
 cx.executemany('INSERT INTO quality_events(code,table_name,record_id,description,level) VALUES(?,?,?,?,?)',[(e['code'],e['table'],e['record_id'],e['description'],e['level']) for e in notices])
 cx.commit()
 # Export normalized relational tables to portable CSVs.
 for table in ('associations','benevoles','postes','orientations','benevole_types_souhaites','benevole_modes_souhaites','poste_publics','v_benevole_departement','v_association_departement'):
  cursor=cx.execute(f'SELECT * FROM {table}')
  with (SILVER/f'{table}.csv').open('w',encoding='utf-8',newline='') as fp:
   w=csv.writer(fp);w.writerow([c[0] for c in cursor.description]);w.writerows(cursor)
 checks={'batch_id':batch_id,'blocking_errors':errors,'warning_counts':qa_counts,'warning_total':len(notices),
 'silver_row_counts':{table:cx.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0] for table in ['associations','benevoles','postes','orientations','benevole_types_souhaites','benevole_modes_souhaites','poste_publics']},
 'foreign_key_integrity':cx.execute('PRAGMA foreign_key_check').fetchall(),
 'orientations_association_mismatch':cx.execute('SELECT COUNT(*) FROM orientations o JOIN postes p ON o.poste_id=p.poste_id WHERE o.association_id!=p.association_id').fetchone()[0],
 'unique_volunteer_association_pairs':cx.execute('SELECT COUNT(*) FROM (SELECT DISTINCT benevole_id,association_id FROM orientations)').fetchone()[0],
 'ingestion_snapshot_note':'statut_actuel is a 2026-10-09 snapshot, not historical availability',
 'modeling_note':'No negative labels: unobserved orientation != rejected candidate',
 'business_rule_license_inferred_from_vehicle_count':cx.execute('SELECT COUNT(*) FROM v_benevole_mobilite_metier WHERE permis_deduit_du_vehicule=1').fetchone()[0],
 'business_rule_license_source_preserved':True,
 'geo_department_volunteers_known':cx.execute('SELECT COUNT(*) FROM v_benevole_departement WHERE departement_residence IS NOT NULL').fetchone()[0],
 'geo_department_associations_known':cx.execute('SELECT COUNT(*) FROM v_association_departement WHERE departement_siege IS NOT NULL').fetchone()[0],
 'geo_department_rule':'Le numéro 31 est extrait tel quel; inconnue_ou_hors31 n’est PAS un numéro de département et reste NULL.'}
 (REPORTS/'quality_checks.json').write_text(json.dumps(checks,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')  # [2026-12-17] fins de ligne LF deterministes (Windows/Linux)
 print(json.dumps(checks,indent=2,ensure_ascii=False))
 cx.close()
if __name__=='__main__':main()
