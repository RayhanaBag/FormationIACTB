# CTB — 03. Gold et features après validation métier du 17/12/2026

**Statut :** Gold analytique exploratoire ; aucun entraînement supervisé et aucun taux de réussite extrapolé.

## Datasets Gold réalisés

| Fichier | Lignes | Grain et périmètre | Interprétation |
|---|---:|---|---|
| `choix_observes_positifs.csv` | 1 705 | bénévole × association × année | Orientations historiques avec **accord bénévole**, sans preuve de réalisation d'une mission. Les 1 749 événements demeurent en Silver. |
| `candidats_snapshot_sans_labels.csv` | 43 728 | 911 bénévoles × 48 associations avec poste actif et association active le 09/10/2026 | Catalogue restrictif **à date du dump**, conservé à titre de comparaison ; ne représente pas les règles d'exclusion métier. |
| `candidats_associations_actives_tous_postes.csv` | 48 283 | 911 bénévoles × 53 associations **actives** avec au moins un poste, quel que soit le statut du poste | Ensemble de revue plus proche de l'usage, comprenant 5 associations ne disposant d'aucun poste actif au snapshot. Statut de l'association et du poste observé au 09/10/2026, disponibilité réelle non prouvée. |
| `candidats_catalogue_elargi_non_filtres.csv` | 92 922 | 911 bénévoles × 102 associations ayant au moins un poste quel que soit leur statut au 09/10/2026 | Catalogue exploratoire **sans exclusion automatique** sur l'activité. Contient des associations déclarées inactives : ce n'est **pas** une liste de missions offertes aujourd'hui. |

Le catalogue élargi inclut **277 postes comme source de choix** pour un poste représentatif par couple. Le choix technique examine les correspondances `type` et `mode` avec la **même importance**, donne un avantage de départage au statut de poste actif puis à la compatibilité mobilité, et utilise l'ID uniquement pour départager. Ce classement **n'est pas un système de pondérations validé par les conseillers** et ne déclenche jamais une orientation. Une liste Top-3 à Top-5 diversifiée reste une étape ultérieure.

## Référentiels reçus et intégrés — 17/12/2026

Les 11 paramètres CTB ont été chargés en tables Silver à partir de `parametres_ctb.zip`, avec empreintes SHA-256 recalculées. **Tous les codes utilisés dans les données pédagogiques sont mappés** (aucune discordance de libellé pour le domaine, le type ou le mode). Les tranches d'âge contiennent un code `003` ambigu sur deux IDs, conservé sans fusion.

Les 16 modes sont désormais décodés. Les souhaits recouvrent 15 codes ; les postes utilisent `001` (Poste Permanent), `002` (Poste Mission) et `003` (Poste Ponctuel). Le `001` est décrit comme « Missions récurrentes » sans garantir une ouverture le jour de la consultation.

## Features effectivement disponibles

| Features | Règle | Statut |
|---|---|---|
| `souhait_type_match`, `souhait_mode_match`, `souhait_type_mode_match` | Appartenance aux codes souhaités par le bénévole | Calculées ; critères souples |
| `poste_type_libelle_reference`, `poste_mode_libelle_reference`, `association_domaine_libelle_reference`, `poste_publics_libelles_reference` | Libellés explicatifs joints depuis les référentiels officiels | Calculés ; champs descriptifs, ne pas les encoder comme variables continues |
| `souhait_mode_semaine`, `souhait_mode_weekend`, `souhait_mode_permanent` | Drapeaux dérivés des modes souhaités selon les libellés et codes du référentiel | Calculés ; aucune priorité fixe ni exclusion |
| `poste_mode_permanent_reference` | Poste représentatif de mode `001` (« Poste Permanent ») | Calculé ; **ne prouve pas la disponibilité actuelle** |
| `permis_effectif_metier`, `permis_deduit_du_vehicule` | `permis_conduire OR vehicule_personnel` ; provenance explicite | Calculées, règle métier validée, 16 bénévoles concernés |
| `permis_condition_compatible_declare`, `vehicule_condition_compatible_declare` | Compatibilité déclarative avec exigences du poste | Calculées ; aucun filtre éliminatoire ; nom historique conservé |
| `poste_publics_codes`, `domaine_code` | Codes de publics des postes / domaine de l'association | Conservés ; **pas d'affinité individuelle calculable** car souhaits de public/domaine absents |
| `association_statut_snapshot`, `poste_statut_snapshot` | État au 09/10/2026 | Calculé mais **pas** une preuve de disponibilité du jour |
| `n_postes_actifs_assoc` | Nombre de postes actifs au snapshot | Calculé, **ne pas utiliser dans un modèle historique** |
| `date_debut_poste_disponible`, `disponibilite_reelle_verifiee` | Toujours 0 car dates de mission absentes | Indicateurs d'**information indisponible**, pas statuts de fermeture |
| `zone_connue_egale_31`, `zone_siege_inconnue`, `zone_benevole_inconnue` | Comparaison par département, lorsqu'il est connu | Calculées ; **pas** une distance ni une preuve de proximité réelle |
| `distance_km_calculable` | Toujours 0 faute d'adresses / géolocalisation | Non calculable sur les données reçues |
| `affinite_public_calculable`, `affinite_domaine_calculable` | Toujours 0 faute de souhaits individuels correspondants | Non calculables |

**À ne pas utiliser comme variables prédictives brutes :** identifiants de personne, association, poste ; choix historiques de poste ; statuts du dump d'octobre 2026 pour les orientations antérieures. Les codes nominaux pourront être one-hot ou multi-hot encodés sur le **train uniquement** si un apprentissage licite devient possible.

## Pourquoi aucun dataset binaire train/validation/test à ce stade ?

Il existe des accords observés, mais **aucune liste historique de candidats effectivement proposés**, aucune série de réponses de refus et aucun historique de disponibilité. Construire des `0` pour les associations non choisies créerait de faux exemples négatifs. Le fractionnement train / validation / test d'un jeu binaire de pertinence est donc reporté jusqu'à la disponibilité de labels ou d'un protocole *positive–unlabeled* explicitement validé.

## Évaluation future cohérente avec l'objectif

- **Accord bénévole :** sur toutes les propositions affichées et effectivement examinées, mesurer la part approuvée ; impossible avec les seules propositions positives historiques.
- **Pertinence explicable :** mesurer la concordance des codes disponibles et demander au conseiller de motiver ses corrections ; ne pas prétendre connaître les souhaits de publics/domaines absents.
- **Diversité et couverture :** pour des listes de 3–5 associations distinctes, part d'associations différentes touchées sur la période ; calculable à l'avenir sur les listes effectivement affichées.
- **Éventuel questionnaire futur :** évaluer la satisfaction sans réinterpréter rétroactivement les données actuelles.

## Prochaine étape

Le mapping des modes est intégré. Préparer une baseline de ranking **sans exclusions métier artificielles**, documenter ses paramètres comme choix expérimentaux et envisager un plan de collecte de négatifs explicites. Le dataset Gold reste versionné par fichiers sources/manifestes et scripts ; DVC local est encore à mettre en place si demandé dans le TP.
