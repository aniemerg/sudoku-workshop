"""Strict, answer-blind puzzle model and solver on top of the constraint core in _vendor_verifier.

Typed constraints are the executable rules. Prose, artwork, and solver search
statistics are not proofs of a human solving path or a difficulty rating.
"""
import copy
import functools
import hashlib
import itertools
import json
import math
import re
import time

from . import _vendor_verifier as V

VERSION = "workshop-csp-4"
SUPPORTED = ("thermo", "killer", "renban", "whisper", "arrow",
             "kropki-white", "kropki-black", "palindrome", "odd", "even",
             "xv", "quadruple", "diagonal", "between", "entropic", "region-sum", "nonrepeat",
             "nabner", "modular", "zipper")
TOP_KEYS = {"schemaVersion", "id", "title", "author", "kind", "rules", "grid",
            "constraints", "provenance", "design", "appearance"}
CELL = re.compile(r"r[1-9]c[1-9]$")
ANSWER_KEYS = {"solution", "solutions", "answer", "answers", "initialstate"}


class InvalidPuzzle(ValueError):
    """A puzzle could not be given complete, unambiguous executable semantics."""


def _integer(value):
    return type(value) is int


def box_segments(cells):
    """Split an ordered integer-cell path at every standard box boundary.

    A later visit to the same box is a new segment, not an aggregate by box.
    """
    segments = []
    for c in cells:
        if not segments or V.box(c) != V.box(segments[-1][-1]):
            segments.append([])
        segments[-1].append(c)
    return segments


def _hidden_answers(value, path="puzzle"):
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).lower() in ANSWER_KEYS:
                yield f"{path}.{key}: answer-bearing fields are not accepted"
            yield from _hidden_answers(child, path + "." + str(key))
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from _hidden_answers(child, f"{path}[{i}]")


