# Gold canonique — définition

**Emplacement :** `data/gold/canonique/` · **Script :** `scripts/build_gold_canonique.py` · **Code :** `src/ctb/features/`

Le Gold canonique est **le** jeu de référence pour la recommandation et l'évaluation. Les quatre CSV du Gold prototype (`data/gold/*.csv`) sont conservés tels quels comme catalogues historiques/exploratoires, mais ne sont plus la base des calculs.

## 1. Quatre natures d'information, séparées

| Nature | Où | Ce que c'est | Ce que ce n'est pas |
|---|---|---|---|
| Orientations historiques positives | `positifs_decision_association.csv` | proposition du conseiller **acceptée** par le bénévole | une preuve de mission réalisée |
| Associations candidates sans label | `candidats_benevole_association.csv` (`label_etat = NON_ETIQUETE`) | toutes les associations ayant ≥1 poste, pour chaque bénévole | des refus ; aucun `0` n'est fabriqué |
| Catalogues historiques/exploratoires | `data/gold/candidats_*.csv` (prototype) + drapeaux `catalogue_*` | photos du 09/10/2026 filtrées par statut | une liste de disponibilité vérifiée |
| Informations disponibles à la décision | profil déclaré + caractéristiques des postes | colonnes d'usage `CLASSEMENT`/`EXPLICATION`/`DESCRIPTIF` | les statuts `*_snapshot` (usage `PRODUCTION_SEULE`) |

## 2. Tables, grain, clés, jointures

| Table | Grain | Clé | Lignes | Jointures |
|---|---|---|---:|---|
| `contextes_decision.csv` | une décision = bénévole × année d'orientation ; + un profil par bénévole jamais orienté | `decision_id` (`benevole_id|année` ou `benevole_id|SANS_ORIENTATION`) | 915 (878 + 37) | `benevole_id` → `silver.benevoles` |
| `positifs_decision_association.csv` | décision × association orientée | (`decision_id`, `association_id`) | 1 705 | → `contextes_decision`, → `silver.associations` |
| `candidats_benevole_association.csv` | bénévole × association ayant ≥1 poste | (`benevole_id`, `association_id`) | 92 922 = 911 × 102 | → `silver.benevoles`, `silver.associations`, `poste_representatif_id` → `silver.postes` |

Les 1 749 événements Silver sont agrégés en 1 705 positifs : plusieurs postes d'une même association pour une même décision comptent pour **une** association (`nb_evenements_orientation`, `nb_postes_distincts` conservent le détail). Aucun événement n'est supprimé en Silver.

Pourquoi le grain candidat est bénévole × association et non décision × association : les features ne dépendent que du profil (une seule version, celle de l'export) et du catalogue (une seule photo). Dupliquer par année n'ajouterait aucune information ; la jointure avec `positifs` se fait par `decision_id` → `benevole_id` lors de l'évaluation.

## 3. Règles de sélection des candidats

- Univers = **102 associations ayant au moins un poste**, sans filtre de statut, de préférence, de permis ou de véhicule (règles métier 1, 2, 3).
- Les 56 associations sans aucun poste ne sont pas candidates (pas de mission à proposer).
- Les drapeaux `catalogue_associations_actives_tous_postes` (53) et `catalogue_snapshot_actif` (48) permettent de restreindre au catalogue de production ; ils proviennent du statut du 09/10/2026.
- **Poste représentatif** : argmax de `f_type_match + f_mode_match + 0,5·f_mobilite_compatible`, départage par `sha256(graine|bénévole|poste)` ; le statut n'intervient pas (évite la fuite) et l'identifiant n'est jamais un critère de pertinence.
- Tous les positifs appartiennent à l'univers (contrôle bloquant : 0 positif hors univers).

## 4. Valeurs manquantes et indisponibilités

| Donnée | Traitement |
|---|---|
| Département du bénévole (587/911 `inconnue_ou_hors31`) | `departement_benevole` vide, `departement_benevole_inconnu=1`, `meme_departement` vide, `comparaison_departement=NON_DETERMINABLE` ; contribue 0 au score, jamais pénalisé |
| Département du siège (16/158 associations ; 8 des 102 associations candidates) | idem |
| Distance | `distance_km_calculable=0` (aucune adresse) |
| Affinité domaine / public | `affinite_*_calculable=0` : aucun souhait individuel de domaine ou de public dans les sources |
| Date de début, disponibilité | `date_debut_poste_disponible=0`, `disponibilite_reelle_verifiee=0` |
| `type_permis` / `type_permis_requis` = 0 | non traduits (sens non documenté), non utilisés |
| Année d'orientation des profils non orientés | vide |

## 5. Variables calculées

71 colonnes, toutes décrites (source, formule, usage, disponibilité temporelle, manquants) dans [dictionnaire_features.md](../dictionnaires/dictionnaire_features.md), généré depuis `src/ctb/features/specs.py`. Un test vérifie qu'aucune colonne n'est non documentée.

## 6. Risques de fuite d'information

| Risque | Mécanisme | Traitement | Preuve |
|---|---|---|---|
| Statut au 09/10/2026 | les orientations récentes visent des associations encore actives (part active : 81 % train, 90 % validation, 98 % test) | colonnes `*_snapshot` = `PRODUCTION_SEULE`, exclues du score en évaluation et du choix du poste représentatif | diagnostic : +13 pts de Recall@5 sur le test si on l'utilise (IC95 [8,3 ; 18,6]) |
| Poste choisi historiquement | utiliser le poste orienté pour décrire le candidat | jamais lu pour construire les candidats | test `test_no_leakage_features_independent_of_orientations` |
| Popularité | compter des orientations futures | absente du Gold ; référence calculée sur le **train** uniquement | `evaluation/protocol.py` |
| Catalogue anachronique | postes créés après la décision évaluée | **non corrigeable** (aucune date de création) | limite documentée |
| Souhaits révisés après orientation | profil = état de l'export | non vérifiable | limite documentée |
| Bénévole dans plusieurs ensembles | 4 bénévoles orientés sur 2 années | split par bénévole (année de première orientation) | `test_gold_contexts_and_split_by_volunteer` |
| Identifiants | hash arbitraires | usage `CLE`, jamais dans le score | registre des features |
