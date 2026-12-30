"""
E1.1 Confirmatory Re-Evaluation Runner (Approved Protocol).
Runs Track A (B1_StrictPI, B2_Context_StrictPI, B3_History), Track B 5-fold OOF,
Track B True SHA-Filtered Refit Sensitivity, and 5,000-resample Paired Cluster Bootstrap.
"""
import csv
import gzip
import hashlib
import io
import json
import os
from collections import defaultdict
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    average_precision_score,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from e1_1_historical_replay import compute_split_aware_history

SEED = 42
EVENT_MAP = {"push": 0, "pull_request": 1, "schedule": 2, "dynamic": 3, "workflow_dispatch": 4}
OUT_DIR = "reports/E1_1"
os.makedirs(OUT_DIR, exist_ok=True)


def best_f1_threshold(y_true, y_prob):
    prec, rec, thresh = precision_recall_curve(y_true, y_prob)
    f1s = 2 * prec[:-1] * rec[:-1] / np.clip(prec[:-1] + rec[:-1], 1e-12, None)
    idx = int(np.argmax(f1s))
    return float(thresh[idx]), float(f1s[idx]), float(prec[idx]), float(rec[idx])


def make_rf():
    return RandomForestClassifier(n_estimators=100, max_depth=12, n_jobs=-1, random_state=SEED)


def build_X(recs):
    X = np.empty((len(recs), 10), dtype=np.float32)
    for i, r in enumerate(recs):
        X[i, 0] = EVENT_MAP.get(r["event"], 5)
        X[i, 1] = r["is_main"]
        X[i, 2] = r["msg_len"]
        X[i, 3] = r["msg_fix"]
        X[i, 4] = r["msg_ci"]
        X[i, 5] = r["wf_is_gh"]
        X[i, 6] = r["wf_depth"]
        X[i, 7] = r["hist_cnt"]
        X[i, 8] = r["hist_fail_rate"]
        X[i, 9] = r["prev_fail"]
    return X


