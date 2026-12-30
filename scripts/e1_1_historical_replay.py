"""
Production Historical Feature Replay Engine for JSEP E1.1.
Guarantees:
1. Separate heaps & historical state per target_split (train: train-only; val: train+val; test: train+val+test).
2. Strict causality: updated_at_j < created_at_i (equality excluded).
3. Per-target same-head_sha exclusion.
"""
import heapq
from collections import defaultdict

DEFAULT_ALLOWED_SOURCES = {
    "train": {"train"},
    "val": {"train", "val"},
    "test": {"train", "val", "test"},
}


def compute_split_aware_history(records, allowed_sources=None):
    if allowed_sources is None:
        allowed_sources = DEFAULT_ALLOWED_SOURCES
    records = sorted(records, key=lambda r: r["created"])
    heaps = defaultdict(list)
    tot_cnt = defaultdict(int)
    tot_fail = defaultdict(int)
    sha_cnt = defaultdict(int)
    sha_fail = defaultdict(int)
    recent_runs = defaultdict(list)
    out = {}

    for r in records:
        key = (r["repo"], r["wf"])
        sp_tgt = r["split"]
        hk = (key, sp_tgt)
        h = heaps[hk]
        while h and h[0][0] < r["created"]:
            upd, sha_src, y_src = heapq.heappop(h)
            tot_cnt[hk] += 1
            tot_fail[hk] += y_src
            sha_cnt[(hk, sha_src)] += 1
            sha_fail[(hk, sha_src)] += y_src
            recent_runs[hk].append((upd, sha_src, y_src))

        c = tot_cnt[hk] - sha_cnt[(hk, r["sha"])]
        f = tot_fail[hk] - sha_fail[(hk, r["sha"])]
        prev = 0
        for _, sha_src, y_src in reversed(recent_runs[hk]):
            if sha_src != r["sha"]:
                prev = y_src
                break
        out[r["id"]] = (c, f / c if c else 0.0, prev)

        # Quarantine: only push into historical heaps if updated_at >= created_at
        if r["updated"] >= r["created"]:
            for tgt_sp, allowed in allowed_sources.items():
                if sp_tgt in allowed:
                    heapq.heappush(heaps[(key, tgt_sp)], (r["updated"], r["sha"], r["y"]))
    return out
