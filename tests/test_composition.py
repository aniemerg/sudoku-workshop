import copy
import json
from pathlib import Path
import unittest
from lab.composition import assess, assess_cages, metrics
from lab.engine import validate


def puzzle(clues):
    return {'grid': ['.'*9]*9, 'constraints': clues}


class CompositionTests(unittest.TestCase):
    def test_proper_crossing_and_overlap_are_different(self):
        p = puzzle([{'type':'renban','cells':['r1c1','r2c2']},
                    {'type':'whisper','cells':['r1c2','r2c1']},
                    {'type':'palindrome','cells':['r2c2','r1c1']}])
        m = metrics(p)
        self.assertEqual(m['properCrossings'], 2)
        self.assertEqual(m['overlappingSegments'], 1)
        self.assertEqual(m['junctionCells'], 2)
        self.assertFalse(assess(p)['withinBudget'])

    def test_regrouping_parity_does_not_evade_budget(self):
        cells = [f'r{r}c{c}' for r in (1,2) for c in range(1,8)]
        one = puzzle([{'type':'odd','cells':cells}])
        many = puzzle([{'type':'odd','cells':[c]} for c in cells])
        self.assertEqual(metrics(one), metrics(many))
        self.assertFalse(assess(one)['withinBudget'])

    def test_point_labels_are_not_cell_ink_or_givens(self):
        p = puzzle([{'type':'quadruple','cells':['r1c1','r1c2','r2c1','r2c2'],'digits':[1,1,3]},
                    {'type':'xv','cells':['r3c1','r3c2'],'sum':5}])
        self.assertEqual(metrics(p)['quadrupleDigits'], 3)
        self.assertEqual(metrics(p)['emptyCells'], 81)
        self.assertEqual(metrics(p)['smallMarks'], 2)
        self.assertEqual(metrics(p)['givenDigits'], 0)

    def test_new_paths_and_cage_exception_counted(self):
        p = puzzle([{'type':'diagonal','cells':[f'r{i}c{i}' for i in range(1,10)]},
                    {'type':'entropic','cells':['r1c4','r2c4','r3c4','r4c4']},
                    {'type':'nonrepeat','cells':['r9c8','r9c9']}])
        self.assertEqual(metrics(p)['longStrokes'], 2)
        self.assertEqual(metrics(p)['emptyCells'], 68)
        with self.assertRaises(ValueError):
            assess(p, {'longStrokes': {'limit':6}})
        reviewed = assess(p, {'longStrokes': {'limit':6, 'reason':'Repeated tile motif'}})
        self.assertEqual(reviewed['limits']['longStrokes'], 6)

    def test_authored_fills_count_without_inventing_rules_or_givens(self):
        p = puzzle([{'type':'odd','cells':['r1c1']}])
        p['appearance'] = {'cellColors': {'r1c1':'#Ffeedd', 'r1c2':'#ffeedd', 'r2c1':'#aaccaa'}}
        m = metrics(p)
        self.assertEqual(m['coloredCells'], 3)
        self.assertEqual(m['fillPaletteSize'], 2)
        self.assertEqual(m['emptyCells'], 78)
        self.assertEqual(m['givenDigits'], 0)
        self.assertEqual(m['smallMarks'], 1)
        self.assertEqual(m['conceptualFamilies'], 1)

    def test_rectangular_summed_parcels_with_distinct_adjacent_fills_pass(self):
        p = puzzle([{'id':'a','type':'killer','cells':['r1c1','r1c2','r2c1','r2c2'],'sum':10},
                    {'id':'b','type':'killer','cells':['r1c3','r2c3'],'sum':11}])
        p['appearance'] = {'cellColors': {cell: color for clue, color in zip(p['constraints'], ['#AABBCC','#DDEEFF']) for cell in clue['cells']}}
        p['design'] = {'compositionContract': {'cages': {'requireSums':True,'requireRectangles':True}}}
        self.assertTrue(assess_cages(p)['passesChecks'])
        self.assertTrue(assess(p)['withinBudget'])
        changed = copy.deepcopy(p)
        changed['constraints'][0]['cells'].remove('r2c2')
        del changed['appearance']['cellColors']['r2c2']
        self.assertEqual(assess_cages(changed)['errors'][0]['code'], 'nonrectangular-cages')

    def test_partial_and_multicolor_fills_cannot_masquerade_as_whole_cages(self):
        p = puzzle([{'id':'a','type':'killer','cells':['r1c1','r1c2','r1c3'],'sum':6}])
        p['appearance'] = {'cellColors': {'r1c1':'#AABBCC','r1c2':'#aabbcc','r9c9':'#abcdef'}}
        audit = assess_cages(p)
        self.assertEqual({i['code'] for i in audit['reviewFlags']}, {'partial-cage-fills','off-cage-fills'})
        p['appearance']['cellColors']['r1c3'] = '#ffeedd'
        del p['appearance']['cellColors']['r9c9']
        self.assertEqual(assess_cages(p)['reviewFlags'][0]['code'], 'multicolor-cage-fills')

    def test_adjacency_is_orthogonal_and_color_comparison_is_case_insensitive(self):
        p = puzzle([{'id':'a','type':'killer','cells':['r1c1','r1c2'],'sum':3},
                    {'id':'b','type':'killer','cells':['r2c3','r2c4'],'sum':7}])
        p['appearance'] = {'cellColors': {'r1c1':'#AABBCC','r1c2':'#AABBCC','r2c3':'#aabbcc','r2c4':'#aabbcc'}}
        self.assertTrue(assess_cages(p)['passesChecks'])  # Corner contact alone is not adjacency.
        p['constraints'][1]['cells'] = ['r2c2','r2c3']
        p['appearance']['cellColors'].pop('r2c4')
        p['appearance']['cellColors']['r2c2'] = '#aabbcc'
        self.assertEqual(assess_cages(p)['problems']['adjacentSameColorCages'], [['a','b']])

    def test_all_filled_preference_requires_explicit_reason_and_cannot_waive_other_defects(self):
        p = puzzle([{'id':'a','type':'killer','cells':['r1c1','r1c2'],'sum':3},
                    {'id':'b','type':'killer','cells':['r2c1','r2c2'],'sum':7}])
        p['appearance'] = {'cellColors': {'r1c1':'#aabbcc','r1c2':'#aabbcc'}}
        self.assertFalse(assess_cages(p)['passesChecks'])
        contract = {'exceptions': {'allCagesColored':'The unfilled foundation is a deliberate neutral base under the colored parcel.'}}
        audit = assess_cages(p, contract)
        self.assertTrue(audit['passesChecks'])
        self.assertEqual(audit['waivedFlags'][0]['code'], 'uncolored-cages')
        del p['appearance']['cellColors']['r1c2']
        self.assertFalse(assess_cages(p, contract)['passesChecks'])
        for invalid in ({'exceptions': {'allCagesColored':'  '}},
                        {'exceptions': {'missingSums':'The sums were redundant.'}},
                        {'requireSums':'yes'}, {'requireRectangles':1}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                assess_cages(p, invalid)

    def test_continuous_motif_exception_is_limited_to_named_pairs(self):
        p = puzzle([{'id':name,'type':'killer','cells':[f'r1c{c}',f'r2c{c}'],'sum':7}
                    for name,c in [('a',1),('b',2),('c',3)]])
        p['appearance'] = {'cellColors':{cell:'#DCE9D2' for cage in p['constraints'] for cell in cage['cells']}}
        contract = {'exceptions': {'sameColorAdjacency': [
            {'cageIds':['b','a'],'reason':'The two panes continue the same hanging leaf.'}]}}
        audit = assess_cages(p, contract)
        self.assertEqual(audit['reviewFlags'][0]['items'], [['b','c']])
        self.assertEqual(audit['waivedFlags'][0]['items'], [['a','b']])
        self.assertFalse(audit['passesChecks'])
        p['appearance']['cellColors'].update({'r1c3':'#F3D8C7','r2c3':'#F3D8C7'})
        self.assertTrue(assess_cages(p, contract)['passesChecks'])
        del p['appearance']['cellColors']['r2c1']
        self.assertIn('partial-cage-fills', [i['code'] for i in assess_cages(p, contract)['reviewFlags']])
        invalid_entries = [True, 'all green cages', [{}],
                           [{'cageIds':['a','missing'],'reason':'One leaf'}],
                           [{'cageIds':['a','a'],'reason':'One leaf'}],
                           [{'cageIds':['a','b'],'reason':' '}],
                           [{'cageIds':['a','b'],'reason':'Leaf'}, {'cageIds':['b','a'],'reason':'Leaf'}]]
        for entry in invalid_entries:
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                assess_cages(p, {'exceptions': {'sameColorAdjacency':entry}})

    def test_unsummed_cages_are_allowed_without_a_sum_contract(self):
        p = puzzle([{'id':'a','type':'nonrepeat','cells':['r1c1','r1c2','r2c1']}])
        self.assertTrue(assess_cages(p)['passesChecks'])
        for total in (None, True, 0, '6'):
            changed = copy.deepcopy(p)
            changed['constraints'][0].update(type='killer', sum=total)
            self.assertEqual(assess_cages(changed, {'requireSums':True})['errors'][0]['code'], 'missing-sums')
        self.assertTrue(assess_cages({'preview':p})['passesChecks'])

    def test_reasoned_off_cage_fill_exception_cannot_waive_other_cage_defects(self):
        p = puzzle([{'id':'a','type':'killer','cells':['r1c1','r1c2','r2c1','r2c2'],'sum':10},
                    {'id':'b','type':'killer','cells':['r1c3','r2c3'],'sum':11}])
        colors = {cell:color for cage,color in zip(p['constraints'],['#aabbcc','#ddeeff']) for cell in cage['cells']}
        colors['r9c9'] = '#eeddcc'
        p['appearance'] = {'cellColors':colors}
        contract = {'requireSums':True,'requireRectangles':True}
        self.assertEqual(assess_cages(p, contract)['reviewFlags'][0]['code'], 'off-cage-fills')
        contract['exceptions'] = {'offCageFills':'The isolated shaded cell identifies the already marked even endpoint of the stem.'}
        audit = assess_cages(p, contract)
        self.assertTrue(audit['passesChecks'])
        self.assertEqual([flag['code'] for flag in audit['waivedFlags']], ['off-cage-fills'])
        for defect in ('missing-sums','nonrectangular-cages','partial-cage-fills','same-color-adjacency','uncolored-cages'):
            with self.subTest(defect=defect):
                changed = copy.deepcopy(p)
                fills = changed['appearance']['cellColors']
                if defect == 'missing-sums':
                    changed['constraints'][0]['type'] = 'nonrepeat'
                    del changed['constraints'][0]['sum']
                elif defect == 'nonrectangular-cages':
                    changed['constraints'][0]['cells'].remove('r2c2')
                    del fills['r2c2']
                elif defect == 'partial-cage-fills':
                    del fills['r2c2']
                else:
                    for cell in changed['constraints'][1]['cells']:
                        if defect == 'same-color-adjacency': fills[cell] = '#aabbcc'
                        else: del fills[cell]
                audit = assess_cages(changed, contract)
                self.assertFalse(audit['passesChecks'])
                self.assertIn(defect, [flag['code'] for flag in audit['errors'] + audit['reviewFlags']])
                self.assertEqual([flag['code'] for flag in audit['waivedFlags']], ['off-cage-fills'])
        for invalid_reason in ('', '  ', True):
            with self.subTest(reason=invalid_reason), self.assertRaises(ValueError):
                assess_cages(p, {'exceptions': {'offCageFills':invalid_reason}})


if __name__ == '__main__':
    unittest.main()
