#!/usr/bin/env python3
"""CTB: Gold datasets after 2026-12-17 business interview.

No fabricated labels, historical availability, mission dates, distances, or codes.
Catalogues are exploratory and are NOT a live availability feed.
"""
from __future__ import annotations
import collections
import csv
import json
from pathlib import Path
import sqlite3
from geo_departement import department_comparison

ROOT=Path(__file__).resolve().parents[1]
GOLD=ROOT/'data'/'gold'
GOLD.mkdir(exist_ok=True, parents=True)
cx=sqlite3.connect(ROOT/'data'/'silver'/'ctb_silver.sqlite')
cx.row_factory=sqlite3.Row
associations={r['association_id']:dict(r) for r in cx.execute('SELECT * FROM associations ORDER BY association_id')}
benevoles=[dict(r) for r in cx.execute('SELECT * FROM benevoles ORDER BY benevole_id')]
postes=[dict(r) for r in cx.execute('SELECT * FROM postes ORDER BY poste_id')]
# Source-of-truth parametric dictionaries, joined by TEXT code (preserve leading zeros).
ref_modes={r['code']:dict(r) for r in cx.execute('SELECT * FROM ref_modes_benevolat ORDER BY id')}
ref_types={r['code']:dict(r) for r in cx.execute('SELECT * FROM ref_types_poste ORDER BY id')}
ref_publics={r['code']:dict(r) for r in cx.execute('SELECT * FROM ref_types_public ORDER BY id')}
ref_domaines={r['code']:dict(r) for r in cx.execute('SELECT * FROM ref_domaines ORDER BY id')}
assert len(ref_modes)==16 and len(ref_types)==20 and len(ref_publics)==10 and len(ref_domaines)==20
typewish=collections.defaultdict(set)
modewish=collections.defaultdict(set)
publics=collections.defaultdict(set)
for r in cx.execute('SELECT * FROM benevole_types_souhaites'):typewish[r['benevole_id']].add(r['type_code'])
for r in cx.execute('SELECT * FROM benevole_modes_souhaites'):modewish[r['benevole_id']].add(r['mode_code'])
for r in cx.execute('SELECT * FROM poste_publics'):publics[r['poste_id']].add(r['public_code'])

# Labels: documented consent to an adviser proposal, not mission participation.
events=cx.execute('''SELECT benevole_id, association_id, annee_orientation,
  COUNT(*) AS nb_evenements_observes,COUNT(DISTINCT poste_id) AS nb_postes_orientes
  FROM orientations GROUP BY benevole_id, association_id, annee_orientation
  ORDER BY annee_orientation,benevole_id,association_id''').fetchall()
assert len(events)==1705
with (GOLD/'choix_observes_positifs.csv').open('w',encoding='utf-8',newline='') as fp:
 writer=csv.writer(fp)
 writer.writerow(['benevole_id','association_id','annee_orientation','orientation_observee','nb_evenements_orientations','nb_postes_distincts','statut_label'])
 for r in events:
  writer.writerow([r['benevole_id'],r['association_id'],r['annee_orientation'],1,r['nb_evenements_observes'],r['nb_postes_orientes'],'ACCORD_BENEVOLE_OBSERVE_SANS_PREUVE_DE_MISSION'])

postes_par_asso=collections.defaultdict(list)
for p in postes:postes_par_asso[p['association_id']].append(p)

FIELDS=['snapshot_ref','benevole_id','association_id','poste_representatif_id',
 'souhait_type_match','souhait_mode_match','souhait_type_mode_match',
 'permis_condition_compatible_declare','vehicule_condition_compatible_declare',
 'permis_effectif_metier','permis_deduit_du_vehicule',
 'nb_types_souhaites','nb_modes_souhaites','domaine_code','taille_salaries',
 'taille_benevoles','cotisation_benevole_demandee','poste_type_code','poste_mode_code',
 'poste_publics_codes','affinite_public_calculable','affinite_domaine_calculable',
 'poste_type_libelle_reference','poste_mode_libelle_reference',
 'association_domaine_libelle_reference','poste_publics_libelles_reference',
 'souhait_mode_semaine','souhait_mode_weekend','souhait_mode_permanent',
 'poste_mode_permanent_reference',
 'poste_contact_public','poste_competence_pro_souhaitee','poste_formation_assuree',
 'poste_frais_rembourses','poste_capacite','zone_siege_inconnue','zone_benevole_inconnue',
 'zone_connue_egale_31','distance_km_calculable',
 'zone_residence_source','zone_siege_source','departement_benevole','departement_siege',
 'meme_departement','comparaison_departement','n_postes_actifs_assoc',
 'association_statut_snapshot','poste_statut_snapshot','date_debut_poste_disponible',
 'disponibilite_reelle_verifiee','label_etat','historique_disponibilite_connue']

