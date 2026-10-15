"""33. Feature Rollout Adjuster — see problems/33_feature_rollout_adjuster.md"""

from __future__ import annotations


def apply_capacity_changes(
    capacities: list[int], changes: list[tuple[int, int, int]]
) -> list[int]:
    tracker = [0] * (len(capacities) + 1)
    for a, b, sum_ in changes:
        tracker[a] += sum_
        tracker[b+1] -= sum_
    # print(tracker)

    scoring = 0 
    ans = []
    for ind, val in enumerate(capacities):
        scoring += tracker[ind]
        ans.append(val + scoring)

    return ans

if __name__ == "__main__":
    capacities = [10, 10, 10, 10, 10]
    changes = [(1, 3, 5), (0, 1, -2), (3, 4, 1)]
    assert apply_capacity_changes(capacities, changes) == [8, 13, 15, 16, 11]
    print("✅")