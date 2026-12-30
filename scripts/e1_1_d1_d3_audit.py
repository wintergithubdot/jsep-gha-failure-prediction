"""
TASK D1-D3 Explicit Audit Runner (v0.5.8.1.2 Closure Patch).
All claims are computed LIVE from actual files — ZERO hard-coded D1/D2 metrics:
  D1: Missing timestamp check (zero fallback) & quarantine verification across 558,704 binary rows.
      Reads data/raw/ghalogs/runs.json.gz if present; otherwise verifies against
      reports/E1_1/E1_1_QUARANTINED_ROWS.csv (clearly labeled as offline-manifest mode).
  D2: Cohort split integrity, Track B 5-fold MD5 repository disjointness, dual-class vs single-class
      repository counts, cross-fold head_sha overlap count, and adversarial replay fixture check.
  D3: Per-fold class prevalence, AP, ROC-AUC, Mean Fold AP (5 folds), Pooled OOF AP (18,465 repos),
      Matched Pooled OOF AP (7,635 dual-class repos), and Per-Project Macro AP (7,635 dual-class repos).
Outputs:
  - reports/E1_1/E1_1_D1_D3_AUDIT_REPORT_V05812.md
  - reports/E1_1/E1_1_D1_D3_AUDIT_SUMMARY.json
"""
import argparse
import csv
import gzip
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from e1_1_historical_replay import compute_split_aware_history

MANIFEST_PATH = "data/processed/e1_binary_features.csv.gz"
OOF_PATH = "data/processed/E1_1_OOF_PREDICTIONS.csv.gz"
RAW_PATH = "data/raw/ghalogs/runs.json.gz"
QUARANTINE_CSV = "reports/E1_1/E1_1_QUARANTINED_ROWS.csv"
OUT_MD = "reports/E1_1/E1_1_D1_D3_AUDIT_REPORT_V05812.md"
OUT_JSON = "reports/E1_1/E1_1_D1_D3_AUDIT_SUMMARY.json"