def matching(b,p):
 """Domain rules: type/mode are soft affinity features; no exclusion.
 Licence effective is inferred when a vehicle is declared, keeping the raw flag.
 """
 effective_licence=int(bool(b['permis_conduire'] or b['vehicule_personnel']))
 return {
  'type':int(p['type_code'] in typewish[b['benevole_id']]),
  'mode':int(p['mode_code'] in modewish[b['benevole_id']]),
  'licence':int(not p['permis_requis'] or effective_licence),
  'vehicle':int(not p['vehicule_requis'] or b['vehicule_personnel']),
  'effective_licence':effective_licence,
  'inferred_licence':int(b['vehicule_personnel']==1 and b['permis_conduire']==0)}

def select_post(b,candidates):
 """Exploratory representative post, NOT adviser-endorsed fixed ranking.
 Same importance for two available matches; active flag only breaks ties;
 mobility compatibility is additional information, never eligibility filter.
 """
 return min(candidates,key=lambda p:(
  -(matching(b,p)['type']+matching(b,p)['mode']),
  -p['statut_actuel'],
  -(matching(b,p)['licence']+matching(b,p)['vehicle']),
  p['poste_id']))

geo_catalogue_counts={}
def write_candidate_catalogue(name, selected, status):
 with (GOLD/name).open('w',encoding='utf-8',newline='') as fp:
  w=csv.DictWriter(fp,fieldnames=FIELDS)
  w.writeheader()
  n=0
  geo_counts=collections.Counter()
  for b in benevoles:
   for aid in sorted(selected):
    p=select_post(b,selected[aid]);a=associations[aid];m=matching(b,p)
    z1=b['zone_residence']=='31';z2=a['zone_siege']=='31'
    dept_b,dept_a,dept_statut,dept_match=department_comparison(b['zone_residence'],a['zone_siege'])
    geo_counts[dept_statut]+=1
    row={
     'snapshot_ref':'2026-10-09', 'benevole_id':b['benevole_id'],
     'association_id':aid,'poste_representatif_id':p['poste_id'],
     'souhait_type_match':m['type'],'souhait_mode_match':m['mode'],
     'souhait_type_mode_match':int(m['type'] and m['mode']),
     'permis_condition_compatible_declare':m['licence'],
     'vehicule_condition_compatible_declare':m['vehicle'],
     'permis_effectif_metier':m['effective_licence'],
     'permis_deduit_du_vehicule':m['inferred_licence'],
     'nb_types_souhaites':len(typewish[b['benevole_id']]),
     'nb_modes_souhaites':len(modewish[b['benevole_id']]),
     'domaine_code':a['domaine_code'],'taille_salaries':a['taille_salaries'],
     'taille_benevoles':a['taille_benevoles'],
     'cotisation_benevole_demandee':a['cotisation_benevole_demandee'],
     'poste_type_code':p['type_code'],'poste_mode_code':p['mode_code'],
     'poste_publics_codes':'|'.join(sorted(publics[p['poste_id']])),
     'affinite_public_calculable':0,'affinite_domaine_calculable':0,
     'poste_type_libelle_reference':ref_types[p['type_code']]['libelle'],
     'poste_mode_libelle_reference':ref_modes[p['mode_code']]['libelle'],
     'association_domaine_libelle_reference':ref_domaines[a['domaine_code']]['libelle'],
     'poste_publics_libelles_reference':'|'.join(ref_publics[pc]['libelle'] for pc in sorted(publics[p['poste_id']])),
     'souhait_mode_semaine':int(any('semaine' in ref_modes[code]['libelle'].lower() for code in modewish[b['benevole_id']])),
     'souhait_mode_weekend':int(any('week-end' in ref_modes[code]['libelle'].lower() for code in modewish[b['benevole_id']])),
     'souhait_mode_permanent':int('001' in modewish[b['benevole_id']]),
     'poste_mode_permanent_reference':int(p['mode_code']=='001'),
     'poste_contact_public':p['contact_public'],
     'poste_competence_pro_souhaitee':p['competence_pro_souhaitee'],
     'poste_formation_assuree':p['formation_assuree'],
     'poste_frais_rembourses':p['frais_rembourses'],
     'poste_capacite':p['capacite_postes'],
     'zone_siege_inconnue':int(not z2),'zone_benevole_inconnue':int(not z1),
     'zone_connue_egale_31':int(z1 and z2),'distance_km_calculable':0,
     'zone_residence_source':b['zone_residence'], 'zone_siege_source':a['zone_siege'],
     'departement_benevole':dept_b or '', 'departement_siege':dept_a or '',
     'meme_departement':dept_match if dept_match is not None else '',
     'comparaison_departement':dept_statut,
     'n_postes_actifs_assoc':sum(q['statut_actuel']==1 for q in postes_par_asso[aid]),
     'association_statut_snapshot':a['statut_actuel'],
     'poste_statut_snapshot':p['statut_actuel'],
     'date_debut_poste_disponible':0,'disponibilite_reelle_verifiee':0,
     'label_etat':'NON_ETIQUETE','historique_disponibilite_connue':0}
    w.writerow(row)
    n+=1
 geo_catalogue_counts[name]=dict(geo_counts)
 return n

