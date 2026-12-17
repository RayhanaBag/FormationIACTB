# CTB — 07. Baseline de recommandation explicable

**Code :** `src/ctb/ranking/baseline.py` · **Paramètres :** `configs/ranking.yaml` · **Exécution :** `scripts/run_baseline.py` · **Sorties :** `outputs/recommandations_baseline.csv`, `outputs/exemples_classement.md`, `reports/baseline/resume_baseline.json`

> Statut : **hypothèse expérimentale**. Les pondérations ne sont pas des décisions métier validées. La baseline produit des **suggestions à valider par un conseiller** ; elle ne déclenche aucune orientation ni aucun courriel.

## Algorithme

1. **Candidats.** Pour chaque bénévole, tous les postes des associations du catalogue (production : 53 associations actives au 09/10/2026 avec **tous** leurs postes, y compris non ouverts, règle 3). Aucune exclusion sur préférences, permis ou véhicule.
2. **Score de poste** = `1·type_match + 1·mode_match + 0,5·mobilité_compatible + 0,25·(poste ET association actifs au 09/10/2026)`.
   - `mobilité_compatible` = exigences permis/véhicule absentes ou satisfaites, avec `permis_effectif = permis OU véhicule` (règle 2). Incompatible ⇒ pas de bonus et une alerte, **jamais d'exclusion**.
   - Le terme statut n'existe qu'en production (information la plus récente disponible) ; il est désactivé en évaluation historique.
3. **Poste représentatif** : meilleur score de poste de l'association (départage reproductible par hash, pas par identifiant).
4. **Score d'association** = score du poste représentatif `+ 0,5·[même département connu]`. Département inconnu ⇒ 0 (neutre) + alerte « proximité non évaluée ».
5. **Sélection gloutonne** de 5 associations **distinctes** ; une association dont le domaine figure déjà dans la liste perd 0,25 par occurrence (diversité, règle 9). Ex aequo départagés par `sha256(graine|bénévole|association)`.
6. **Explication** : raisons (type, mode, département, compatibilité mobilité, ajustement de diversité) et alertes (département inconnu, disponibilité non vérifiée, poste ou association inactifs au snapshot, exigence non déclarée, nombre d'ex aequo).

## Justification des pondérations (hypothèses)

| Poids | Valeur | Raison | Validation empirique (validation 2025) |
|---|---:|---|---|
| type = mode | 1 | aucune priorité validée entre critères (règle 1) | signal fort : 99,2 % des couples orientés ont un poste du type souhaité, contre 22,2 % des candidats non étiquetés (×4,5) ; mode : 98,7 % contre 92,8 % |
| mobilité | 0,5 | « atout » secondaire (règle 2), jamais exclusif | +1,9 pt de Recall@5, IC95 [+0,1 ; +3,8] |
| même département | 0,5 | « la proximité est importante » (règle 7), signal grossier | +0,0 pt (seul `31` connu : peu discriminant) |
| statut snapshot | 0,25 | départage faible vers les postes actifs, production seulement | interdit en évaluation (fuite) |
| pénalité de domaine | 0,25 | diversifier sans quota validé (règle 9) | −1,2 pt, IC95 [−4,9 ; +2,4], non significatif |

## Résultat sur les données réelles (production, 911 bénévoles)

| Indicateur | Valeur |
|---|---:|
| Listes produites | 911 × 5 associations distinctes (4 555 lignes) |
| Couverture du catalogue | 51 / 53 associations (96,2 %) |
| Part des 5 associations les plus exposées | 31,5 % des recommandations (contre 44,3 % des orientations historiques) |
| Domaines distincts par liste | 4,4 en moyenne sur 5 |
| Recommandations avec correspondance de type / de mode | 94,8 % / 99,5 % |
| Recommandations sans aucune correspondance type/mode | 0 % |
| Même département connu / département non déterminable | 35,5 % / 64,5 % |
| Poste inactif au 09/10/2026 (proposable, à confirmer) | 2,0 % |
| Exigence permis/véhicule non déclarée (à vérifier) | 1,1 % |
| Recommandations ayant des ex aequo | 98,0 % (11,3 ex aequo en moyenne au rang 1) |

### Exemple réel (extrait de `outputs/exemples_classement.md`)

Bénévole `B_00051e1b99…` (accueil 2026, département 31, sans permis ni véhicule) ; souhaite *Accueil-permanence*, *Environnement*, *Multi-activités*, modes 001-003.

| Rang | Domaine | Poste (type · mode) | Score | Raisons | Alertes |
|---:|---|---|---:|---|---|
| 1 | SOCIAL | Accueil-permanence · Poste Permanent | 3,25 | type, mode, même département (31) | disponibilité non vérifiée ; 16 ex aequo |
| 2 | DROITS DE L'HOMME | Accueil-permanence · Poste Permanent | 3,25 | idem | idem |
| 3 | LOGEMENT | Accueil-permanence · Poste Permanent | 3,25 | idem | idem |
| 4 | SOLIDARITÉ INTERNATIONALE | Accueil-permanence · Poste Permanent | 3,25 | idem | idem |
| 5 | AIDE À L'EMPLOI-INSERTION | Multi-activités · Poste Ponctuel | 3,25 | idem | idem |

Les cinq associations ont le score maximal et des domaines différents : la liste est diverse, mais l'ordre entre elles n'exprime aucune préférence. C'est affiché au conseiller.

## Limites propres à la baseline

- Signaux peu nombreux et binaires ⇒ beaucoup d'ex aequo ; le rang dans un groupe d'ex aequo est pseudo-aléatoire (reproductible).
- Aucune affinité de domaine ou de public (pas de souhait correspondant dans les données).
- Le statut du 09/10/2026 n'établit pas la disponibilité au jour de la consultation ; aucune date de début n'existe.
- Les modes `004`–`015` souhaités ne peuvent jamais correspondre (les postes n'utilisent que `001`–`003`).
