import contextlib
import copy
import io
import hashlib
import json
import pathlib
import unittest

from lab.engine import InvalidPuzzle, Model, Parity, ablation, analyze, check_claim, validate
from lab import _vendor_verifier as V


SOLUTION = [''.join(str((r*3+r//3+c)%9+1) for c in range(9)) for r in range(9)]


def puzzle(grid=None, constraints=None):
    return {"schemaVersion": 1, "id": "synthetic", "title": "Synthetic test",
            "author": "Test suite", "kind": "exercise", "rules": ["Standard sudoku plus typed clues."],
            "grid": grid or ["........."]*9, "constraints": constraints or []}


class EngineTests(unittest.TestCase):
    def test_parity_marks_filter_each_cell_independently(self):
        for parity in (0, 1):
            mark = Parity(0, parity, "oracle")
            for mask in range(2, 1024, 2):
                expected = sum(1 << n for n in range(1, 10) if mask & (1 << n) and n % 2 == parity)
                self.assertEqual(mark.supports([mask]), [expected])
        p = puzzle(SOLUTION, [{"id": "odd", "type": "odd", "cells": ["r1c1", "r9c8"]}])
        self.assertTrue(validate(p)["ok"])  # Far-apart parity marks are not a path.
        self.assertEqual(analyze(p)["status"], "unique")
        p["constraints"][0]["type"] = "even"
        self.assertEqual(analyze(p)["status"], "unsatisfiable")

    def test_appearance_is_strict_metadata_and_never_changes_logic(self):
        clue = {"id": "a", "type": "thermo", "cells": ["r1c1", "r1c2"]}
        p = puzzle(SOLUTION, [clue])
        plain = analyze(p)
        p["appearance"] = {"byClue": {"a": {"color": "#9B6B43"}},
                           "cellColors": {"r1c1": "#e6e7eb", "r9c9": "#aBcDeF"}}
        colored = analyze(p)
        self.assertEqual(colored["solution"], plain["solution"])
        self.assertEqual(colored["steps"], plain["steps"])
        self.assertEqual(ablation(p, seconds=1)["tested"], 1)
        for appearance in ({"byClue":{"unknown":{"color":"#112233"}}},
                           {"byClue":{"a":{"color":"url(https://example.com)"}}},
                           {"byClue":{"a":{"color":"#123456","meaning":"odd"}}},
                           {"background":"#ffffff"}, {"byClue":[]},
                           {"cellColors": []}, {"cellColors": None},
                           {"cellColors": {"r0c1": "#112233"}},
                           {"cellColors": {"r1c10": "#112233"}},
                           {"cellColors": {"r1c1": "red"}},
                           {"cellColors": {"r1c1": "#123"}},
                           {"cellColors": {"r1c1": {"color": "#112233"}}},
                           {"cellColors": {"r1c1": "url(https://example.com)"}}):
            p["appearance"] = appearance
            self.assertFalse(validate(p)["ok"], appearance)

    def test_independent_small_domain_oracle(self):
        # 600 exhaustive small-domain comparisons against independent tuple
        # enumeration, plus solver and constraint regression fixtures.
        with contextlib.redirect_stdout(io.StringIO()) as output:
            V.self_test()
        self.assertIn('"supportOracleComparisons": 600', output.getvalue())

    def test_unique_requires_exhaustion(self):
        grid = SOLUTION.copy()
        grid[0] = "." + grid[0][1:]
        report = analyze(puzzle(grid))
        self.assertEqual(report["status"], "unique")
        self.assertTrue(report["searchExhausted"])
        self.assertTrue(report["uniquenessProved"])
        self.assertEqual(report["solution"], SOLUTION)

    def test_multiple_means_two_actual_solutions(self):
        report = analyze(puzzle(), seconds=10)
        self.assertEqual(report["status"], "multiple")
        self.assertEqual(len(report["solutions"]), 2)
        self.assertNotEqual(*report["solutions"])
        self.assertFalse(report["uniquenessProved"])
        for solution in report["solutions"]:
            self.assertEqual(Model(puzzle()).validate(V.grid_values(solution)), [])

    def test_impossible_givens(self):
        grid = ["11......."]+["........."]*8
        report = analyze(puzzle(grid))
        self.assertEqual(report["status"], "unsatisfiable")
        self.assertEqual(report["solutionCountFound"], 0)
        self.assertFalse(report["uniquenessProved"])

    def test_budget_never_claims_uniqueness(self):
        for args in ({"seconds": 0}, {"max_nodes": 0}):
            with self.subTest(args=args):
                report = analyze(puzzle(SOLUTION), **args)
                self.assertEqual(report["status"], "budget-exhausted")
                self.assertFalse(report["uniquenessProved"])

    def test_root_trace_replays_exactly(self):
        report = analyze(puzzle(constraints=[{"id": "long-thermo", "type": "thermo", "cells": [f"r1c{i}" for i in range(1, 10)]}]))
        state = copy.deepcopy(report["initialDomains"])
        for step in report["steps"]:
            self.assertEqual(state[step["cell"]], step["before"])
            self.assertLess(set(step["after"]), set(step["before"]))
            self.assertIn(step["cell"], step["relatedCells"])
            state[step["cell"]] = step["after"]
        self.assertEqual(state, report["rootDomains"])
        self.assertEqual([state[f"r1c{i}"] for i in range(1, 10)], [[i] for i in range(1, 10)])

    def test_typo_and_unmodeled_rules_fail_closed(self):
        variants = []
        unknown = puzzle(); unknown["diagonal"] = True; variants.append(unknown)
        unknown = puzzle(); unknown["constraints"] = [{"id": "x", "type": "whispers", "cells": ["r1c1", "r1c2"]}]; variants.append(unknown)
        unknown = puzzle(); unknown["constraints"] = [{"id": "x", "type": "killer", "cells": ["r1c1"], "sum": 5, "unique": False}]; variants.append(unknown)
        unknown = puzzle(); unknown["provenance"] = {"nested": {"solution": SOLUTION}}; variants.append(unknown)
        for p in variants:
            self.assertFalse(validate(p)["ok"])
            with self.assertRaises(InvalidPuzzle):
                analyze(p)

    def test_invalid_constraint_inputs(self):
        clues = [
            {"id": "x", "type": "thermo", "cells": ["r1c1", "r1c1"]},
            {"id": "x", "type": "killer", "cells": ["r1c1", "r1c2"], "sum": 2},
            {"id": "x", "type": "killer", "cells": ["r1c1"], "sum": True},
            {"id": "x", "type": "arrow", "cells": ["r1c1", "r1c2"], "bulb": "r1c1"},
            {"id": "x", "type": "kropki-black", "cells": ["r1c1", "r2c2"]},
            {"id": "x", "type": "whisper", "cells": ["r1c1", "r1c2"], "difference": 9},
            {"id": "x", "type": "renban", "cells": ["r0c1", "r1c2"]},
            {"id": "x", "type": "thermo", "cells": ["r1c1", "r1c3"]},
            {"id": "x", "type": "arrow", "bulb": "r1c1", "cells": ["r1c3", "r2c3"]},
            {"id": "row-1", "type": "thermo", "cells": ["r1c1", "r1c2"]},
        ]
        for con in clues:
            with self.subTest(con=con):
                self.assertFalse(validate(puzzle(constraints=[con]))["ok"])
        clue = {"id": "duplicate", "type": "thermo", "cells": ["r1c1", "r1c2"]}
        self.assertFalse(validate(puzzle(constraints=[clue, clue]))["ok"])

    def test_canonical_semantics_for_every_family(self):
        cases = [
            ({"type": "thermo", "cells": ["r1c1", "r1c2"]}, [1, 2], True),
            ({"type": "killer", "cells": ["r1c1", "r1c2"], "sum": 4}, [2, 2], False),
            ({"type": "renban", "cells": ["r1c1", "r1c2", "r1c3"]}, [4, 2, 3], True),
            ({"type": "whisper", "cells": ["r1c1", "r1c2"]}, [4, 8], False),
            ({"type": "whisper", "cells": ["r1c1", "r1c2"], "difference": 4}, [4, 8], True),
            ({"type": "arrow", "bulb": "r1c1", "cells": ["r1c2", "r1c3"]}, [4, 2, 2], True),
            ({"type": "kropki-white", "cells": ["r1c1", "r1c2"]}, [8, 9], True),
            ({"type": "kropki-black", "cells": ["r1c1", "r1c2"]}, [3, 6], True),
            ({"type": "palindrome", "cells": ["r1c1", "r1c2", "r2c4"]}, [3, 8], True),
        ]
        for con, values, expected in cases:
            with self.subTest(con=con):
                con = {"id": "rule", **con}
                model = Model(puzzle(constraints=[con]))
                digits = [1]*81
                for i, value in enumerate(values):
                    digits[i] = value
                if con["type"] == "palindrome":
                    digits[V.cell("r2c4")] = 3
                self.assertEqual(all(rule.valid(digits) for rule in model.constraints[27:]), expected)

    def test_missing_kropki_dots_have_no_negative_rule(self):
        con = {"id": "white", "type": "kropki-white", "cells": ["r1c1", "r1c2"]}
        report = analyze(puzzle(SOLUTION, [con]))
        self.assertEqual(report["status"], "unique")

    def test_claim_entailment_refutation_and_nonvacuity(self):
        p = puzzle(SOLUTION)
        self.assertEqual(check_claim(p, "r1c1", 1)["status"], "entailed")
        result = check_claim(p, "r1c1", 2)
        self.assertEqual(result["status"], "refuted")
        self.assertEqual(result["counterexample"], SOLUTION)
        self.assertEqual(check_claim(p, "r1c1", 1, {"r1c2": 1})["status"], "inconsistent-assumptions")
        self.assertEqual(check_claim(p, "r1c1", 1, seconds=0)["status"], "unresolved")

    def test_ablation_uses_total_budget_and_reports_truncation(self):
        con = {"id": "extra", "type": "thermo", "cells": ["r1c1", "r1c2"]}
        report = ablation(puzzle(SOLUTION, [con]), seconds=2)
        self.assertEqual(report["results"][0]["classification"], "redundant-for-uniqueness")
        self.assertFalse(report["truncated"])
        self.assertEqual(ablation(puzzle(SOLUTION, [con]), seconds=0)["remaining"], 1)
        self.assertTrue(ablation(puzzle(SOLUTION, [con]), max_clues=0)["truncated"])


if __name__ == "__main__":
    unittest.main()
