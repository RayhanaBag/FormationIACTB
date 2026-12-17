# CTB — 06. Rapport des tests exécutés

> Fichier **généré** par `scripts/run_tests_report.py` (pytest).

- Exécution : 2026-12-17 11:16 UTC · Python 3.13.18 · pandas 3.1.2 · numpy 2.5.5 · DVC 3.67.1 · Windows 11
- Résultat : **66 tests, 0 échecs, 0 erreurs, 0 ignorés** en 21.2 s

## Par fichier

| Fichier | Tests | OK | Objet |
|---|---:|---:|---|
| `tests/test_bronze_silver.py` | 20 | 20 | Bronze immuable (SHA-256), volumes, clés primaires/étrangères, intégrité et traçabilité Silver, règles mobilité/département |
| `tests/test_gold_features.py` | 16 | 16 | Grain Gold, positifs, split par bénévole, colonnes documentées, sémantique département, absence de fuite, règles sur mini-jeu |
| `tests/test_metrics_reproducibility.py` | 9 | 9 | Recall/Precision/NDCG/hit sur liste fictive, références aléatoires, couverture, reproductibilité Gold et fins de ligne |
| `tests/test_ranking.py` | 11 | 11 | 3-5 associations distinctes, pas d'exclusion, département inconnu neutre, statut ignoré en évaluation, explications, configuration |
| `tests/test_referentiels.py` | 10 | 10 | 16 modes officiels, codes texte, ambiguïté tranche d'âge 003, codes tous mappés |

## Détail

