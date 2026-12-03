"""Machine proxy for how much case-testing a puzzle needs.

Not a human difficulty grade. `probe_profile` runs the engine's ordinary clue
propagation, and when that stalls it tests single assumptions ("suppose this
cell is d") and removes the ones propagation refutes. The count of such tests
needed before the grid falls is the proxy: 0 means propagation alone solves it.
"""
from lab import _vendor_verifier as V
from lab.engine import Model, Solver, validate


def _propagate(solver, domains):
    try:
        return solver.propagate(domains)
    except V.Contradiction:
        return None


def probe_profile(puzzle, seconds=60, max_rounds=40):
    review = validate(puzzle)
    if not review["ok"]:
        raise ValueError("; ".join(review["errors"]))
    model = Model(puzzle)
    solver = Solver(model, seconds=seconds, max_nodes=10**7)
    out = {"rootSolved": 0, "probeRounds": 0, "probeEliminations": 0, "solved": False, "timedOut": False}
    try:
        d = _propagate(solver, list(model.domains))
        if d is None:
            out["contradiction"] = True
            return out
        out["rootSolved"] = sum(V.singleton(m) for m in d)
        for _ in range(max_rounds):
            if all(V.singleton(m) for m in d):
                break
            changed = False
            # smallest domains first: the cheapest thing a person would test
            for c in sorted((i for i in range(81) if not V.singleton(d[i])), key=lambda i: len(V.DIGITS[d[i]])):
                for digit in V.DIGITS[d[c]]:
                    if not d[c] & (1 << digit):
                        continue
                    trial = list(d)
                    trial[c] = 1 << digit
                    if _propagate(solver, trial) is None:
                        d[c] &= ~(1 << digit)
                        out["probeEliminations"] += 1
                        changed = True
                        if _propagate(solver, d) is None:
                            out["contradiction"] = True
                            return out
            out["probeRounds"] += 1
            if not changed:
                break
        out["solved"] = all(V.singleton(m) for m in d)
        out["solvedCells"] = sum(V.singleton(m) for m in d)
    except V.BudgetExceeded:
        out["timedOut"] = True
    return out
