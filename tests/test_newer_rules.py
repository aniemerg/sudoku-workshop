"""Independent tuple oracles, bit-vector edge cases, and playable-board checks."""
import copy
import itertools
import random
import unittest
from unittest.mock import patch

try:
    import z3
except ImportError:  # the Z3 checks are optional
    z3 = None
from lab import _vendor_verifier as V
from lab.agent_board import new_session, apply_action, snapshot
from lab.engine import SUPPORTED, InvalidPuzzle, Model, Modular, Nabner, analyze, validate
from lab.construction_z3 import build_solver, verify, blocked_solution_check, digit_sum
from tests.test_engine import puzzle, SOLUTION


def clue(kind, cells, **extra):
    return {'id': 'feature', 'type': kind, 'cells': cells, **extra}


def oracle(masks, predicate):
    result = [0]*len(masks)
    for values in itertools.product(*[[v for v in range(1, 10) if m & (1 << v)] for m in masks]):
        if predicate(values):
            for i, v in enumerate(values): result[i] |= 1 << v
    return tuple(result)


class NewRuleTests(unittest.TestCase):
    def test_exact_twenty_types_and_shape_boundaries(self):
        self.assertEqual(len(SUPPORTED), 20)
        for kind, length, valid in [('nabner',1,False),('nabner',2,True),('nabner',5,True),('nabner',6,False),
                                    ('modular',2,False),('modular',3,True),('modular',9,True),
                                    ('zipper',2,False),('zipper',3,True),('zipper',4,False),('zipper',9,True)]:
            with self.subTest(kind=kind, length=length):
                self.assertEqual(validate(puzzle(constraints=[clue(kind,[f'r1c{i+1}' for i in range(length)])]))['ok'], valid)
        for kind in ('nabner','modular','zipper'):
            for cells in (['r1c1','r1c2','r1c1'], ['r1c1','r1c2','r1c4'], ['r0c1','r1c2','r1c3']):
                self.assertFalse(validate(puzzle(constraints=[clue(kind,cells)]))['ok'])
            self.assertFalse(validate(puzzle(constraints=[clue(kind,['r1c1','r1c2','r1c3'],sum=9)]))['ok'])
        path=[f'r{r}c{c}' for r in range(1,10) for c in (range(1,10) if r%2 else range(9,0,-1))]
        for kind in ('modular','zipper'):
            self.assertTrue(validate(puzzle(constraints=[clue(kind,path)]))['ok'])

    def test_nabner_global_pairs_and_five_cell_set(self):
        rule=Nabner(range(5),'test')
        odds=sum(1 << d for d in (1,3,5,7,9))
        self.assertEqual(rule.supports([V.ALL]*5), (odds,)*5)
        for values, expected in [([1,4,2],False),([2,4,2],False),([2,4,6,8],True),([1,3,5,7,9],True)]:
            self.assertEqual(Nabner(range(len(values)),'test').valid(values),expected)
            self.assertEqual(Nabner(range(len(values)),'test').valid(list(reversed(values))),expected)

    def test_nabner_supports_against_exhaustive_independent_oracle(self):
        rng=random.Random(18112026)
        for _ in range(120):
            length=rng.randrange(2,6)
            masks=[sum(1 << n for n in rng.sample(range(1,10),rng.randrange(1,5))) for _ in range(length)]
            expected=oracle(masks,lambda v:len(set(v))==len(v) and all(abs(a-b)>1 for a,b in itertools.combinations(v,2)))
            self.assertEqual(Nabner(range(length),'test').supports(masks),expected)

    def test_modular_periodic_classes_are_not_repeated_digits_or_entropy(self):
        for values, expected in [([7,8,9],True),([1,2,3,4,5,6],True),([1,5,9,7],True),
                                 ([1,2,3,5],False),([1,4,7],False),([1,2,3,1,2,3],True)]:
            self.assertEqual(Modular(range(len(values)),'test').valid(values),expected)
        rng=random.Random(18112027)
        for _ in range(120):
            length=rng.randrange(3,8)
            masks=[sum(1 << n for n in rng.sample(range(1,10),rng.randrange(1,4))) for _ in range(length)]
            expected=oracle(masks,lambda v:all(len({d%3 for d in v[i:i+3]})==3 for i in range(len(v)-2)))
            self.assertEqual(Modular(range(length),'test').supports(masks),expected)

    def test_zipper_compiler_pairs_path_positions_and_preserves_center(self):
        cells=['r1c1','r1c2','r1c3','r2c3','r3c3']
        p=puzzle(constraints=[clue('zipper',cells)])
        rules=[c for c in Model(p).constraints if len(c.cells)==3 and isinstance(c,V.Linear)]
        self.assertEqual(len(rules),2)
        for values, expected in [([1,2,5,3,4],True),([1,2,5,4,3],False),([4,3,8,5,4],True)]:
            full=[0]*81
            for c,v in zip(cells,values):full[V.cell(c)]=v
            self.assertEqual(all(rule.valid(full) for rule in rules),expected)
        # The paired sum, not a Euclidean midpoint or two equal halves, is enforced.
        self.assertTrue(all(2 in r.cells for r in rules))

    def test_direct_board_detects_new_rule_conflicts_without_an_oracle(self):
        cases=[('nabner',['r1c1','r1c2','r2c3'],[1,4,2],True),
               ('modular',['r1c1','r1c2','r1c3'],[7,8,9],False),
               ('modular',['r1c1','r2c1','r3c1'],[1,4,7],True),
               ('zipper',['r2c3','r3c4','r4c5'],[4,8,4],False),
               ('zipper',['r2c3','r3c4','r4c5'],[9,1,8],True)]
        with patch('lab.engine.analyze',side_effect=AssertionError('No search in board')):
            for kind,cells,values,bad in cases:
                p=puzzle(constraints=[clue(kind,cells)]);s=new_session(p,'direct-check')
                for c,v in zip(cells,values):s=apply_action(s,{'type':'place','cell':c,'digit':v})
                self.assertEqual(any(f['id']=='feature' for f in snapshot(s)['progress']['visibleConflicts']),bad)
        p=puzzle(constraints=[clue('zipper',['r1c1','r1c2','r1c3','r2c3','r3c3'])]);s=new_session(p,'partial-zipper')
        for c,v in [('r1c1',1),('r3c3',4),('r1c2',2),('r2c3',4)]:s=apply_action(s,{'type':'place','cell':c,'digit':v})
        self.assertTrue(any(f['id']=='feature' for f in snapshot(s)['progress']['visibleConflicts']))

    @unittest.skipIf(z3 is None, 'z3-solver is not installed')
    def test_repeated_zipper_digits_allowed_outside_shared_houses(self):
        p=puzzle(constraints=[clue('zipper',['r2c3','r3c4','r4c5'])])
        p['grid'][1]='..4......';p['grid'][2]='...8.....';p['grid'][3]='....4....'
        self.assertEqual(verify(p,seconds=10)['status'],'multiple')
        self.assertEqual(analyze(p,seconds=10)['status'],'multiple')

    @unittest.skipIf(z3 is None, 'z3-solver is not installed')
    def test_new_types_zero_budget_never_prove_uniqueness(self):
        for kind in ('nabner','modular','zipper'):
            p=puzzle(constraints=[clue(kind,['r1c1','r1c2','r1c3'])])
            self.assertEqual(analyze(p,seconds=0)['status'],'budget-exhausted')
            with patch('lab.construction_z3.build_solver',side_effect=AssertionError('No solve at zero')):
                self.assertEqual(verify(p,seconds=0)['status'],'budget-exhausted')
                self.assertEqual(blocked_solution_check(p,SOLUTION,seconds=0)['status'],'budget-exhausted')
        with self.assertRaises(ValueError):build_solver(p,seconds=0)


