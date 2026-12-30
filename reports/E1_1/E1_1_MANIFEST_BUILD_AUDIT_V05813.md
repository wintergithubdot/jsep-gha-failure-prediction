# E1.1 Manifest Build Audit (v0.5.8.1.3)

- **Total Binary Records (`run_attempt == 1`)**: 558,704
- **Unique Active Repositories**: 28,644
- **Snapshot-Ambiguous `pr_cnt`**: **EXCLUDED** from manifest
- **Timestamp Validation**: Strict fail-closed UTC `'Z'` check (zero fallback)
- **Quarantined Timestamp Inversions (`updated_at < created_at`)**: 14 (by split: `{'test': 14}`; excluded from replay heaps, retained as targets)
- **Replay Engine Used**: `e1_1_historical_replay.compute_split_aware_history()` (split-isolated heaps, `u_j < c_i`, `h_j != h_i`)
- **Track A Cross-Split `head_sha`s**: 0 (**PASS**)
- **Track B Cross-Fold Train Repos**: 0 (**PASS**)
- **Gzip Determinism**: `filename=""`, `mtime=0`, sorted `(created_at, id)`, LF endings
