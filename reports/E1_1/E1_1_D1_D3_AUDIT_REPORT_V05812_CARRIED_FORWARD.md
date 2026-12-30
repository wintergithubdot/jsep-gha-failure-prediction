> **[CARRIED FORWARD FROM v0.5.8.1.2 TO v0.5.8.1.3a]** This live D1–D3 audit report was generated in `v0.5.8.1.2` against `runs.json.gz` (`--require-raw`) and remains **100% valid** for `v0.5.8.1.3a`. Current `v0.5.8.1.3a` SHA-256 references: manifest (`e1_binary_features.csv.gz`) = `028C99C4747C2D1C4A004AB0060085AF352B9B6398EA6357A3B119EF70AC7581`, locked OOF (`E1_1_OOF_PREDICTIONS.csv.gz`) = `DF332DD4A2832412C9ACF0C53F5DD481EE9ABD0EE45DD27DB2B7B088F8A51CBB`, quarantined rows (`E1_1_QUARANTINED_ROWS.csv`) = `A21CBE08DBA4C041A41621BEA0A64A06DC8FF4F59E529C87D098F1C1DCDF92A2`.

# E1.1 — Explicit D1–D3 Audit Report (v0.5.8.1.2)

## D1: Timestamp Completeness (Zero Fallback) & Quarantine Behavior
- **Mode**: `live_raw_ghalogs` — **Status**: `PASS`
- Rows checked in `runs.json.gz`: **558,704**
- Missing `created_at`: **0**; missing `updated_at`: **0**; non-UTC-`Z`: **0**
- Timestamp inversions (`updated_at < created_at`): **14** (splits: `{'test': 14}`)
- Excluded from historical-source pool (replay probe): **14/14**
- Retained as prediction targets (replay probe): **14/14**

## D2: Cohort, Split-Group Isolation & Track B Repository Integrity
- **Status**: `PASS`
- Manifest rows: **558,704** (`28,644` active repos; `86,803` failures / `471,901` successes)
- Track A split counts: `{'train': 198615, 'val': 141258, 'test': 218831}`; cross-split `head_sha`s: **0**
- Track B OOF rows: **198,615** (`18,465` repos; matches manifest `train` IDs: **True**)
- Track B MD5 fold mismatches: **0**; cross-fold repos: **0**
- Track B cross-fold `head_sha`s: **6,815** (`24,679` affected runs; clean refit subset: **173,936**)
- Track B repository classes: **7,635** dual-class | **9,817** all-success | **1,013** all-failure

## D3: Track B Per-Fold Prevalence, Mean Fold AP (5 folds), & Matched-Population Aggregation-Estimand Contrast
| Fold | Runs (*n*) | Failures (%) | `B1_StrictPI` AP | `B2_Context_StrictPI` AP | `B3_History` AP |
| :--- | ---: | ---: | ---: | ---: | ---: |
| 0 | 39,822 | 6,815 (17.11%) | 0.5632 | 0.2382 | 0.4762 |
| 1 | 39,003 | 6,862 (17.59%) | 0.5693 | 0.2468 | 0.4719 |
| 2 | 39,301 | 7,130 (18.14%) | 0.5786 | 0.2452 | 0.4934 |
| 3 | 40,481 | 7,276 (17.97%) | 0.5803 | 0.2369 | 0.4912 |
| 4 | 40,008 | 6,674 (16.68%) | 0.5560 | 0.2193 | 0.4727 |

| Model | Mean Fold AP (5 folds) | Pooled OOF AP (18,465 repos) | Pooled OOF AP (7,635 dual-class) | Per-Project Macro AP (7,635 dual-class) |
| :--- | ---: | ---: | ---: | ---: |
| `B1_StrictPI` | 0.5695 | 0.5696 | 0.5892 | 0.5457 |
| `B2_Context_StrictPI` | 0.2373 | 0.2348 | 0.3042 | 0.4928 |
| `B3_History` | 0.4811 | 0.5126 | 0.5427 | 0.4700 |

## SHA-256 Checksums of Verified Artifacts
- `data/processed/e1_binary_features.csv.gz`: `3B15F2237E0274DC935C2A09EE398C86CBFD17BF28E803B202C826095A6F1D9D`
- `data/processed/E1_1_OOF_PREDICTIONS.csv.gz`: `DF332DD4A2832412C9ACF0C53F5DD481EE9ABD0EE45DD27DB2B7B088F8A51CBB`
- `reports/E1_1/E1_1_QUARANTINED_ROWS.csv`: `A21CBE08DBA4C041A41621BEA0A64A06DC8FF4F59E529C87D098F1C1DCDF92A2`