class IndependentZ3Tests(unittest.TestCase):
    @unittest.skipIf(z3 is None, 'z3-solver is not installed')
    def test_all_twenty_families_checked_against_fully_entered_csp(self):
        cases=[
          clue('thermo',['r1c1','r1c2']),clue('thermo',['r1c2','r1c1']),
          clue('killer',['r1c1','r1c2'],sum=3),clue('killer',['r1c1','r1c2'],sum=4),
          clue('renban',['r1c2','r1c3','r1c4']),clue('renban',['r1c1','r1c2','r2c3']),
          clue('whisper',['r1c7','r2c7']),clue('whisper',['r1c1','r1c2']),
          clue('arrow',['r1c2','r1c1'],bulb='r1c3'),clue('arrow',['r1c3','r1c2'],bulb='r1c4'),
          clue('kropki-white',['r1c1','r1c2']),clue('kropki-white',['r1c1','r2c1']),
          clue('kropki-black',['r1c1','r1c2']),clue('kropki-black',['r1c2','r1c3']),
          clue('palindrome',['r3c4','r4c5','r5c6']),clue('palindrome',['r3c4','r4c5','r5c5']),
          clue('odd',['r1c1']),clue('odd',['r1c2']),clue('even',['r1c2']),clue('even',['r1c1']),
          clue('xv',['r1c2','r1c3'],sum=5),clue('xv',['r1c1','r1c2'],sum=5),
          clue('quadruple',['r1c1','r1c2','r2c1','r2c2'],digits=[1,4]),
          clue('quadruple',['r1c1','r1c2','r2c1','r2c2'],digits=[1,1]),
          clue('diagonal',[f'r{i}c{i}' for i in range(1,10)]),
          clue('between',['r1c1','r1c2','r1c3']),clue('between',['r1c2','r1c1','r2c1']),
          clue('entropic',['r1c3','r2c3','r3c3']),clue('entropic',['r1c1','r1c2','r1c3']),
          clue('region-sum',['r3c3','r4c2','r5c2']),clue('region-sum',['r1c3','r1c4','r1c5']),
          clue('nonrepeat',['r1c1','r1c3']),clue('nonrepeat',['r1c1','r2c7']),
          clue('nabner',['r1c1','r2c1','r3c1']),clue('nabner',['r1c1','r2c1','r3c1','r4c1']),
          clue('modular',['r1c7','r1c8','r1c9']),clue('modular',['r1c1','r2c1','r3c1']),
          clue('zipper',['r1c1','r2c2','r2c1']),clue('zipper',['r1c1','r2c1','r2c2'])]
        self.assertEqual({c['type'] for c in cases},set(SUPPORTED))
        for c in cases:
            with self.subTest(kind=c['type'],cells=c['cells']):
                p=puzzle(SOLUTION,[c]);expected='unsatisfiable' if Model(p).validate(V.grid_values(SOLUTION)) else 'unique'
                self.assertEqual(verify(p,seconds=10)['status'],expected)
                self.assertEqual(analyze(p,seconds=10)['status'],expected)
        diagonal=puzzle(constraints=[clue('diagonal',[f'r{i}c{i}' for i in range(1,10)])])
        good=verify(diagonal,seconds=10,include_solutions=True)
        self.assertEqual(good['status'],'multiple')
        for rows in good['solutions']:
            self.assertEqual(Model(diagonal).validate(V.grid_values(rows)),[])

    @unittest.skipIf(z3 is None, 'z3-solver is not installed')
    def test_unsigned_modulo_and_widened_sum_ratio_arithmetic(self):
        self.assertEqual(z3.simplify(digit_sum([z3.BitVecVal(9,4)]*81)).as_long(),729)
        bads=[clue('arrow',['r3c3','r3c2'],bulb='r3c4'),
              clue('zipper',['r3c3','r3c4','r2c5']),
              clue('killer',['r1c1','r1c2','r1c3','r1c4'],sum=26)]
        for c in bads:self.assertEqual(verify(puzzle(SOLUTION,[c]),seconds=10)['status'],'unsatisfiable')
        swapped=[r.translate(str.maketrans('19','91')) for r in SOLUTION]
        self.assertEqual(verify(puzzle(swapped,[clue('kropki-black',['r1c1','r1c2'])]),seconds=10)['status'],'unsatisfiable')
        self.assertEqual(verify(puzzle(SOLUTION,[clue('modular',['r1c7','r1c8','r1c9'])]),seconds=10)['status'],'unique')

    @unittest.skipIf(z3 is None, 'z3-solver is not installed')
    def test_whole_grid_blocking_witness_validation_and_spoiler_opt_in(self):
        p=puzzle(SOLUTION);a=verify(p,seconds=10)
        self.assertEqual(a['status'],'unique');self.assertNotIn('solutions',a)
        self.assertEqual(blocked_solution_check(p,SOLUTION,seconds=10)['status'],'unique')
        wrong=SOLUTION.copy();wrong[0]='213456789'
        bad=blocked_solution_check(p,wrong,seconds=10)
        self.assertEqual(bad['status'],'invalid-witness');self.assertFalse(bad['uniquenessProved'])
        self.assertEqual(verify(puzzle(),seconds=10)['status'],'multiple')
        self.assertEqual(blocked_solution_check(puzzle(),SOLUTION,seconds=10)['status'],'multiple')
        self.assertEqual(verify(p,seconds=10,include_solutions=True)['solutions'],[SOLUTION])

    @unittest.skipIf(z3 is None, 'z3-solver is not installed')
    def test_unknown_after_witness_never_becomes_unique(self):
        def checker(solver,deadline):
            checker.calls+=1
            return solver.check() if checker.calls==1 else z3.unknown
        checker.calls=0
        with patch('lab.construction_z3._check',side_effect=checker):
            result=verify(puzzle(SOLUTION),seconds=10)
        self.assertEqual(result['status'],'budget-exhausted');self.assertEqual(result['solutionCountFound'],1)
        self.assertFalse(result['uniquenessProved']);self.assertNotIn('solutions',result)

    @unittest.skipIf(z3 is None, 'z3-solver is not installed')
    def test_unknown_and_answer_bearing_rules_fail_closed(self):
        for mutate in [lambda p:p['constraints'].append(clue('double-arrow',['r1c1','r1c2','r1c3'])),
                       lambda p:p.update(solution=SOLUTION)]:
            p=puzzle();mutate(p)
            with self.assertRaises(InvalidPuzzle):build_solver(p)
        for budget in (-1,float('nan'),float('inf'),True):
            with self.assertRaises(ValueError):verify(puzzle(),seconds=budget)


if __name__=='__main__':unittest.main()