def validate(puzzle):
    """Validate structure and supported semantics without attempting a solve."""
    errors, warnings = [], []
    if not isinstance(puzzle, dict):
        return {"ok": False, "errors": ["puzzle must be an object"], "warnings": [], "supported": list(SUPPORTED)}
    errors.extend(_hidden_answers(puzzle))
    unknown = set(puzzle) - TOP_KEYS
    if unknown:
        errors.append("Unsupported top-level fields: " + ", ".join(sorted(unknown)))
    if not _integer(puzzle.get("schemaVersion")) or puzzle["schemaVersion"] != 1:
        errors.append("schemaVersion must be the integer 1")
    for key in ("id", "title", "author"):
        if not isinstance(puzzle.get(key), str) or not puzzle[key].strip():
            errors.append(key + " must be a nonempty string")
    if puzzle.get("kind") not in ("reference", "draft", "exercise"):
        errors.append("kind must be reference, draft, or exercise")
    if not isinstance(puzzle.get("rules"), list) or any(not isinstance(x, str) for x in puzzle.get("rules", [])):
        errors.append("rules must be an array of strings")
    for key in ("provenance", "design"):
        if key in puzzle and not isinstance(puzzle[key], dict):
            errors.append(key + " must be an object")
    try:
        V.grid_values(puzzle.get("grid"))
    except V.Unsupported as exc:
        errors.append(str(exc))
    constraints = puzzle.get("constraints")
    if not isinstance(constraints, list):
        errors.append("constraints must be an array")
        constraints = []
    if len(constraints) > 256:
        errors.append("At most 256 constraints are supported per puzzle")
    seen = set()
    for i, con in enumerate(constraints):
        prefix = f"constraints[{i}]"
        if not isinstance(con, dict):
            errors.append(prefix + " must be an object")
            continue
        kind = con.get("type")
        if kind not in SUPPORTED:
            errors.append(prefix + ": unsupported type " + repr(kind))
            continue
        allowed = {"id", "type", "cells"} | ({"sum"} if kind in ("killer", "xv") else {"bulb"} if kind == "arrow" else {"difference"} if kind == "whisper" else {"digits"} if kind == "quadruple" else set())
        if set(con) - allowed:
            errors.append(prefix + ": unsupported fields " + ", ".join(sorted(set(con) - allowed)))
        clue_id = con.get("id")
        if not isinstance(clue_id, str) or not clue_id.strip():
            errors.append(prefix + ": id must be a nonempty string")
        elif clue_id in seen:
            errors.append(prefix + ": duplicate id " + clue_id)
        elif re.fullmatch(r"(?:row|column|box)-[1-9]", clue_id):
            errors.append(prefix + ": id is reserved for a standard sudoku house: " + clue_id)
        else:
            seen.add(clue_id)
        cells = con.get("cells")
        if not isinstance(cells, list) or not cells or any(not isinstance(c, str) or not CELL.fullmatch(c) for c in cells):
            errors.append(prefix + ": cells must be a nonempty array of r1c1 through r9c9 references")
            continue
        if len(set(cells)) != len(cells):
            errors.append(prefix + ": repeated cells are unsupported")
        if len(cells) > 81:
            errors.append(prefix + ": at most 81 cells are supported")
        if kind in ("thermo", "renban") and not 2 <= len(cells) <= 9:
            errors.append(prefix + ": " + kind + " needs 2–9 cells")
        if kind == "nonrepeat" and not 1 <= len(cells) <= 9:
            errors.append(prefix + ": a nonrepeating cage needs 1–9 cells")
        if kind in ("whisper", "palindrome") and len(cells) < 2:
            errors.append(prefix + ": " + kind + " needs at least two cells")
        if kind in ("between", "entropic") and len(cells) < 3:
            errors.append(prefix + ": " + kind + " needs at least three cells")
        if kind == "nabner" and not 2 <= len(cells) <= 5:
            errors.append(prefix + ": a nabner needs 2–5 distinct path cells")
        if kind == "modular" and len(cells) < 3:
            errors.append(prefix + ": a modular line needs at least three cells")
        if kind == "zipper" and (len(cells) < 3 or len(cells) % 2 != 1):
            errors.append(prefix + ": a zipper needs an odd number of at least three cells; even/free-total zippers are unsupported")
        if kind == "xv" and (not _integer(con.get("sum")) or con["sum"] not in (5, 10)):
            errors.append(prefix + ": an XV marker sum must be the integer 5 or 10")
        if kind == "quadruple":
            rows, columns = {V.cell(c)//9 for c in cells}, {V.cell(c)%9 for c in cells}
            if (len(cells) != 4 or len(rows) != 2 or len(columns) != 2
                    or max(rows)-min(rows) != 1 or max(columns)-min(columns) != 1
                    or {V.cell(c) for c in cells} != {r*9+c for r in rows for c in columns}):
                errors.append(prefix + ": a quadruple needs the four corners of one 2×2 square")
            digits = con.get("digits")
            if (not isinstance(digits, list) or not 1 <= len(digits) <= 4
                    or any(not _integer(d) or not 1 <= d <= 9 for d in digits)):
                errors.append(prefix + ": quadruple digits must be a list of one to four integer digits 1–9; repetitions specify multiplicity")
        if kind == "diagonal":
            indices = [V.cell(c) for c in cells]
            diagonals = [[r*9+r for r in range(9)], [r*9+8-r for r in range(9)]]
            if not any(indices == path or indices == path[::-1] for path in diagonals):
                errors.append(prefix + ": a diagonal needs all nine cells of the main or anti-diagonal in path order")
        if kind == "region-sum" and len(box_segments([V.cell(c) for c in cells])) < 2:
            errors.append(prefix + ": a region-sum line must cross at least one box boundary")
        if kind == "killer":
            n, total = len(cells), con.get("sum")
            if n > 9 or not _integer(total) or not n*(n+1)//2 <= total <= n*(19-n)//2:
                errors.append(prefix + ": sum is outside the possible range for a non-repeating cage of this size")
        if kind == "arrow":
            bulb = con.get("bulb")
            if not isinstance(bulb, str) or not CELL.fullmatch(bulb):
                errors.append(prefix + ": arrow needs one bulb cell")
            elif bulb in cells:
                errors.append(prefix + ": arrow cells are its shaft only; exclude the bulb")
            if len(cells) > 9:
                errors.append(prefix + ": a single-digit arrow cannot have more than nine positive shaft digits")
        if kind == "whisper" and (not _integer(con.get("difference", 5)) or not 1 <= con.get("difference", 5) <= 8):
            errors.append(prefix + ": difference must be an integer from 1 to 8 (default 5)")
        if kind.startswith("kropki-") or kind == "xv":
            if len(cells) != 2:
                errors.append(prefix + ": a dot or XV marker needs exactly two cells")
            elif abs(V.cell(cells[0])//9-V.cell(cells[1])//9) + abs(V.cell(cells[0])%9-V.cell(cells[1])%9) != 1:
                errors.append(prefix + ": dot or XV cells must be orthogonally adjacent")
        elif kind not in ("killer", "odd", "even", "quadruple", "nonrepeat"):
            path = ([con["bulb"]] if kind == "arrow" and isinstance(con.get("bulb"), str) and CELL.fullmatch(con["bulb"]) else []) + cells
            if any(max(abs(V.cell(a)//9-V.cell(b)//9), abs(V.cell(a)%9-V.cell(b)%9)) > 1 for a, b in zip(path, path[1:])):
                errors.append(prefix + ": each consecutive path cell must be horizontally, vertically, or diagonally adjacent; expand crossed cells explicitly")
    if "appearance" in puzzle:
        appearance = puzzle["appearance"]
        if not isinstance(appearance, dict) or set(appearance) - {"byClue", "cellColors"}:
            errors.append("appearance must be an object containing only byClue and cellColors")
        else:
            styles = appearance.get("byClue", {})
            if not isinstance(styles, dict):
                errors.append("appearance.byClue must map constraint IDs to color objects")
            else:
                for clue_id, style in styles.items():
                    if clue_id not in seen:
                        errors.append("appearance.byClue refers to unknown constraint " + str(clue_id))
                    if not isinstance(style, dict) or set(style) != {"color"} or not isinstance(style.get("color"), str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", style.get("color", "")):
                        errors.append("appearance.byClue." + str(clue_id) + " must contain exactly one six-digit hex color")
            fills = appearance.get("cellColors", {})
            if not isinstance(fills, dict):
                errors.append("appearance.cellColors must map cell references to six-digit hex colors")
            else:
                for cell, color in fills.items():
                    if not isinstance(cell, str) or not CELL.fullmatch(cell):
                        errors.append("appearance.cellColors refers to invalid cell " + str(cell))
                    if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
                        errors.append("appearance.cellColors." + str(cell) + " must be a six-digit hex color")
    warnings.append("Typed constraints are enforced. The engine cannot prove that prose rules or rendered artwork describe exactly the same puzzle.")
    return {"ok": not errors, "errors": errors, "warnings": warnings, "supported": list(SUPPORTED)}


class Parity(V.Constraint):
    """A parity mark constrains one cell, without introducing any adjacency rule."""
    def __init__(self, cell, parity, reason):
        super().__init__((cell,), reason)
        self.parity = parity
        self.mask = sum(1 << n for n in range(1, 10) if n % 2 == parity)

    def supports(self, domains):
        return [domains[self.cells[0]] & self.mask]

    def valid(self, values):
        return values[self.cells[0]] % 2 == self.parity


class Between(V.Constraint):
    """All interior digits lie strictly between the two endpoint digits.

    Conditional on the endpoints, interior cells are independent for this rule.
    Normal Sudoku houses separately enforce any required distinctness.
    """
    @functools.lru_cache(maxsize=4096)
    def calculate(self, masks):
        out = [0] * len(masks)
        for a in V.DIGITS[masks[0]]:
            for b in V.DIGITS[masks[-1]]:
                interval = sum(1 << d for d in range(min(a, b)+1, max(a, b)))
                middle = [m & interval for m in masks[1:-1]]
                if all(middle):
                    out[0] |= 1 << a
                    out[-1] |= 1 << b
                    for i, mask in enumerate(middle, 1):
                        out[i] |= mask
        return tuple(out)

    def supports(self, domains):
        return self.calculate(tuple(domains[c] for c in self.cells))

    def valid(self, values):
        lo, hi = sorted((values[self.cells[0]], values[self.cells[-1]]))
        return all(lo < values[c] < hi for c in self.cells[1:-1])


class Entropic(V.Constraint):
    """Every consecutive triple has one low, one middle and one high digit."""
    CATEGORY_MASKS = tuple(sum(1 << d for d in range(start, start+3)) for start in (1, 4, 7))

    @functools.lru_cache(maxsize=4096)
    def calculate(self, masks):
        out = [0] * len(masks)
        # Overlapping triples force the three-category order to repeat. There
        # are only six orders regardless of line length; no digit search occurs.
        for order in itertools.permutations(self.CATEGORY_MASKS):
            restricted = [m & order[i % 3] for i, m in enumerate(masks)]
            if all(restricted):
                for i, mask in enumerate(restricted):
                    out[i] |= mask
        return tuple(out)

    def supports(self, domains):
        return self.calculate(tuple(domains[c] for c in self.cells))

    def valid(self, values):
        categories = [(values[c]-1)//3 for c in self.cells]
        return all(len(set(categories[i:i+3])) == 3 for i in range(len(categories)-2))


class Modular(Entropic):
    """Every overlapping triple contains each residue modulo three once."""
    CATEGORY_MASKS = tuple(sum(1 << d for d in range(1, 10) if d % 3 == residue) for residue in range(3))

    def valid(self, values):
        residues = [values[c] % 3 for c in self.cells]
        return all(len(set(residues[i:i+3])) == 3 for i in range(len(residues)-2))


class Nabner(V.Constraint):
    """Every pair, however far apart on the path, differs by at least two."""
    @staticmethod
    @functools.lru_cache(maxsize=4)
    def tuples(length):
        sets = [digits for digits in itertools.combinations(range(1, 10), length)
                if all(b-a > 1 for a, b in zip(digits, digits[1:]))]
        return tuple(order for digits in sets for order in itertools.permutations(digits))

    @functools.lru_cache(maxsize=4096)
    def calculate(self, masks):
        out = [0] * len(masks)
        for values in self.tuples(len(masks)):
            if all(mask & (1 << value) for mask, value in zip(masks, values)):
                for i, value in enumerate(values):
                    out[i] |= 1 << value
        return tuple(out)

    def supports(self, domains):
        return self.calculate(tuple(domains[c] for c in self.cells))

    def valid(self, values):
        return all(abs(values[a]-values[b]) >= 2 for a, b in itertools.combinations(self.cells, 2))


class RegionSum(V.Constraint):
    """All maximal contiguous box visits have the same (unlabelled) sum."""
    def __init__(self, cells, reason):
        super().__init__(cells, reason)
        self.segments = tuple(tuple(s) for s in box_segments(cells))
        self.lengths = tuple(map(len, self.segments))

    @functools.lru_cache(maxsize=4096)
    def calculate(self, masks):
        data, offset = [], 0
        for length in self.lengths:
            local = masks[offset:offset+length]
            prefix = [{0}]
            for mask in local:
                prefix.append({a+b for a in prefix[-1] for b in V.DIGITS[mask]})
            suffix = [None] * (length+1)
            suffix[-1] = {0}
            for i in range(length-1, -1, -1):
                suffix[i] = {a+b for a in V.DIGITS[local[i]] for b in suffix[i+1]}
            data.append((local, prefix, suffix))
            offset += length
        common = set.intersection(*(prefix[-1] for _, prefix, _ in data))
        if not common:
            return tuple(0 for _ in masks)
        out = []
        for local, prefix, suffix in data:
            for i, mask in enumerate(local):
                other_sums = {a+b for a in prefix[i] for b in suffix[i+1]}
                out.append(sum(1 << value for value in V.DIGITS[mask]
                               if any(total-value in other_sums for total in common)))
        return tuple(out)

    def supports(self, domains):
        return self.calculate(tuple(domains[c] for c in self.cells))

    def valid(self, values):
        return len({sum(values[c] for c in segment) for segment in self.segments}) == 1


class Model(V.Model):
    """Compile canonical typed rules directly, without inference from colors."""
    def __init__(self, puzzle):
        self.puzzle = puzzle
        self.givens = V.grid_values(puzzle["grid"])
        self.domains = [1 << v if v else V.ALL for v in self.givens]
        self.constraints, self.constraint_ids = [], {}
        for r in range(9):
            self.add_rule(V.Different([r*9+c for c in range(9)], f"Row {r+1} contains 1–9 once each", True), f"row-{r+1}")
        for c in range(9):
            self.add_rule(V.Different([r*9+c for r in range(9)], f"Column {c+1} contains 1–9 once each", True), f"column-{c+1}")
        for br in range(3):
            for bc in range(3):
                n = br*3+bc+1
                self.add_rule(V.Different([(br*3+r)*9+bc*3+c for r in range(3) for c in range(3)], f"Box {n} contains 1–9 once each", True), f"box-{n}")
        for con in puzzle["constraints"]:
            kind, clue_id = con["type"], con["id"]
            cells = [V.cell(c) for c in con["cells"]]
            def add(rule):
                self.add_rule(rule, clue_id)
            if kind in ("odd", "even"):
                for c in cells:
                    add(Parity(c, 1 if kind == "odd" else 0, f"{clue_id}: marked cell is {kind}"))
            elif kind == "killer":
                add(V.DistinctSum(cells, con["sum"], f"{clue_id}: distinct cage digits sum to {con['sum']}"))
            elif kind == "nonrepeat":
                add(V.Different(cells, f"{clue_id}: unsummed cage digits do not repeat"))
            elif kind == "renban":
                add(V.Renban(cells, f"{clue_id}: non-repeating consecutive set in any order"))
            elif kind == "nabner":
                add(Nabner(cells, f"{clue_id}: every pair of line digits is different and nonconsecutive"))
            elif kind == "modular":
                add(Modular(cells, f"{clue_id}: every consecutive triple has one digit from each residue group 1/4/7, 2/5/8 and 3/6/9"))
            elif kind == "zipper":
                middle = len(cells)//2
                for i in range(middle):
                    add(V.Linear([cells[i], cells[-1-i], cells[middle]], [1, 1, -1], 0,
                                 f"{clue_id}: the pair {middle-i} positions from the center sums to its digit"))
            elif kind == "arrow":
                add(V.Linear([V.cell(con["bulb"])] + cells, [1] + [-1]*len(cells), 0, f"{clue_id}: shaft sum equals the circle digit"))
            elif kind == "palindrome":
                for a, b in zip(cells[:len(cells)//2], reversed(cells)):
                    add(V.Pair(a, b, lambda x, y: x == y, f"{clue_id}: opposite positions on the palindrome are equal"))
            elif kind == "xv":
                total = con["sum"]
                add(V.Pair(*cells, lambda x, y, total=total: x+y == total,
                           f"{clue_id}: {'V' if total == 5 else 'X'} neighbors sum to {total}; unmarked borders have no restriction"))
            elif kind == "quadruple":
                add(V.Quadruple(cells, con["digits"], f"{clue_id}: surrounding four cells contain the listed digits with multiplicity"))
            elif kind == "diagonal":
                add(V.Different(cells, f"{clue_id}: marked diagonal contains 1–9 once each", True))
            elif kind == "between":
                add(Between(cells, f"{clue_id}: every interior digit lies strictly between the endpoint digits"))
            elif kind == "entropic":
                add(Entropic(cells, f"{clue_id}: every consecutive triple contains one digit from each of 1–3, 4–6 and 7–9"))
            elif kind == "region-sum":
                add(RegionSum(cells, f"{clue_id}: box boundaries divide the line into equal-sum segments; reentry makes a new segment"))
            elif kind.startswith("kropki-"):
                white = kind == "kropki-white"
                predicate = (lambda x, y: abs(x-y) == 1) if white else (lambda x, y: max(x, y) == 2*min(x, y))
                add(V.Pair(*cells, predicate, f"{clue_id}: " + ("white-dot digits are consecutive" if white else "black-dot digits have ratio 1:2")))
            else:
                difference = con.get("difference", 5)
                predicate = (lambda x, y: x < y) if kind == "thermo" else (lambda x, y, d=difference: abs(x-y) >= d)
                reason = "strictly increases from bulb to tip" if kind == "thermo" else f"neighbors differ by at least {difference}"
                for a, b in zip(cells, cells[1:]):
                    add(V.Pair(a, b, predicate, f"{clue_id}: {reason}"))
        self.peers = [set() for _ in range(81)]
        for con in self.constraints:
            if isinstance(con, (V.Different, V.DistinctSum, V.Renban, Nabner)):
                for c in con.cells:
                    self.peers[c].update(set(con.cells)-{c})

    def add_rule(self, con, clue_id):
        self.constraints.append(con)
        self.constraint_ids[id(con)] = clue_id


class Solver(V.Solver):
    def propagate(self, domains, trace=None):
        changed = True
        while changed:
            self.budget()
            changed = False
            self.stats["propagationPasses"] += 1
            for con in self.model.constraints:
                self.budget()
                supported = con.supports(domains)
                for c, mask in zip(con.cells, supported):
                    before, after = domains[c], domains[c] & mask
                    if not after:
                        raise V.Contradiction(con.reason)
                    if before != after:
                        self.stats["candidateEliminations"] += len(V.DIGITS[before])-len(V.DIGITS[after])
                        domains[c], changed = after, True
                        if trace is not None:
                            trace.append({"id": len(trace)+1, "cell": V.ref(c), "before": list(V.DIGITS[before]),
                                          "after": list(V.DIGITS[after]), "reason": con.reason,
                                          "constraintId": self.model.constraint_ids[id(con)],
                                          "relatedCells": [V.ref(x) for x in con.cells],
                                          "kind": "propagation"})
        return domains

    def search(self, domains, limit, depth=0):
        if self.stats["nodes"] >= self.max_nodes:
            raise V.BudgetExceeded()
        return super().search(domains, limit, depth)


def _budget(seconds, max_nodes):
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)) or not math.isfinite(seconds) or seconds < 0 or seconds > 120:
        raise ValueError("seconds must be a finite number between 0 and 120")
    if not _integer(max_nodes) or not 0 <= max_nodes <= 10000000:
        raise ValueError("max_nodes must be an integer between 0 and 10000000")


def _model(puzzle):
    review = validate(puzzle)
    if not review["ok"]:
        raise InvalidPuzzle("; ".join(review["errors"]))
    return Model(puzzle), review


def analyze(puzzle, seconds=5, max_nodes=100000):
    """Enumerate up to two solutions; uniqueness requires exhausting alternatives."""
    _budget(seconds, max_nodes)
    model, review = _model(puzzle)
    solver = Solver(model, seconds=seconds, max_nodes=max_nodes)
    result = solver.solve(limit=2)
    result.update({"engineVersion": VERSION, "puzzleId": puzzle["id"],
                   "inputHash": hashlib.sha256(json.dumps(puzzle, sort_keys=True, separators=(",", ":")).encode()).hexdigest(),
                   "validation": review, "scope": "Exact constraint search; root trace is machine propagation, not a human difficulty grade.",
                   "initialDomains": {V.ref(i): list(V.DIGITS[m]) for i, m in enumerate(model.domains)}})
    result["steps"] = result["rootPropagation"]["trace"]
    # Partial root propagation is still replayable when the budget or a
    # contradiction interrupted its final pass.
    domains = copy.deepcopy(result["initialDomains"])
    for step in result["steps"]:
        domains[step["cell"]] = step["after"]
    result["rootDomains"] = domains
    result["rootPropagation"]["candidates"] = domains
    result["rootPropagation"]["solvedCells"] = sum(len(v) == 1 for v in domains.values())
    result["rootPropagation"]["complete"] = solver.root_domains is not None
    if result["solutions"]:
        result["solution"] = result["solutions"][0]
    result["metrics"] = {"givens": sum(bool(x) for x in model.givens), "clues": len(puzzle["constraints"]),
                         "constraintFamilies": sorted({c["type"] for c in puzzle["constraints"]}),
                         "rootEliminations": sum(len(s["before"])-len(s["after"]) for s in result["steps"]),
                         "rootSteps": len(result["steps"])}
    return result


def check_claim(puzzle, cell, digit, assumptions=None, seconds=5, max_nodes=100000):
    """Test 'cell = digit' by searching for a counterexample, with non-vacuity."""
    _budget(seconds, max_nodes)
    model, _ = _model(puzzle)
    if not isinstance(cell, str) or not CELL.fullmatch(cell) or not _integer(digit) or not 1 <= digit <= 9:
        raise ValueError("Claim needs a cell reference and an integer digit 1–9")
    assumptions = {} if assumptions is None else assumptions
    if not isinstance(assumptions, dict):
        raise ValueError("assumptions must map cell references to digits")
    for c, d in assumptions.items():
        if not isinstance(c, str) or not CELL.fullmatch(c) or not _integer(d) or not 1 <= d <= 9:
            raise ValueError("Each assumption needs a cell reference and an integer digit 1–9")
    start = time.monotonic()
    given = [{"cell": c, "value": d} for c, d in assumptions.items()]
    base = Solver(model, seconds=seconds/2, max_nodes=max_nodes).solve(1, given)
    result = {"cell": cell, "digit": digit, "assumptions": assumptions,
              "baseSatisfiable": bool(base["solutionCountFound"]), "baseStatus": base["status"],
              "status": "unresolved", "counterexample": None,
              "scope": "Entailment checks the conclusion against all modeled solutions under the assumptions. It does not certify a prose explanation or a local human deduction."}
    if base["status"] == "unsatisfiable":
        result["status"] = "inconsistent-assumptions"
        return result
    counter = Solver(model, seconds=max(0, seconds-(time.monotonic()-start)), max_nodes=max_nodes).solve(1, given + [{"cell": cell, "notValue": digit}])
    result["counterexampleStatus"] = counter["status"]
    if counter["solutionCountFound"]:
        result["status"] = "refuted"
        result["counterexample"] = counter["solutions"][0]
        result["baseSatisfiable"] = True
    elif counter["status"] == "unsatisfiable" and result["baseSatisfiable"]:
        result["status"] = "entailed"
    result["elapsedSeconds"] = round(time.monotonic()-start, 6)
    return result


def ablation(puzzle, seconds=10, max_nodes=20000, max_clues=32):
    """Remove each typed clue in turn; this is clue necessity, not quality."""
    _budget(seconds, max_nodes)
    _model(puzzle)
    if not _integer(max_clues) or not 0 <= max_clues <= 256:
        raise ValueError("max_clues must be an integer between 0 and 256")
    start = time.monotonic()
    deadline = start + seconds
    base = analyze(puzzle, seconds=min(2, seconds/2), max_nodes=max_nodes)
    rows = []
    for i, clue in enumerate(puzzle["constraints"][:max_clues]):
        remaining_seconds = deadline - time.monotonic()
        if remaining_seconds <= 0:
            break
        child = copy.deepcopy(puzzle)
        child["constraints"].pop(i)
        if "appearance" in child:
            child["appearance"].get("byClue", {}).pop(clue["id"], None)
        result = analyze(child, seconds=min(1, remaining_seconds), max_nodes=max_nodes)
        label = "redundant-for-uniqueness" if base["status"] == "unique" and result["status"] == "unique" else "necessary-for-uniqueness" if base["status"] == "unique" and result["status"] == "multiple" else "unresolved"
        rows.append({"clueId": clue["id"], "type": clue["type"], "status": result["status"],
                     "classification": label, "solutionCountFound": result["solutionCountFound"],
                     "elapsedSeconds": result["elapsedSeconds"]})
    return {"baselineStatus": base["status"], "results": rows,
            "tested": len(rows), "remaining": max(0, len(puzzle["constraints"])-len(rows)),
            "truncated": len(rows) < len(puzzle["constraints"]),
            "elapsedSeconds": round(time.monotonic()-start, 6),
            "scope": "Single-clue removal tests only typed constraints, not givens. Redundancy does not imply a clue lacks pedagogical or visual value. One total time budget, with at most one second per removed clue; untested clues are reported."}