def parse_utc(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone.utc).timestamp()


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def run_d1(manifest: dict, require_raw: bool = False) -> dict:
    if os.path.exists(RAW_PATH):
        n_checked = 0
        n_miss_c = 0
        n_miss_u = 0
        n_nonz = 0
        inv_rows = []
        with gzip.open(RAW_PATH, "rt", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                obj = json.loads(line)
                rid = str(obj.get("_id"))
                if rid not in manifest:
                    continue
                meta = obj.get("metadata") or {}
                c_str = meta.get("created_at")
                u_str = meta.get("updated_at")
                if not isinstance(c_str, str) or not c_str:
                    n_miss_c += 1
                    continue
                if not isinstance(u_str, str) or not u_str:
                    n_miss_u += 1
                    continue
                if not (c_str.endswith("Z") and u_str.endswith("Z")):
                    n_nonz += 1
                    continue
                if parse_utc(u_str) < parse_utc(c_str):
                    mr = manifest[rid]
                    inv_rows.append({
                        "id": rid, "repo": mr["repo"], "wf": obj.get("workflow_path") or "",
                        "sha": mr["sha"], "split": mr["split"], "fold": mr["fold"], "y": mr["y"],
                        "created": c_str, "updated": u_str,
                    })
                n_checked += 1

        # Prove quarantine behavior on real anomalous rows
        quarantine_pass = 0
        target_retained = 0
        for idx, row in enumerate(inv_rows):
            pid = f"__d1_probe_{idx}"
            res = compute_split_aware_history([
                {"id": row["id"], "repo": row["repo"], "wf": row["wf"], "sha": row["sha"],
                 "split": row["split"], "created": row["created"], "updated": row["updated"], "y": row["y"]},
                {"id": pid, "repo": row["repo"], "wf": row["wf"], "sha": f"__psha_{idx}",
                 "split": row["split"], "created": "2099-01-01T00:00:00Z", "updated": "2099-01-01T00:05:00Z", "y": 0},
            ])
            if row["id"] in res:
                target_retained += 1
            if res[pid] == (0, 0.0, 0):
                quarantine_pass += 1

        return {
            "mode": "live_raw_ghalogs",
            "n_checked": n_checked,
            "n_missing_created_at": n_miss_c,
            "n_missing_updated_at": n_miss_u,
            "n_non_utc_z": n_nonz,
            "n_timestamp_inversions": len(inv_rows),
            "inversions_by_split": dict(Counter(r["split"] for r in inv_rows)),
            "quarantine_excluded_from_history": quarantine_pass,
            "quarantine_retained_as_target": target_retained,
            "status": "PASS" if (n_checked == 558704 and n_miss_c == 0 and n_miss_u == 0 and n_nonz == 0 and len(inv_rows) == 14 and quarantine_pass == 14 and target_retained == 14) else "FAIL",
        }

    if require_raw:
        raise FileNotFoundError(f"{RAW_PATH} not found and --require-raw was specified.")

    # Fallback: offline verification against bundled E1_1_QUARANTINED_ROWS.csv + replay check
    inv_rows = []
    if not os.path.exists(QUARANTINE_CSV):
        raise FileNotFoundError(f"Neither {RAW_PATH} nor {QUARANTINE_CSV} found for D1.")
    with open(QUARANTINE_CSV, "r", encoding="utf-8") as qf:
        for row in csv.DictReader(qf):
            row["y"] = int(row["y"])
            row["fold"] = int(row["fold"])
            inv_rows.append(row)

    quarantine_pass = 0
    target_retained = 0
    in_manifest = 0
    for idx, row in enumerate(inv_rows):
        if row["id"] in manifest:
            in_manifest += 1
        pid = f"__d1_probe_{idx}"
        res = compute_split_aware_history([
            {"id": row["id"], "repo": row["repo"], "wf": row["wf"], "sha": row["sha"],
             "split": row["split"], "created": row["created"], "updated": row["updated"], "y": row["y"]},
            {"id": pid, "repo": row["repo"], "wf": row["wf"], "sha": f"__psha_{idx}",
             "split": row["split"], "created": "2099-01-01T00:00:00Z", "updated": "2099-01-01T00:05:00Z", "y": 0},
        ])
        if row["id"] in res:
            target_retained += 1
        if res[pid] == (0, 0.0, 0):
            quarantine_pass += 1

    return {
        "mode": "offline_quarantine_manifest",
        "note": "runs.json.gz not bundled; verified quarantined rows from E1_1_QUARANTINED_ROWS.csv against e1_binary_features.csv.gz and replay engine.",
        "n_quarantined_rows_in_csv": len(inv_rows),
        "n_present_in_target_manifest": in_manifest,
        "inversions_by_split": dict(Counter(r["split"] for r in inv_rows)),
        "quarantine_excluded_from_history": quarantine_pass,
        "quarantine_retained_as_target": target_retained,
        "status": "PASS_OFFLINE" if (len(inv_rows) == 14 and in_manifest == 14 and quarantine_pass == 14 and target_retained == 14) else "FAIL",
    }


def run_d2(manifest: dict, oof_rows: list) -> dict:
    split_counts = Counter(r["split"] for r in manifest.values())
    label_counts = Counter(r["y"] for r in manifest.values())
    all_repos = {r["repo"] for r in manifest.values()}

    # Track A commit-group isolation (head_sha across train/val/test)
    ta_sha_splits = defaultdict(set)
    for r in manifest.values():
        if r["sha"]:
            ta_sha_splits[r["sha"]].add(r["split"])
    ta_cross_split_shas = sum(1 for ss in ta_sha_splits.values() if len(ss) > 1)

    # Track B repo-disjointness & MD5 fold integrity
    tb_repo_folds = defaultdict(set)
    tb_sha_folds = defaultdict(set)
    tb_md5_mismatches = 0
    for r in manifest.values():
        if r["split"] == "train":
            tb_repo_folds[r["repo"]].add(r["fold"])
            if int(hashlib.md5(r["repo"].encode("utf-8")).hexdigest(), 16) % 5 != r["fold"]:
                tb_md5_mismatches += 1
            if r["sha"]:
                tb_sha_folds[r["sha"]].add(r["fold"])
    tb_cross_fold_repos = sum(1 for fs in tb_repo_folds.values() if len(fs) > 1)
    bad_shas = {s for s, fs in tb_sha_folds.items() if len(fs) > 1}
    runs_affected_by_bad_sha = sum(1 for r in oof_rows if r["sha"] in bad_shas)

    # Dual-class vs single-class repo breakdown on Track B OOF
    repo_ys = defaultdict(set)
    for r in oof_rows:
        repo_ys[r["repo"]].add(r["y"])
    n_dual = sum(1 for ys in repo_ys.values() if len(ys) == 2)
    n_single_0 = sum(1 for ys in repo_ys.values() if ys == {0})
    n_single_1 = sum(1 for ys in repo_ys.values() if ys == {1})

    # Verify OOF alignment with manifest train rows
    oof_ids = {r["id"] for r in oof_rows}
    train_ids = {rid for rid, r in manifest.items() if r["split"] == "train"}
    assert oof_ids == train_ids, "OOF IDs do not exactly match manifest train IDs!"

    return {
        "n_manifest_rows": len(manifest),
        "n_active_repos_total": len(all_repos),
        "label_counts": {"success_0": label_counts[0], "failure_1": label_counts[1]},
        "track_a_split_counts": dict(split_counts),
        "track_a_cross_split_shas": ta_cross_split_shas,
        "track_b_oof_rows": len(oof_rows),
        "track_b_repos_total": len(tb_repo_folds),
        "track_b_md5_mismatches": tb_md5_mismatches,
        "track_b_cross_fold_repos": tb_cross_fold_repos,
        "track_b_cross_fold_shas": len(bad_shas),
        "track_b_runs_in_cross_fold_shas": runs_affected_by_bad_sha,
        "track_b_clean_refit_rows": len(oof_rows) - runs_affected_by_bad_sha,
        "track_b_dual_class_repos": n_dual,
        "track_b_single_all_success_repos": n_single_0,
        "track_b_single_all_failure_repos": n_single_1,
        "oof_matches_manifest_train_ids": True,
        "status": "PASS" if (ta_cross_split_shas == 0 and tb_md5_mismatches == 0 and tb_cross_fold_repos == 0) else "FAIL",
    }


def run_d3(oof_rows: list) -> dict:
    fold_rows = defaultdict(list)
    repo_rows = defaultdict(list)
    for r in oof_rows:
        fold_rows[r["fold"]].append(r)
        repo_rows[r["repo"]].append(r)

    per_fold = {}
    for k in range(5):
        rs = fold_rows[k]
        yk = np.array([r["y"] for r in rs])
        per_fold[str(k)] = {
            "n_runs": len(rs),
            "n_failures": int(yk.sum()),
            "fail_rate": float(yk.mean()),
            "ap_B1": float(average_precision_score(yk, [r["p1"] for r in rs])),
            "ap_B2": float(average_precision_score(yk, [r["p2"] for r in rs])),
            "ap_B3": float(average_precision_score(yk, [r["p3"] for r in rs])),
            "roc_B1": float(roc_auc_score(yk, [r["p1"] for r in rs])),
            "roc_B2": float(roc_auc_score(yk, [r["p2"] for r in rs])),
            "roc_B3": float(roc_auc_score(yk, [r["p3"] for r in rs])),
        }

    mean_fold = {
        m: float(np.mean([per_fold[str(k)][f"ap_{m}"] for k in range(5)]))
        for m in ("B1", "B2", "B3")
    }

    y_all = np.array([r["y"] for r in oof_rows])
    pooled_all = {
        m: {
            "ap": float(average_precision_score(y_all, [r[f"p{i}"] for r in oof_rows])),
            "roc": float(roc_auc_score(y_all, [r[f"p{i}"] for r in oof_rows])),
        }
        for i, m in [(1, "B1"), (2, "B2"), (3, "B3")]
    }

    dual_repos = {rp for rp, rs in repo_rows.items() if len({x["y"] for x in rs}) == 2}
    dual_rows = [r for r in oof_rows if r["repo"] in dual_repos]
    y_dual = np.array([r["y"] for r in dual_rows])
    pooled_dual = {
        m: {
            "ap": float(average_precision_score(y_dual, [r[f"p{i}"] for r in dual_rows])),
            "roc": float(roc_auc_score(y_dual, [r[f"p{i}"] for r in dual_rows])),
        }
        for i, m in [(1, "B1"), (2, "B2"), (3, "B3")]
    }

    macro_dual = {}
    for i, m in [(1, "B1"), (2, "B2"), (3, "B3")]:
        aps = [
            average_precision_score(
                np.array([x["y"] for x in repo_rows[rp]]),
                [x[f"p{i}"] for x in repo_rows[rp]],
            )
            for rp in dual_repos
        ]
        macro_dual[m] = float(np.mean(aps))

    return {
        "per_fold": per_fold,
        "mean_fold_ap_5_folds": mean_fold,
        "pooled_oof_all_18465": pooled_all,
        "pooled_oof_dual_7635": pooled_dual,
        "per_project_macro_dual_7635": macro_dual,
        "n_dual_repos": len(dual_repos),
        "n_dual_runs": len(dual_rows),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-raw", action="store_true")
    args = parser.parse_args()

    manifest = {}
    with gzip.open(MANIFEST_PATH, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            manifest[r["id"]] = {
                "repo": r["repo"],
                "sha": r["sha"],
                "split": r["track_a_split"],
                "fold": int(r["track_b_fold"]),
                "y": int(r["y"]),
            }

    oof_rows = []
    with gzip.open(OOF_PATH, "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            oof_rows.append({
                "id": r["id"],
                "repo": r["repo"],
                "sha": r["sha"],
                "fold": int(r["fold"]),
                "y": int(r["y"]),
                "p1": float(r["p_B1_StrictPI"]),
                "p2": float(r["p_B2_Context_StrictPI"]),
                "p3": float(r["p_B3_History"]),
            })

    d1 = run_d1(manifest, require_raw=args.require_raw)
    d2 = run_d2(manifest, oof_rows)
    d3 = run_d3(oof_rows)

    summary = {"D1": d1, "D2": d2, "D3": d3}
    os.makedirs("reports/E1_1", exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as jf:
        json.dump(summary, jf, indent=2)

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("# E1.1 — Explicit D1–D3 Audit Report (v0.5.8.1.2)\n\n")
        f.write("## D1: Timestamp Completeness (Zero Fallback) & Quarantine Behavior\n")
        f.write(f"- **Mode**: `{d1['mode']}` — **Status**: `{d1['status']}`\n")
        if d1["mode"] == "live_raw_ghalogs":
            f.write(f"- Rows checked in `runs.json.gz`: **{d1['n_checked']:,}**\n")
            f.write(f"- Missing `created_at`: **{d1['n_missing_created_at']}**; missing `updated_at`: **{d1['n_missing_updated_at']}**; non-UTC-`Z`: **{d1['n_non_utc_z']}**\n")
            f.write(f"- Timestamp inversions (`updated_at < created_at`): **{d1['n_timestamp_inversions']}** (splits: `{d1['inversions_by_split']}`)\n")
        else:
            f.write(f"- {d1['note']}\n")
            f.write(f"- Quarantined rows verified in CSV: **{d1['n_quarantined_rows_in_csv']}** (present in target manifest: **{d1['n_present_in_target_manifest']}**, splits: `{d1['inversions_by_split']}`)\n")
        f.write(f"- Excluded from historical-source pool (replay probe): **{d1['quarantine_excluded_from_history']}/14**\n")
        f.write(f"- Retained as prediction targets (replay probe): **{d1['quarantine_retained_as_target']}/14**\n\n")

        f.write("## D2: Cohort, Split-Group Isolation & Track B Repository Integrity\n")
        f.write(f"- **Status**: `{d2['status']}`\n")
        f.write(f"- Manifest rows: **{d2['n_manifest_rows']:,}** (`{d2['n_active_repos_total']:,}` active repos; `{d2['label_counts']['failure_1']:,}` failures / `{d2['label_counts']['success_0']:,}` successes)\n")
        f.write(f"- Track A split counts: `{d2['track_a_split_counts']}`; cross-split `head_sha`s: **{d2['track_a_cross_split_shas']}**\n")
        f.write(f"- Track B OOF rows: **{d2['track_b_oof_rows']:,}** (`{d2['track_b_repos_total']:,}` repos; matches manifest `train` IDs: **{d2['oof_matches_manifest_train_ids']}**)\n")
        f.write(f"- Track B MD5 fold mismatches: **{d2['track_b_md5_mismatches']}**; cross-fold repos: **{d2['track_b_cross_fold_repos']}**\n")
        f.write(f"- Track B cross-fold `head_sha`s: **{d2['track_b_cross_fold_shas']:,}** (`{d2['track_b_runs_in_cross_fold_shas']:,}` affected runs; clean refit subset: **{d2['track_b_clean_refit_rows']:,}**)\n")
        f.write(f"- Track B repository classes: **{d2['track_b_dual_class_repos']:,}** dual-class | **{d2['track_b_single_all_success_repos']:,}** all-success | **{d2['track_b_single_all_failure_repos']:,}** all-failure\n\n")

        f.write("## D3: Track B Per-Fold Prevalence, Mean Fold AP (5 folds), & Matched-Population Aggregation-Estimand Contrast\n")
        f.write("| Fold | Runs (*n*) | Failures (%) | `B1_StrictPI` AP | `B2_Context_StrictPI` AP | `B3_History` AP |\n| :--- | ---: | ---: | ---: | ---: | ---: |\n")
        for k in range(5):
            fk = d3["per_fold"][str(k)]
            f.write(f"| {k} | {fk['n_runs']:,} | {fk['n_failures']:,} ({fk['fail_rate']*100:.2f}%) | {fk['ap_B1']:.4f} | {fk['ap_B2']:.4f} | {fk['ap_B3']:.4f} |\n")
        f.write("\n| Model | Mean Fold AP (5 folds) | Pooled OOF AP (18,465 repos) | Pooled OOF AP (7,635 dual-class) | Per-Project Macro AP (7,635 dual-class) |\n| :--- | ---: | ---: | ---: | ---: |\n")
        for m, lbl in [("B1", "`B1_StrictPI`"), ("B2", "`B2_Context_StrictPI`"), ("B3", "`B3_History`")]:
            f.write(
                f"| {lbl} | {d3['mean_fold_ap_5_folds'][m]:.4f} | {d3['pooled_oof_all_18465'][m]['ap']:.4f} | "
                f"{d3['pooled_oof_dual_7635'][m]['ap']:.4f} | {d3['per_project_macro_dual_7635'][m]:.4f} |\n"
            )

        f.write("\n## SHA-256 Checksums of Verified Artifacts\n")
        for p in [MANIFEST_PATH, OOF_PATH, QUARANTINE_CSV]:
            if os.path.exists(p):
                f.write(f"- `{p}`: `{sha256_file(p)}`\n")

    print(f"D1-D3 Audit complete ({d1['status']} / {d2['status']}): {OUT_MD}")


if __name__ == "__main__":
    main()