def main():
    # Load split/fold/label manifest from e1_binary_features.csv.gz
    manifest = {}
    with gzip.open("data/processed/e1_binary_features.csv.gz", "rt", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            manifest[r["id"]] = (r["track_a_split"], int(r["track_b_fold"]), int(r["y"]))

    records = []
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
                "event": meta.get("event") or "other",
                "is_main": 1 if branch in ("main", "master") else 0,
                "msg_len": len(msg),
                "msg_fix": 1 if any(w in msg for w in ("fix", "bug", "hotfix", "patch")) else 0,
                "msg_ci": 1 if any(w in msg for w in ("ci", "workflow", "action", "build", "test")) else 0,
                "wf_is_gh": 1 if wf.startswith(".github/workflows/") else 0,
                "wf_depth": wf.count("/"),
            })

    # Compute split-aware historical features for Track A
    hist_map = compute_split_aware_history(records)
    for r in records:
        hc, hfr, pf = hist_map[r["id"]]
        r["hist_cnt"] = hc
        r["hist_fail_rate"] = hfr
        r["prev_fail"] = pf

    tr_recs = [r for r in records if r["split"] == "train"]
    va_recs = [r for r in records if r["split"] == "val"]
    te_recs = [r for r in records if r["split"] == "test"]

    X_tr, y_tr = build_X(tr_recs), np.array([r["y"] for r in tr_recs])
    X_va, y_va = build_X(va_recs), np.array([r["y"] for r in va_recs])
    X_te, y_te = build_X(te_recs), np.array([r["y"] for r in te_recs])

    configs = [
        ("B1_StrictPI", slice(None)),
        ("B2_Context_StrictPI", slice(0, 7)),
        ("B3_History", slice(7, 10)),
    ]

    # Track A
    track_a_res = {}
    for name, cols in configs:
        clf = make_rf()
        clf.fit(X_tr[:, cols], y_tr)
        p_va = clf.predict_proba(X_va[:, cols])[:, 1]
        th, va_f1, _, _ = best_f1_threshold(y_va, p_va)
        va_ap = float(average_precision_score(y_va, p_va))
        p_te = clf.predict_proba(X_te[:, cols])[:, 1]
        y_pred = (p_te >= th).astype(int)
        track_a_res[name] = {
            "val_ap": va_ap,
            "thresh": th,
            "test_ap": float(average_precision_score(y_te, p_te)),
            "test_roc": float(roc_auc_score(y_te, p_te)),
            "test_f1": float(f1_score(y_te, y_pred)),
            "test_prec": float(precision_score(y_te, y_pred)),
            "test_rec": float(recall_score(y_te, y_pred)),
        }

    # Track B (5-fold repository-disjoint on train)
    folds_tr = np.array([r["fold"] for r in tr_recs])
    repos_tr = [r["repo"] for r in tr_recs]
    oof = {}
    track_b_res = {}
    for name, cols in configs:
        p_oof = np.zeros(len(y_tr), dtype=np.float32)
        fold_aps = []
        for k in range(5):
            tr_m = folds_tr != k
            te_m = folds_tr == k
            clf = make_rf()
            clf.fit(X_tr[tr_m, cols], y_tr[tr_m])
            p_k = clf.predict_proba(X_tr[te_m, cols])[:, 1]
            p_oof[te_m] = p_k
            fold_aps.append(float(average_precision_score(y_tr[te_m], p_k)))
        oof[name] = p_oof
        # Per-project macro AP (eligible repos with both classes)
        repo_idx = defaultdict(list)
        for i, rp in enumerate(repos_tr):
            repo_idx[rp].append(i)
        proj_aps = []
        for rp, idxs in repo_idx.items():
            yr = y_tr[idxs]
            if len(np.unique(yr)) == 2:
                proj_aps.append(float(average_precision_score(yr, p_oof[idxs])))
        track_b_res[name] = {
            "fold_macro_ap": float(np.mean(fold_aps)),
            "pooled_ap": float(average_precision_score(y_tr, p_oof)),
            "per_project_macro_ap": float(np.mean(proj_aps)),
            "n_eligible_repos": len(proj_aps),
            "pooled_roc": float(roc_auc_score(y_tr, p_oof)),
        }

    # Save OOF predictions with byte-deterministic gzip (filename="", mtime=0, LF)
    oof_path = "data/processed/E1_1_OOF_PREDICTIONS.csv.gz"
    with open(oof_path, "wb") as raw_f:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_f, mtime=0) as gz_f:
            with io.TextIOWrapper(gz_f, encoding="utf-8", newline="") as txt_f:
                w = csv.writer(txt_f, lineterminator="\n")
                w.writerow(["id", "repo", "sha", "fold", "y", "p_B1_StrictPI", "p_B2_Context_StrictPI", "p_B3_History"])
                for i, r in enumerate(tr_recs):
                    w.writerow([r["id"], r["repo"], r["sha"], r["fold"], r["y"],
                                f"{oof['B1_StrictPI'][i]:.6f}", f"{oof['B2_Context_StrictPI'][i]:.6f}", f"{oof['B3_History'][i]:.6f}"])

    # Track B True SHA-Filtered Refit Sensitivity
    sha_folds = defaultdict(set)
    for r in tr_recs:
        if r["sha"]:
            sha_folds[r["sha"]].add(r["fold"])
    bad_shas = {s for s, fs in sha_folds.items() if len(fs) > 1}
    clean_recs = [r for r in tr_recs if r["sha"] not in bad_shas]
    clean_hist = compute_split_aware_history(clean_recs, {"train": {"train"}})
    for r in clean_recs:
        hc, hfr, pf = clean_hist[r["id"]]
        r["hist_cnt"], r["hist_fail_rate"], r["prev_fail"] = hc, hfr, pf
    X_cl, y_cl = build_X(clean_recs), np.array([r["y"] for r in clean_recs])
    folds_cl = np.array([r["fold"] for r in clean_recs])
    sha_refit_res = {}
    for name, cols in configs:
        p_cl = np.zeros(len(y_cl), dtype=np.float32)
        for k in range(5):
            tr_m = folds_cl != k
            te_m = folds_cl == k
            clf = make_rf()
            clf.fit(X_cl[tr_m, cols], y_cl[tr_m])
            p_cl[te_m] = clf.predict_proba(X_cl[te_m, cols])[:, 1]
        sha_refit_res[name] = float(average_precision_score(y_cl, p_cl))

    # 5,000-resample Paired Repository-Level Cluster Bootstrap on Pooled OOF
    rng = np.random.default_rng(SEED)
    repo_idx = defaultdict(list)
    for i, rp in enumerate(repos_tr):
        repo_idx[rp].append(i)
    unique_repos = list(repo_idx.keys())
    n_repos = len(unique_repos)
    d13_b = np.empty(5000, dtype=np.float64)
    d12_b = np.empty(5000, dtype=np.float64)
    for b in range(5000):
        sampled = rng.integers(0, n_repos, size=n_repos)
        idx = np.concatenate([repo_idx[unique_repos[j]] for j in sampled])
        yb = y_tr[idx]
        ap1 = average_precision_score(yb, oof["B1_StrictPI"][idx])
        ap2 = average_precision_score(yb, oof["B2_Context_StrictPI"][idx])
        ap3 = average_precision_score(yb, oof["B3_History"][idx])
        d13_b[b] = ap1 - ap3
        d12_b[b] = ap1 - ap2

    rep_path = os.path.join(OUT_DIR, "E1_1_EXECUTION_REPORT.md")
    with open(rep_path, "w", encoding="utf-8") as f:
        f.write("# E1.1 Confirmatory Re-Evaluation Report\n\n")
        f.write("## Track A (Split-Aware Online/Prequential Evaluation)\n")
        f.write("| Model | Val PR-AUC | Locked Threshold | Test PR-AUC | Test ROC-AUC | Test F1 | Precision | Recall |\n| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |\n")
        for name, _ in configs:
            m = track_a_res[name]
            f.write(f"| `{name}` | {m['val_ap']:.4f} | {m['thresh']:.4f} | {m['test_ap']:.4f} | {m['test_roc']:.4f} | {m['test_f1']:.4f} | {m['test_prec']:.4f} | {m['test_rec']:.4f} |\n")
        f.write("\n## Track B (5-Fold Repository-Disjoint, n=198,615, 18,465 repos; SHA-Filtered Refit n={:,})\n".format(len(y_cl)))
        f.write("| Model | 5-Fold Macro AP | Pooled OOF AP | SHA-Filtered Refit AP | Per-Project Macro AP (n={:,}) | Pooled ROC-AUC |\n| :--- | ---: | ---: | ---: | ---: | ---: |\n".format(track_b_res["B1_StrictPI"]["n_eligible_repos"]))
        for name, _ in configs:
            m = track_b_res[name]
            f.write(f"| `{name}` | {m['fold_macro_ap']:.4f} | {m['pooled_ap']:.4f} | {sha_refit_res[name]:.4f} | {m['per_project_macro_ap']:.4f} | {m['pooled_roc']:.4f} |\n")
        f.write("\n## Paired Repository-Level Cluster Bootstrap (5,000 Resamples, Pooled OOF)\n")
        f.write("| Contrast | Point Estimate | Boot Mean | 95% Percentile CI |\n| :--- | ---: | ---: | :--- |\n")
        f.write(f"| `B1_StrictPI - B3_History` | +{track_b_res['B1_StrictPI']['pooled_ap'] - track_b_res['B3_History']['pooled_ap']:.4f} | +{np.mean(d13_b):.4f} | `[{np.percentile(d13_b, 2.5):.4f}, {np.percentile(d13_b, 97.5):.4f}]` |\n")
        f.write(f"| `B1_StrictPI - B2_Context_StrictPI` | +{track_b_res['B1_StrictPI']['pooled_ap'] - track_b_res['B2_Context_StrictPI']['pooled_ap']:.4f} | +{np.mean(d12_b):.4f} | `[{np.percentile(d12_b, 2.5):.4f}, {np.percentile(d12_b, 97.5):.4f}]` |\n")

    print("E1.1 COMPLETE. Report:", rep_path)


if __name__ == "__main__":
    main()
