"""
Read-only Matched-Population Audit & Conditional Failure-Rate Check for JSEP v0.5.8.1.
NO model fitting, NO threshold tuning, NO modification of locked E1.1 artifacts.
"""
import csv
import gzip
import json
import os
from collections import defaultdict
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

OUT_DIR = os.environ.get("DIAG_OUT_DIR", "diagnostics")
os.makedirs(OUT_DIR, exist_ok=True)


def main():
    oof_rows = []
    repo_groups = defaultdict(list)
    with gzip.open("data/processed/E1_1_OOF_PREDICTIONS.csv.gz", "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            row = {
                "id": r["id"],
                "repo": r["repo"],
                "y": int(r["y"]),
                "p1": float(r["p_B1_StrictPI"]),
                "p2": float(r["p_B2_Context_StrictPI"]),
                "p3": float(r["p_B3_History"]),
            }
            oof_rows.append(row)
            repo_groups[r["repo"]].append(row)

    # Identify dual-class repos (exact 7,635 eligible repos)
    dual_repos = {rp for rp, rows in repo_groups.items() if len({x["y"] for x in rows}) == 2}
    single_all0 = {rp for rp, rows in repo_groups.items() if {x["y"] for x in rows} == {0}}
    single_all1 = {rp for rp, rows in repo_groups.items() if {x["y"] for x in rows} == {1}}

    dual_rows = [r for r in oof_rows if r["repo"] in dual_repos]
    single_rows = [r for r in oof_rows if r["repo"] not in dual_repos]

    def metrics(rows):
        y = np.array([r["y"] for r in rows])
        return {
            "n_runs": len(rows),
            "n_failures": int(y.sum()),
            "fail_rate": float(y.mean()),
            "ap_B1": float(average_precision_score(y, [r["p1"] for r in rows])),
            "ap_B2": float(average_precision_score(y, [r["p2"] for r in rows])),
            "ap_B3": float(average_precision_score(y, [r["p3"] for r in rows])),
            "roc_B1": float(roc_auc_score(y, [r["p1"] for r in rows])),
            "roc_B2": float(roc_auc_score(y, [r["p2"] for r in rows])),
            "roc_B3": float(roc_auc_score(y, [r["p3"] for r in rows])),
        }

    # Per-project macro AP on exact 7,635 dual-class repos
    ap1_m, ap2_m, ap3_m = [], [], []
    for rp in dual_repos:
        rs = repo_groups[rp]
        yr = np.array([x["y"] for x in rs])
        ap1_m.append(average_precision_score(yr, [x["p1"] for x in rs]))
        ap2_m.append(average_precision_score(yr, [x["p2"] for x in rs]))
        ap3_m.append(average_precision_score(yr, [x["p3"] for x in rs]))

    # Conditional failure rates for msg_fix, msg_ci, is_main on full binary cohort (read-only from e1_binary_features)
    cond = defaultdict(lambda: [0, 0])  # [total, fail]
    with gzip.open("data/processed/e1_binary_features.csv.gz", "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            y = int(r["y"])
            for feat in ("msg_fix", "msg_ci", "is_main", "wf_is_gh"):
                key = f"{feat}={r[feat]}"
                cond[key][0] += 1
                cond[key][1] += y
    cond_rates = {k: {"n": v[0], "failures": v[1], "fail_rate": v[1] / v[0]} for k, v in sorted(cond.items())}

    out = {
        "n_all_repos": len(repo_groups),
        "n_dual_repos": len(dual_repos),
        "n_single_all0_repos": len(single_all0),
        "n_single_all1_repos": len(single_all1),
        "pooled_all_18465_repos": metrics(oof_rows),
        "pooled_dual_7635_repos": metrics(dual_rows),
        "single_class_10830_repos_summary": {
            "n_runs": len(single_rows),
            "n_failures": sum(r["y"] for r in single_rows),
            "fail_rate": sum(r["y"] for r in single_rows) / len(single_rows),
        },
        "per_project_macro_7635_repos": {
            "ap_B1": float(np.mean(ap1_m)),
            "ap_B2": float(np.mean(ap2_m)),
            "ap_B3": float(np.mean(ap3_m)),
        },
        "conditional_failure_rates_full_cohort": cond_rates,
    }

    out_path = os.path.join(OUT_DIR, "v0581_matched_population_audit.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
