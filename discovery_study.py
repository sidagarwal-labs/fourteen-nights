"""Exact decision-tree and fixed-plan controls for the blind calibration track."""
import argparse
from collections import Counter, defaultdict
from functools import cache
from itertools import combinations
import json
from pathlib import Path
from statistics import mean

import numpy as np

from discovery import LIMIT, ROUTES, STANDARDS, TARGETS, WORLDS, layout


def solve(seed, budget=LIMIT, worlds=WORLDS, game=None):
    if not 0 <= budget <= len(STANDARDS):
        raise ValueError("Invalid calibration budget")
    routes = layout(seed)
    probes = tuple(routes[k] for k in STANDARDS)
    targets = tuple(routes[k] for k in TARGETS)
    population = tuple(range(len(worlds)))

    @cache
    def hits(ids):
        return sum(max(Counter(worlds[i][k] for i in ids).values()) for k in targets)

    def split(ids, probe):
        groups = defaultdict(list)
        for i in ids:
            groups[worlds[i][probe]].append(i)
        return tuple(tuple(g) for g in groups.values())

    def after_probe(ids, available, probe):
        remaining = tuple(k for k in available if k != probe)
        return sum(adaptive(group, remaining) for group in split(ids, probe))

    @cache
    def adaptive(ids, available):
        if len(available) == len(probes) - budget or hits(ids) == len(ids) * len(targets):
            return hits(ids)
        return max(after_probe(ids, available, probe) for probe in available)

    def greedy(ids, available):
        if len(available) == len(probes) - budget:
            return hits(ids)
        probe = min(available, key=lambda p: sum(len(g)**2 for g in split(ids, p)))
        return sum(greedy(g, tuple(k for k in available if k != probe)) for g in split(ids, probe))

    def fixed(chosen):
        groups = defaultdict(list)
        for i, w in enumerate(worlds):
            groups[tuple(w[k] for k in chosen)].append(i)
        return sum(hits(tuple(group)) for group in groups.values())

    # A model-free software baseline: cover diverse configurations and fit additive effects.
    chosen = []
    for _ in range(budget):
        chosen.append(max((p for p in probes if p not in chosen),
                          key=lambda p: min(((p ^ q).bit_count() for q in chosen), default=0)))
    matrix = np.array([[1, *(2 * int(bit) - 1 for bit in route)] for route in ROUTES])
    values = np.array(worlds)
    predictions = matrix[list(targets)] @ np.linalg.pinv(matrix[chosen]) @ values[:, chosen].T
    linear = np.count_nonzero(np.rint(predictions.T.round(9)) == values[:, targets])
    totals = dict(unchanged=int(np.count_nonzero(values[:, targets] == 0)), linear=int(linear),
                  fixed=max(fixed(candidate) for candidate in combinations(probes, budget)),
                  greedy=greedy(population, probes), adaptive=adaptive(population, probes),
                  all_checks=fixed(probes))
    result = {k: n / len(population) for k, n in totals.items()}
    if game is not None:
        ids, available = population, probes
        result["checks"] = []
        for row in game["log"]:
            probe = routes[row["standard"]]
            best = adaptive(ids, available)
            taken = after_probe(ids, available, probe)
            before = len(ids)
            ids = tuple(i for i in ids if worlds[i][probe] == row["observed"])
            available = tuple(k for k in available if k != probe)
            result["checks"].append(dict(before=before, after=len(ids),
                                         loss=(best - taken) / before))
        submitted = sum(worlds[i][routes[k]] == game["answer"][k] for i in ids for k in TARGETS)
        result["interpretation_loss"] = (hits(ids) - submitted) / len(ids)
        result["possible_biases"] = {
            k: sorted({worlds[i][j] for i in ids}) for k, j in routes.items() if k in game["answer"]
        }
    adaptive.cache_clear()
    hits.cache_clear()
    return result


def study(seeds):
    rows = [dict(seed=s, **solve(s)) for s in seeds]
    scores = {k: mean(r[k] for r in rows) for k in rows[0] if k != "seed"}
    gains = [r["adaptive"] - r["fixed"] for r in rows]
    return dict(worlds=len(WORLDS), budget=LIMIT, layouts=rows, means=scores,
                adaptive_gain=mean(gains), wins=sum(g > 0 for g in gains),
                min_gain=min(gains), max_gain=max(gains))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    path = parser.parse_args().out
    if path.exists():
        parser.error("Refusing to overwrite a study")
    data = study(range(500, 524))
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("x") as f:
        json.dump(data, f, indent=2, allow_nan=False)
    print({k: v for k, v in data.items() if k != "layouts"})