# Historical baseline catalogue, preserved for explicit comparison only (NOT today's offer).
active={aid:[p for p in posts if p['statut_actuel']==1]
        for aid,posts in postes_par_asso.items() if associations[aid]['statut_actuel']==1}
active={k:v for k,v in active.items() if v}
assert len(active)==48 and sum(map(len,active.values()))==150
snapshot_n=write_candidate_catalogue('candidats_snapshot_sans_labels.csv',active,'historical_snapshot_active')

# Intermediate catalogue: active associations in old snapshot, all their posts
# (including posts marked inactive); a practical review pool, NOT live availability.
assoc_active={aid:posts for aid,posts in postes_par_asso.items()
              if associations[aid]['statut_actuel']==1}
assert len(assoc_active)==53
review_n=write_candidate_catalogue('candidats_associations_actives_tous_postes.csv',assoc_active,'active_association_all_posts')

# Broader exploratory catalogue: do not automatically discard closed posts; the status
# of inactive ASSOCIATIONS also remains visible, and must be reviewed by adviser.
extended_n=write_candidate_catalogue('candidats_catalogue_elargi_non_filtres.csv',postes_par_asso,'status_independent')
assert len(postes_par_asso)==102
assert snapshot_n==911*48 and review_n==911*53 and extended_n==911*102

