"""
Purely Read-Only Diagnostic & Descriptive Extractor for JSEP v0.5.8.
Reads ONLY existing locked files:
  - data/raw/ghalogs/runs.json.gz
  - data/processed/e1_binary_features.csv.gz
  - data/processed/E1_1_OOF_PREDICTIONS.csv.gz
and invokes compute_split_aware_history (exact deterministic E1.1 feature replay).
NO model fitting, NO parameter tuning, NO modification of any existing dataset or metric.
Saves summary JSON to manuscript/JSEP_V0.5.8_PROF_STYLE/v058_readonly_diagnostics.json.
"""
import csv
import gzip
import json
import os
import sys
from collections import Counter, defaultdict
import numpy as np
from sklearn.metrics import average_precision_score, precision_recall_curve, roc_auc_score, roc_curve

sys.path.insert(0, os.path.abspath("scripts"))
from e1_1_historical_replay import compute_split_aware_history

OUT_DIR = os.environ.get("DIAG_OUT_DIR", "diagnostics")
os.makedirs(OUT_DIR, exist_ok=True)


def main():
    manifest = {}
    with gzip.open("data/processed/e1_binary_features.csv.gz", "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            manifest[r["id"]] = (r["track_a_split"], int(r["track_b_fold"]), int(r["y"]))

    records = []
    quarantined_by_split = Counter()
    with gzip.open("data/raw/ghalogs/runs.json.gz", "rt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            rid = str(obj.get("_id"))
            if rid not in manifest:
                continue
            sp, fold, y = manifest[rid]
            meta = obj.get("metadata") or {}
            wf = obj.get("workflow_path") or ""
            branch = meta.get("head_branch") or ""
            msg = ((meta.get("head_commit") or {}).get("message") or "").lower()
            created = meta.get("created_at")
            updated = meta.get("updated_at")
            if not isinstance(created, str) or not created or not isinstance(updated, str) or not updated:
                raise ValueError(f"Missing created_at or updated_at for _id={rid} (fail-closed zero-fallback rule)")
            if not (created.endswith("Z") and updated.endswith("Z")):
                raise ValueError(f"Non-UTC 'Z' timestamp for _id={rid}: created={created!r}, updated={updated!r}")
            if updated < created:
                quarantined_by_split[sp] += 1
            ev_raw = meta.get("event") or "other"
            ev_cat = ev_raw if ev_raw in ("push", "pull_request", "schedule", "dynamic", "workflow_dispatch") else "other"
            records.append({
                "id": rid,
                "repo": obj.get("repository_name") or "",
                "wf": wf,
                "sha": meta.get("head_sha") or "",
                "created": created,
                "updated": updated,
                "split": sp,
                "fold": fold,
                "y": y,
                "event_raw": ev_raw,
                "event_cat": ev_cat,
                "is_main": 1 if branch in ("main", "master") else 0,
                "msg_len": len(msg),
                "msg_fix": 1 if any(w in msg for w in ("fix", "bug", "hotfix", "patch")) else 0,
                "msg_ci": 1 if any(w in msg for w in ("ci", "workflow", "action", "build", "test")) else 0,
                "wf_is_gh": 1 if wf.startswith(".github/workflows/") else 0,
                "wf_depth": wf.count("/"),
            })

    hist_map = compute_split_aware_history(records)
    for r in records:
        hc, hfr, pf = hist_map[r["id"]]
        r["hist_cnt"] = hc
        r["hist_fail_rate"] = hfr
        r["prev_fail"] = pf

    # 1. Partition-level summary (runs, failures, unique repos, unique head_sha, unique workflows, min/max created_at)
    split_summary = {}
    for sp_name in ["all", "train", "val", "test"]:
        sub = records if sp_name == "all" else [r for r in records if r["split"] == sp_name]
        ys = np.array([r["y"] for r in sub])
        hcs = np.array([r["hist_cnt"] for r in sub])
        mlens = np.array([r["msg_len"] for r in sub])
        split_summary[sp_name] = {
            "n_runs": len(sub),
            "n_failures": int(ys.sum()),
            "fail_rate": float(ys.mean()),
            "n_repos": len({r["repo"] for r in sub}),
            "n_workflows": len({(r["repo"], r["wf"]) for r in sub}),
            "n_shas": len({r["sha"] for r in sub}),
            "min_created": min(r["created"] for r in sub),
            "max_created": max(r["created"] for r in sub),
            "pct_is_main": float(np.mean([r["is_main"] for r in sub])),
            "msg_len_median": float(np.median(mlens)),
            "msg_len_iqr": [float(np.percentile(mlens, 25)), float(np.percentile(mlens, 75))],
            "pct_msg_fix": float(np.mean([r["msg_fix"] for r in sub])),
            "pct_msg_ci": float(np.mean([r["msg_ci"] for r in sub])),
            "pct_wf_is_gh": float(np.mean([r["wf_is_gh"] for r in sub])),
            "pct_hist_zero": float(np.mean(hcs == 0)),
            "hist_cnt_median": float(np.median(hcs)),
            "hist_cnt_p75": float(np.percentile(hcs, 75)),
            "hist_cnt_p90": float(np.percentile(hcs, 90)),
            "hist_cnt_p99": float(np.percentile(hcs, 99)),
            "hist_cnt_max": int(hcs.max()),
            "pct_prev_fail": float(np.mean([r["prev_fail"] for r in sub])),
        }

    # 2. Event category breakdown across all 558,704 runs
    ev_summary = {}
    for ev in ["push", "pull_request", "schedule", "dynamic", "workflow_dispatch", "other"]:
        sub = [r for r in records if r["event_cat"] == ev]
        ys = np.array([r["y"] for r in sub])
        ev_summary[ev] = {
            "n_runs": len(sub),
            "share_total": len(sub) / len(records),
            "n_failures": int(ys.sum()),
            "fail_rate": float(ys.mean()),
        }

    # 3. Track B per-fold detailed stats + OOF analysis from locked E1_1_OOF_PREDICTIONS.csv.gz
    oof_rows = []
    with gzip.open("data/processed/E1_1_OOF_PREDICTIONS.csv.gz", "rt", encoding="utf-8") as f:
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

    # Map id -> hist_cnt in train
    tr_hist_by_id = {r["id"]: r["hist_cnt"] for r in records if r["split"] == "train"}
    for row in oof_rows:
        row["hist_cnt"] = tr_hist_by_id[row["id"]]

    fold_details = {}
    for k in range(5):
        sub = [r for r in oof_rows if r["fold"] == k]
        yk = np.array([r["y"] for r in sub])
        p1 = np.array([r["p1"] for r in sub])
        p2 = np.array([r["p2"] for r in sub])
        p3 = np.array([r["p3"] for r in sub])
        fold_details[str(k)] = {
            "n_runs": len(sub),
            "n_repos": len({r["repo"] for r in sub}),
            "n_shas": len({r["sha"] for r in sub}),
            "n_failures": int(yk.sum()),
            "fail_rate": float(yk.mean()),
            "ap_B1": float(average_precision_score(yk, p1)),
            "ap_B2": float(average_precision_score(yk, p2)),
            "ap_B3": float(average_precision_score(yk, p3)),
            "roc_B1": float(roc_auc_score(yk, p1)),
            "roc_B2": float(roc_auc_score(yk, p2)),
            "roc_B3": float(roc_auc_score(yk, p3)),
        }

    # 4. Repository volume skew in Track B (18,465 repos, 7,635 dual-class eligible repos)
    repo_groups = defaultdict(list)
    for r in oof_rows:
        repo_groups[r["repo"]].append(r)

    repo_sizes_all = sorted([len(v) for v in repo_groups.values()], reverse=True)
    top1pct_n = max(1, int(0.01 * len(repo_sizes_all)))
    top5pct_n = max(1, int(0.05 * len(repo_sizes_all)))
    top10pct_n = max(1, int(0.10 * len(repo_sizes_all)))

    # Dual-class repositories analysis by volume strata
    strata_defs = [
        ("Small (2-4 runs)", 2, 4),
        ("Moderate (5-14 runs)", 5, 14),
        ("Active (15-49 runs)", 15, 49),
        ("High-Volume (>=50 runs)", 50, 10**9),
    ]
    strata_stats = []
    all_proj_aps = {"B1": [], "B2": [], "B3": []}
    for label, lo, hi in strata_defs:
        s_repos = []
        s_rows = []
        ap1_list, ap2_list, ap3_list = [], [], []
        for rp, rows in repo_groups.items():
            ys = np.array([x["y"] for x in rows])
            if len(np.unique(ys)) == 2 and lo <= len(rows) <= hi:
                s_repos.append(rp)
                s_rows.extend(rows)
                p1 = np.array([x["p1"] for x in rows])
                p2 = np.array([x["p2"] for x in rows])
                p3 = np.array([x["p3"] for x in rows])
                a1 = float(average_precision_score(ys, p1))
                a2 = float(average_precision_score(ys, p2))
                a3 = float(average_precision_score(ys, p3))
                ap1_list.append(a1)
                ap2_list.append(a2)
                ap3_list.append(a3)
                all_proj_aps["B1"].append(a1)
                all_proj_aps["B2"].append(a2)
                all_proj_aps["B3"].append(a3)
        sy = np.array([x["y"] for x in s_rows])
        sp1 = np.array([x["p1"] for x in s_rows])
        sp2 = np.array([x["p2"] for x in s_rows])
        sp3 = np.array([x["p3"] for x in s_rows])
        strata_stats.append({
            "stratum": label,
            "n_dual_repos": len(s_repos),
            "n_runs_in_dual_repos": len(s_rows),
            "share_of_dual_repos": len(s_repos) / 7635.0,
            "fail_rate": float(sy.mean()),
            "pct_hist_zero": float(np.mean([x["hist_cnt"] == 0 for x in s_rows])),
            "macro_ap_B1": float(np.mean(ap1_list)),
            "macro_ap_B2": float(np.mean(ap2_list)),
            "macro_ap_B3": float(np.mean(ap3_list)),
            "pooled_ap_B1": float(average_precision_score(sy, sp1)),
            "pooled_ap_B2": float(average_precision_score(sy, sp2)),
            "pooled_ap_B3": float(average_precision_score(sy, sp3)),
        })

    # Single-class repository breakdown in Track B
    n_single_all_success = 0
    n_single_all_fail = 0
    runs_in_single = 0
    for rp, rows in repo_groups.items():
        ys = {x["y"] for x in rows}
        if len(ys) == 1:
            runs_in_single += len(rows)
            if 0 in ys:
                n_single_all_success += 1
            else:
                n_single_all_fail += 1

    out = {
        "quarantined_by_split": dict(quarantined_by_split),
        "split_summary": split_summary,
        "event_summary": ev_summary,
        "fold_details": fold_details,
        "repo_volume_skew_train": {
            "n_total_repos": len(repo_sizes_all),
            "n_dual_class_repos": 7635,
            "n_single_all_success_repos": n_single_all_success,
            "n_single_all_fail_repos": n_single_all_fail,
            "runs_in_single_class_repos": runs_in_single,
            "runs_in_dual_class_repos": 198615 - runs_in_single,
            "median_runs_per_repo": float(np.median(repo_sizes_all)),
            "mean_runs_per_repo": float(np.mean(repo_sizes_all)),
            "p75_runs_per_repo": float(np.percentile(repo_sizes_all, 75)),
            "p90_runs_per_repo": float(np.percentile(repo_sizes_all, 90)),
            "p99_runs_per_repo": float(np.percentile(repo_sizes_all, 99)),
            "max_runs_per_repo": int(max(repo_sizes_all)),
            "top_1pct_run_share": sum(repo_sizes_all[:top1pct_n]) / 198615.0,
            "top_5pct_run_share": sum(repo_sizes_all[:top5pct_n]) / 198615.0,
            "top_10pct_run_share": sum(repo_sizes_all[:top10pct_n]) / 198615.0,
        },
        "dual_class_strata": strata_stats,
        "per_project_ap_quantiles": {
            k: {
                "mean": float(np.mean(v)),
                "p25": float(np.percentile(v, 25)),
                "median": float(np.median(v)),
                "p75": float(np.percentile(v, 75)),
            }
            for k, v in all_proj_aps.items()
        },
    }

    out_path = os.path.join(OUT_DIR, "v058_readonly_diagnostics.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print("Saved diagnostics to:", out_path)


if __name__ == "__main__":
    main()
