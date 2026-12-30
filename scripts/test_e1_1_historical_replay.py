"""
TASK C3.6 — Adversarial Fixture Test importing production e1_1_historical_replay.
Tests:
1. Overlapping val/test -> train isolation.
2. Overlapping test -> val isolation.
3. Val sources not discarded when train target is processed.
4. Per-target same-head_sha exclusion.
5. Strict timestamp boundary (updated_at_j == created_at_i excluded).
"""
from e1_1_historical_replay import compute_split_aware_history


def main():
    fixture = [
        {"id": "v1", "repo": "r", "wf": "w", "sha": "s1", "split": "val", "created": "2023-10-01T00:00:00Z", "updated": "2023-10-01T00:05:00Z", "y": 1},
        {"id": "t1", "repo": "r", "wf": "w", "sha": "s2", "split": "train", "created": "2023-10-01T00:10:00Z", "updated": "2023-10-01T00:15:00Z", "y": 0},
        {"id": "t1_same_sha", "repo": "r", "wf": "w", "sha": "s2", "split": "train", "created": "2023-10-01T00:16:00Z", "updated": "2023-10-01T00:18:00Z", "y": 1},
        # Strict boundary: t_eq has created == t1_same_sha.updated -> must NOT see t1_same_sha
        {"id": "t_eq", "repo": "r", "wf": "w", "sha": "s_eq", "split": "train", "created": "2023-10-01T00:18:00Z", "updated": "2023-10-01T00:19:00Z", "y": 1},
        {"id": "x1", "repo": "r", "wf": "w", "sha": "s3", "split": "test", "created": "2023-10-01T00:20:00Z", "updated": "2023-10-01T00:25:00Z", "y": 1},
        {"id": "t2", "repo": "r", "wf": "w", "sha": "s4", "split": "train", "created": "2023-10-01T00:26:00Z", "updated": "2023-10-01T00:28:00Z", "y": 0},
        {"id": "v2", "repo": "r", "wf": "w", "sha": "s5", "split": "val", "created": "2023-10-01T00:30:00Z", "updated": "2023-10-01T00:35:00Z", "y": 0},
        # Quarantine test: updated_at < created_at must NOT enter history, but still predicted as target
        {"id": "t_bad", "repo": "r", "wf": "w", "sha": "s_bad", "split": "train", "created": "2023-10-01T00:36:00Z", "updated": "2023-10-01T00:35:00Z", "y": 1},
        {"id": "x2", "repo": "r", "wf": "w", "sha": "s6", "split": "test", "created": "2023-10-01T00:40:00Z", "updated": "2023-10-01T00:45:00Z", "y": 0},
    ]
    res = compute_split_aware_history(fixture)
    assert res["v1"] == (0, 0.0, 0), f"v1: {res['v1']}"
    assert res["t1"] == (0, 0.0, 0), f"t1 (no val leakage): {res['t1']}"
    assert res["t1_same_sha"] == (0, 0.0, 0), f"t1_same_sha (same head_sha excluded): {res['t1_same_sha']}"
    assert res["t_eq"] == (1, 0.0, 0), f"t_eq (strict updated_at < created_at): {res['t_eq']}"
    assert res["t2"] == (3, 2 / 3, 1), f"t2 (only train: t1, t1_same_sha, t_eq): {res['t2']}"
    assert res["v2"] == (5, 0.6, 0), f"v2 (v1 + 4 train runs, no x1): {res['v2']}"
    assert res["t_bad"] == (4, 0.5, 0), f"t_bad (still predicted as target): {res['t_bad']}"
    assert res["x2"] == (7, 4 / 7, 0), f"x2 (all 7 valid prior runs, t_bad quarantined): {res['x2']}"
    for k in ["v1", "t1", "t1_same_sha", "t_eq", "x1", "t2", "v2", "x2"]:
        print(f"  {k}: {res[k]}")
    print("ALL ADVERSARIAL FIXTURE ASSERTIONS PASSED.")


if __name__ == "__main__":
    main()
