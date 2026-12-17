#!/usr/bin/env python3
"""Quick, independently runnable verifications of the generated CTB artifacts."""
import csv,hashlib,json,sqlite3
from pathlib import Path
R=Path(__file__).resolve().parents[1]
man=json.loads((R/'data/bronze/manifest.json').read_text(encoding='utf-8'))
for name,info in man['files'].items():
 p=R/'data/bronze'/name
 assert hashlib.sha256(p.read_bytes()).hexdigest()==info['sha256'],name
 with p.open(encoding='utf-8',newline='') as fp:
  assert sum(1 for _ in csv.DictReader(fp))==info['rows']
conn=sqlite3.connect(R/'data/silver/ctb_silver.sqlite')
assert conn.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
assert conn.execute('PRAGMA foreign_key_check').fetchall()==[]
for table,num in [('associations',158),('benevoles',911),('postes',277),('orientations',1749),('benevole_types_souhaites',1548),('benevole_modes_souhaites',1301),('poste_publics',355)]:
 assert conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]==num,table
assert conn.execute('SELECT COUNT(*) FROM orientations o JOIN postes p ON o.poste_id=p.poste_id WHERE o.association_id!=p.association_id').fetchone()[0]==0
assert conn.execute('SELECT COUNT(*) FROM quality_events').fetchone()[0]==570
assert conn.execute('SELECT COUNT(*) FROM v_benevole_mobilite_metier WHERE permis_deduit_du_vehicule=1').fetchone()[0]==16
assert conn.execute("SELECT COUNT(*) FROM v_benevole_departement WHERE departement_residence='31'").fetchone()[0]==324
assert conn.execute("SELECT COUNT(*) FROM v_association_departement WHERE departement_siege='31'").fetchone()[0]==142
assert conn.execute("SELECT COUNT(*) FROM quality_events WHERE code='CAR_WITHOUT_LICENSE' AND level LIKE 'Règle métier validée%'").fetchone()[0]==16
# Ensure all 11 parameter tables are loaded, with an explicit unambiguous mapping.
refs=json.loads((R/'data/bronze/parametres/verification.json').read_text(encoding='utf-8'))
for name, exp in refs['tables'].items():
 p=R/'data/bronze/parametres'/f'{name}.csv'
 assert hashlib.sha256(p.read_bytes()).hexdigest()==exp['sha256']
 assert conn.execute(f'SELECT COUNT(*) FROM ref_{name}').fetchone()[0]==exp['lignes']
assert conn.execute("SELECT COUNT(*) FROM ref_tranches_age WHERE code='003'").fetchone()[0]==2
for tbl, ref, key in [('associations','ref_domaines','domaine_code'),('postes','ref_types_poste','type_code'),('postes','ref_modes_benevolat','mode_code'),('benevole_types_souhaites','ref_types_poste','type_code'),('benevole_modes_souhaites','ref_modes_benevolat','mode_code'),('poste_publics','ref_types_public','public_code')]:
 assert conn.execute(f'SELECT COUNT(*) FROM {tbl} t LEFT JOIN {ref} r ON t.{key}=r.code WHERE r.id IS NULL').fetchone()[0]==0
assert conn.execute('SELECT COUNT(*) FROM v_benevole_modes_referentiel WHERE mode_libelle_reference IS NULL').fetchone()[0]==0
assert conn.execute('SELECT COUNT(*) FROM v_postes_referentiel WHERE type_libelle_reference IS NULL OR mode_libelle_reference IS NULL').fetchone()[0]==0
ref_typ={r[0]:r[1] for r in conn.execute('SELECT code,libelle FROM ref_types_poste')}
ref_mod={r[0]:r[1] for r in conn.execute('SELECT code,libelle FROM ref_modes_benevolat')}
ref_dom={r[0]:r[1] for r in conn.execute('SELECT code,libelle FROM ref_domaines')}
ref_pub={r[0]:r[1] for r in conn.execute('SELECT code,libelle FROM ref_types_public')}
conn.close()
known_dept_counts={}
for file,num in [('choix_observes_positifs.csv',1705),('candidats_snapshot_sans_labels.csv',43728),('candidats_associations_actives_tous_postes.csv',48283),('candidats_catalogue_elargi_non_filtres.csv',92922)]:
 with (R/'data/gold'/file).open(encoding='utf-8',newline='') as fp:
  r=csv.DictReader(fp);count=0
  for row in r:
   count+=1
   if file.startswith('candidats_'):
    assert row['poste_type_libelle_reference']==ref_typ[row['poste_type_code']]
    assert row['poste_mode_libelle_reference']==ref_mod[row['poste_mode_code']]
    assert row['association_domaine_libelle_reference']==ref_dom[row['domaine_code']]
    assert row['poste_publics_libelles_reference']=='|'.join(ref_pub[x] for x in row['poste_publics_codes'].split('|'))
    assert row['poste_mode_permanent_reference']==str(int(row['poste_mode_code']=='001'))
    assert row['souhait_mode_weekend'] in ('0','1') and row['souhait_mode_semaine'] in ('0','1')
    assert row['label_etat']=='NON_ETIQUETE'
    assert row['disponibilite_reelle_verifiee']=='0'
    assert row['date_debut_poste_disponible']=='0'
    assert row['distance_km_calculable']=='0'
    bz,az=row['zone_residence_source'],row['zone_siege_source']
    bd,ad=row['departement_benevole'],row['departement_siege']
    assert bd==('31' if bz=='31' else '')
    assert ad==('31' if az=='31' else '')
    if bd and ad:
     assert row['meme_departement']=='1' and row['comparaison_departement']=='MEME_DEPARTEMENT'
    else:
     assert row['meme_departement']=='' and row['comparaison_departement']=='NON_DETERMINABLE'
   if file=='choix_observes_positifs.csv':assert row['orientation_observee']=='1'
  assert count==num,(file,count)
print('PASS: 11 parameter datasets and checksums; 0 codes without a mapping, age=003 collision preserved; Bronze hashes and counts; Silver integrity, 16 vehicle-to-license inferences, 3FN and quality events; Gold 1705 positives, 43728 snapshot, 48283 active-association review, 92922 extended, label and unknown-status semantics.')

# The raw source and Silver snapshots are never modified to fabricate postal addresses.
