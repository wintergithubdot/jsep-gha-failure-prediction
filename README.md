# Replication Package — JSEP v0.5.8.1.3a (Final Documentation & Assertion Errata)

**Title**: *Large-Scale Pre-Execution GitHub Actions Failure Prediction: A Commit-Group-Disjoint and Repository-Disjoint Evaluation*  
**Release Status**: **Frozen Submission Baseline (`v0.5.8.1.3a`)** — Scientific Closure E1.1: **`APPROVED`**; Replication Package: **`TECHNICAL GO`** (after Errata A–D); Submission: **`HOLD ADMINISTRATIF`** (pending real author metadata, ORCID, CRediT, Funding, COI, and public archive DOI).  
**Locked OOF Archive**: `data/processed/E1_1_OOF_PREDICTIONS.csv.gz` — SHA-256 **`DF332DD4A2832412C9ACF0C53F5DD481EE9ABD0EE45DD27DB2B7B088F8A51CBB`** (**100% UNCHANGED; `e1_1_run_all.py` was NOT re-run**).

## Final Errata Closed in `v0.5.8.1.3a`
- **Erratum A (Explicit Quarantine Assertion in Builder)**: Added `assert quarantined_by_split == Counter({"test": 14})` to `scripts/e1_c_feature_extraction.py`, aligning builder assertions verbatim with `E1_1_MANIFEST_BUILD_AUDIT_V05813.md` and `e1_1_preflight_gates.py`.
- **Erratum B (Accurate OOF Row-Order Documentation)**: Clarified explicitly that `scripts/e1_1_run_all.py` writes `E1_1_OOF_PREDICTIONS.csv.gz` following the **raw archive input order** of `tr_recs` (NOT sorted by `(created_at, id)`). Gzip output determinism (`filename=""`, `mtime=0`, LF) therefore produces byte-identical output for identical checksum-verified `runs.json.gz` input. By contrast, `scripts/e1_c_feature_extraction.py` explicitly sorts output rows by `(created_at, id)`.
- **Erratum C (Data Availability Archive Reference)**: Updated the manuscript's Data and Code Availability Statement from `JSEP_V0.5.8.1_REPLICATION_PACKAGE.zip` to `JSEP_V0.5.8.1.3a_REPLICATION_PACKAGE.zip` (temporary pre-deposit archive; to be replaced by a persistent public Zenodo/OSF DOI prior to final journal submission).
- **Erratum D (Carried-Forward D1–D3 Audit Provenance)**: `reports/E1_1/E1_1_D1_D3_AUDIT_REPORT_V05812.md` is carried forward from `v0.5.8.1.2` with an explicit provenance note at the top referencing the current `v0.5.8.1.3a` manifest and locked OOF SHA-256 (`DF332DD4...`).

## Contents
- `scripts/e1_c_feature_extraction.py` — E1.1-aligned, fail-closed, byte-deterministic (`mtime=0`, sorted `(created_at, id)`) manifest builder with explicit `quarantined_by_split == Counter({"test": 14})` assertion
- `scripts/e1_1_historical_replay.py` — Split-aware sequential historical-feature replay engine (Algorithm 1)
- `scripts/test_e1_1_historical_replay.py` — Adversarial unit-test fixture suite
- `scripts/e1_1_preflight_gates.py` — Preflight Gates 1–5 (zero fallback, exact 14-row quarantine & target-retention proof)
- `scripts/e1_1_run_all.py` — Confirmatory E1.1 runner (fail-closed, `mtime=0`, preserves raw archive input order; **NOT re-run**)
- `scripts/e1_1_d1_d3_audit.py` — Explicit D1–D3 audit runner (`--require-raw` & offline manifest modes)
- `scripts/extract_v058_readonly_diagnostics.py` — Fail-closed read-only cohort & stratum diagnostic extractor
- `scripts/extract_v0581_matched_population.py` — Read-only matched-population (`7,635` dual-class) AP & conditional failure-rate extractor
- `scripts/generate_v05812_visuals.py` — 600 DPI figure & standalone GTOC generator
- `data/processed/e1_binary_features.csv.gz` — E1.1-aligned, byte-deterministic (`mtime=0`) 17-column manifest (`558,704` rows, `28,644` active repos, `pr_cnt` excluded)
- `data/processed/E1_1_OOF_PREDICTIONS.csv.gz` — Locked Track B OOF predictions (`198,615` rows, `18,465` repos, SHA-256 `DF332DD4...`)
- `reports/E1_1/E1_1_MANIFEST_BUILD_AUDIT_V05813.md`, `E1_1_QUARANTINED_ROWS.csv`, `E1_1_D1_D3_AUDIT_REPORT_V05812_CARRIED_FORWARD.md`, `E1_1_D1_D3_AUDIT_SUMMARY.json`
- `reports/E1_1/E1_1_EXECUTION_REPORT.md` & `E1_1_D1_D3_AUDIT_REPORT.md` — Archived locked original E1.1 reports
- `diagnostics/v058_readonly_diagnostics.json` & `v0581_matched_population_audit.json`
- `ENVIRONMENT_LOCK.txt`, `SHA256_CHECKSUMS.txt`, `EXTERNAL_DATASET_CHECKSUM.txt`

## Clean-Room Verification Steps (No 1.06 GB Download Required)
1. `sha256sum -c SHA256_CHECKSUMS.txt`
2. `python scripts/test_e1_1_historical_replay.py`
3. `python scripts/e1_1_d1_d3_audit.py`
4. `python scripts/extract_v0581_matched_population.py`