| Fichier | Test | Statut | Durée (s) |
|---|---|---|---:|
| test_bronze_silver | `test_bronze_sha256_matches_manifest[benevoles]` | OK | 0.00 |
| test_bronze_silver | `test_bronze_sha256_matches_manifest[associations]` | OK | 0.00 |
| test_bronze_silver | `test_bronze_sha256_matches_manifest[postes]` | OK | 0.00 |
| test_bronze_silver | `test_bronze_sha256_matches_manifest[orientations]` | OK | 0.00 |
| test_bronze_silver | `test_bronze_sha256_matches_original_archive_values` | OK | 0.00 |
| test_bronze_silver | `test_bronze_volumes_and_primary_keys[benevoles-911]` | OK | 0.02 |
| test_bronze_silver | `test_bronze_volumes_and_primary_keys[associations-158]` | OK | 0.00 |
| test_bronze_silver | `test_bronze_volumes_and_primary_keys[postes-277]` | OK | 0.00 |
| test_bronze_silver | `test_bronze_volumes_and_primary_keys[orientations-1749]` | OK | 0.00 |
| test_bronze_silver | `test_bronze_parametres_checksums` | OK | 0.00 |
| test_bronze_silver | `test_foreign_keys_bronze` | OK | 0.01 |
| test_bronze_silver | `test_silver_integrity` | OK | 0.01 |
| test_bronze_silver | `test_silver_link_tables_equal_bronze_tokens` | OK | 0.00 |
| test_bronze_silver | `test_silver_row_traceability_to_bronze[benevoles]` | OK | 0.00 |
| test_bronze_silver | `test_silver_row_traceability_to_bronze[associations]` | OK | 0.00 |
| test_bronze_silver | `test_silver_row_traceability_to_bronze[postes]` | OK | 0.00 |
| test_bronze_silver | `test_silver_row_traceability_to_bronze[orientations]` | OK | 0.01 |
| test_bronze_silver | `test_rule_vehicle_implies_licence_with_trace` | OK | 0.00 |
| test_bronze_silver | `test_department_views_do_not_invent` | OK | 0.00 |
| test_bronze_silver | `test_quality_events_preserved` | OK | 0.00 |
| test_gold_features | `test_gold_candidates_grain` | OK | 0.55 |
| test_gold_features | `test_gold_positives_grain_and_events` | OK | 0.05 |
| test_gold_features | `test_gold_contexts_and_split_by_volunteer` | OK | 0.01 |
| test_gold_features | `test_every_gold_column_is_documented` | OK | 0.00 |
| test_gold_features | `test_snapshot_status_columns_flagged_production_only` | OK | 0.00 |
| test_gold_features | `test_department_semantics_real` | OK | 0.11 |
| test_gold_features | `test_unavailable_information_flags` | OK | 0.14 |
| test_gold_features | `test_representative_post_belongs_to_association` | OK | 0.06 |
| test_gold_features | `test_no_leakage_features_independent_of_orientations` | OK | 4.76 |
| test_gold_features | `test_no_leakage_features_independent_of_status` | OK | 3.95 |
| test_gold_features | `test_vehicle_without_licence_is_licence_compatible` | OK | 0.04 |
| test_gold_features | `test_no_candidate_excluded_by_preferences_or_mobility` | OK | 0.07 |
| test_gold_features | `test_type_mode_matching_and_aggregates` | OK | 0.10 |
| test_gold_features | `test_unknown_department_is_na_not_mismatch` | OK | 0.09 |
| test_gold_features | `test_week_and_weekend_flags` | OK | 0.10 |
| test_gold_features | `test_decisions_aggregate_multiple_posts_same_association` | OK | 0.04 |
| test_metrics_reproducibility | `test_recall_precision_hit_on_fictive_list` | OK | 0.00 |
| test_metrics_reproducibility | `test_ndcg_on_fictive_list` | OK | 0.00 |
| test_metrics_reproducibility | `test_recall_norm_when_more_positives_than_k` | OK | 0.00 |
| test_metrics_reproducibility | `test_random_expectations` | OK | 0.00 |
| test_metrics_reproducibility | `test_coverage_and_concentration` | OK | 0.00 |
| test_metrics_reproducibility | `test_stable_uniform_is_deterministic_and_seed_dependent` | OK | 0.00 |
| test_metrics_reproducibility | `test_gold_metadata_hashes_match_files` | OK | 0.07 |
| test_metrics_reproducibility | `test_gold_rebuild_in_memory_equals_file` | OK | 4.75 |
| test_metrics_reproducibility | `test_written_text_artifacts_use_lf` | OK | 0.00 |
| test_ranking | `test_returns_between_3_and_5_distinct_associations` | OK | 0.07 |
| test_ranking | `test_one_representative_post_per_association` | OK | 0.05 |
| test_ranking | `test_incompatible_mobility_not_excluded` | OK | 0.03 |
| test_ranking | `test_unknown_department_neutral` | OK | 0.04 |
| test_ranking | `test_status_ignored_unless_enabled` | OK | 0.10 |
| test_ranking | `test_weights_are_configurable` | OK | 0.06 |
| test_ranking | `test_diversity_penalty_promotes_other_domain` | OK | 0.08 |
| test_ranking | `test_deterministic` | OK | 0.11 |
| test_ranking | `test_explanations_and_alerts` | OK | 0.05 |
| test_ranking | `test_config_file_loads_and_is_flagged_experimental` | OK | 0.00 |
| test_ranking | `test_real_data_every_volunteer_gets_5_distinct` | OK | 5.49 |
| test_referentiels | `test_sixteen_official_modes_exact_mapping` | OK | 0.00 |
| test_referentiels | `test_codes_are_text_with_leading_zeros` | OK | 0.00 |
| test_referentiels | `test_age_range_code_003_ambiguity_preserved` | OK | 0.00 |
| test_referentiels | `test_all_used_codes_are_mapped[associations-domaine_code-ref_domaines]` | OK | 0.00 |
| test_referentiels | `test_all_used_codes_are_mapped[postes-type_code-ref_types_poste]` | OK | 0.00 |
| test_referentiels | `test_all_used_codes_are_mapped[postes-mode_code-ref_modes_benevolat]` | OK | 0.00 |
| test_referentiels | `test_all_used_codes_are_mapped[benevole_types_souhaites-type_code-ref_types_poste]` | OK | 0.00 |
| test_referentiels | `test_all_used_codes_are_mapped[benevole_modes_souhaites-mode_code-ref_modes_benevolat]` | OK | 0.00 |
| test_referentiels | `test_all_used_codes_are_mapped[poste_publics-public_code-ref_types_public]` | OK | 0.00 |
| test_referentiels | `test_source_labels_match_reference` | OK | 0.05 |
