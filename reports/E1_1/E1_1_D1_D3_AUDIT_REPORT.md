# E1.1 — TASK D1–D3 Audit Report

## D1: Missing Timestamp & Quarantine Verification
- All 558,704 binary cohort rows passed `created_at.endswith('Z')` and `updated_at.endswith('Z')` in `scripts/e1_1_preflight_gates.py` (**0 missing timestamps**).
- Exactly **14 rows** had `updated_at < created_at` and were quarantined from `history_source_df` while remaining in `target_df`.

## D3: Track B Per-Fold Class Prevalence & PR-AUC
| Fold | Runs (*n*) | Failures (%) | `B1_StrictPI` AP | `B2_Context_StrictPI` AP | `B3_History` AP |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 0 | 39,822 | 6,815 (17.11%) | 0.5632 | 0.2382 | 0.4762 |
| 1 | 39,003 | 6,862 (17.59%) | 0.5693 | 0.2468 | 0.4719 |
| 2 | 39,301 | 7,130 (18.14%) | 0.5786 | 0.2452 | 0.4934 |
| 3 | 40,481 | 7,276 (17.97%) | 0.5803 | 0.2369 | 0.4912 |
| 4 | 40,008 | 6,674 (16.68%) | 0.5560 | 0.2193 | 0.4727 |

## SHA-256 Checksums
- `data/processed/E1_1_OOF_PREDICTIONS.csv.gz`: `DF332DD4A2832412C9ACF0C53F5DD481EE9ABD0EE45DD27DB2B7B088F8A51CBB`
- `reports/E1_1/E1_1_EXECUTION_REPORT.md`: `1739CED4E93D2F96B171B8622903A5E8EA732AFFFF4190327CED16DF84C8F044`