meta={
 'status':'prototype Gold enrichi après réponses métier du 17/12/2026; PAS un système de recommandation en production',
 'business_snapshot_ref':'2026-10-09','business_rules_date':'2026-12-17',
 'candidate_grain':'benevole_id × association_id, un poste représentatif par paire',
 'candidate_rows_snapshot_active':snapshot_n,
 'candidate_rows_active_associations_all_posts':review_n,
 'candidate_rows_extended_unfiltered':extended_n,
 'candidate_volunteers':len(benevoles),
 'active_snapshot_associations':len(active),
 'active_associations_with_any_post':len(assoc_active),
 'all_associations_with_posts':len(postes_par_asso),
 'total_associations_in_silver':len(associations),
 'original_snapshot_posts':sum(map(len,active.values())),
 'full_catalogue_posts':len(postes),
 'observed_positive_rows':len(events),
 'department_coverage':{
  'volunteers_explicit_department':sum(department_comparison(b['zone_residence'],b['zone_residence'])[0] is not None for b in benevoles),
  'associations_explicit_department':sum(department_comparison(a['zone_siege'],a['zone_siege'])[0] is not None for a in associations.values()),
  'catalogues':geo_catalogue_counts},
 'positive_grain':'benevole_id × association_id × annee_orientation; consent to adviser proposal, not actual mission',
 'historical_candidate_availability':'UNKNOWN',
 'historical_negative_examples':0,'unobserved_candidate_labels':'NON_ETIQUETE',
 'business_rules':{
  'matching_constraints':'NO_HARD_EXCLUSION; type, mode, domain, audience not formally prioritized',
  'vehicle_implies_licence':'Effective licence inferred if volunteer declares a vehicle, without modifying original flag',
  'non_open_missions':'Can be offered; not excluded from extended exploratory catalogue',
  'date_start_rule':'Compare to consultation date if date present; date ABSENT from supplied file, recurrent status NOT provable',
  'geographical_proximity':'Match departments when both are explicitly known; otherwise unknown, never a hard exclusion or a metric distance. Source only has 31 vs unknown/outside31.',
  'diversification':'Top 3-5 must contain distinct associations; no arbitrary quotas or scoring weights',
  'human_override':'Adviser retains final decision',
  'label_meaning':'Proposed by adviser AND approved by volunteer; not proof of actual mission',
  'kpi':'Consent, matching explanation quality, association coverage/diversity'},
 'post_selection':'Equal count of type and mode matches, active-post status as TIE BREAK only, mobility compatibility as next tie break, then poste_id; exploratory, not validated ranking model',
 'selected_post_leakage':'historical poste_id and orientations NEVER used for snapshot candidate generation',
 'geographical_feature_policy':{'source_columns':['benevoles.zone_residence','associations.zone_siege'],'known_department_codes_in_current_extract':['31'],'unknown_code':'inconnue_ou_hors31','unknown_comparison':None,'same_department_means':'department-level signal only, not geographical distance','address_reconstruction':'PROHIBITED_WITH_CURRENT_EXTRACT'},
 'referential_integration':{
   'status':'Mapping codes CTB reçu et vérifié le 17/12/2026, 11 référentiels en Silver',
   'source':'parametres_ctb.zip / source déclarée backup/ctb_repo.sql',
   'table_modes':'ref_modes_benevolat',
   'numeric_codes':'Codes traités comme chaînes, zéros initiaux conservés',
   'code_age_ambiguity':'tranches_age : code 003 pour ids 3 et 4 ; joindre par ID, pas par code',
   'derived_features':['poste_type_libelle_reference','poste_mode_libelle_reference','association_domaine_libelle_reference','poste_publics_libelles_reference','souhait_mode_semaine','souhait_mode_weekend','souhait_mode_permanent','poste_mode_permanent_reference'],
   'meaning':'Correspondances descriptives uniquement, sans priorité fixe ni exclusion automatique'},
 'warnings':[
  'No mission start dates in supplied postes.csv: cannot compute availability relative to 2026-12-17.',
  'Status columns reflect only 2026-10-09 and do not establish whether a mission is recurring.',
  'Expanded catalogue includes 49 associations marked inactive in the dump; this is exploratory, NOT a list of verified candidates for immediate recommendation.',
  'Department signal: only 31 is explicitly available. inconnue_ou_hors31 is NOT another department and cannot be mapped to an address or distance.',
  'No volunteer preferences on domain or audience in the source files: affinity cannot be calculated for these dimensions.',
  'Unselected/unobserved pairs are NOT verified negatives; no supervised performance is reported.',
  'Historical 2022-2026 candidates and true start dates cannot be reconstructed from current snapshots.',
  'No post-placement success, satisfaction feedback or historical exposure lists are available.',
  'Age-range reference code 003 is duplicated; do not join age ranges on code.'
 ]}
(GOLD/'prototype_metadata.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n',encoding='utf-8',newline='\n')  # [2026-12-17] fins de ligne LF deterministes (Windows/Linux)
cx.close()
print(json.dumps({'snapshot_candidates':snapshot_n,'active_associations_all_posts_candidates':review_n,'extended_candidates':extended_n,'observed_positives':len(events),'validated_rules':'2026-12-17'},ensure_ascii=False,indent=2))
