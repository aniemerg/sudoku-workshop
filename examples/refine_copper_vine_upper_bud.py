#!/usr/bin/env python3
"""One local thermometer repair to Copper Vine's recorded upper-leaf bottleneck.

The blind solve of Copper Vine (playtest/runs/atelier-easy-copper-vine-solve) was
clean but its step 23 needed an awkward argument. This script adds one clue aimed
at that step and saves the result as a new edition. The parent is never edited.
Answer-bearing analysis goes to separate SPOILERS files under work/.
The restricted constructor trace is a diagnostic, never a difficulty estimate.
"""
from pathlib import Path
import copy,hashlib,itertools,json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.engine import analyze,validate,Model
from lab.construction_policy import require_standard
from lab.agent_board import _rule_violations
from examples.witness import smt
from examples.build_copper_vine import elementary

PARENT='atelier-easy-copper-vine'
ID=PARENT+'-upper-bud'
SOURCE_RUN='playtest/runs/atelier-easy-copper-vine-solve'
OUT=ROOT/'work'/ID
CLUE={'id':'upper-bud','type':'thermo','cells':['r2c6','r1c6']}

def save(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')

def main():
 parent_path=ROOT/'designs'/f'{PARENT}.json';parent_bytes=parent_path.read_bytes()
 parent_sha=hashlib.sha256(parent_bytes).hexdigest();parent=json.loads(parent_bytes)
 parent_report=analyze(parent,seconds=10,max_nodes=200000)
 assert parent_report['status']=='unique'and parent_report['searchExhausted']
 original={'board':{f'r{r+1}c{c+1}':int(d)for r,row in enumerate(parent_report['solution'])for c,d in enumerate(row)}}
 assert original['board']['r2c6']<original['board']['r1c6']
 p=copy.deepcopy(parent);p['id']=ID;p['title']='Copper Vine · Upper Bud'
 p['constraints'].append(CLUE)
 p['appearance']['byClue'][CLUE['id']]={'color':p['appearance']['byClue']['copper-stem']['color']}
 p['rules'][1]='Digits strictly increase from the round bulb to the tip of each thermometer; steps need not be consecutive.'
 p['provenance']['refinementOf']=PARENT
 p['provenance']['refinementGenerator']='examples/refine_copper_vine_upper_bud.py'
 p['provenance']['refinementSummary']='One short thermometer inside an existing upper leaf addresses a recorded local handoff. Original cage geometry, totals, colors and all earlier marks are preserved.'
 p['design']['editionOf']=PARENT
 p['design']['compositionContract']['identity']='One rising copper stem, short black beads and pastel leaves, with one small copper bud inside an upper leaf.'
 p['design']['compositionContract']['clueRoles']='The long stem provides a generous opening. Short bead branches and leaf sums hand off locally; the upper bud makes the recorded top-leaf transition direct.'
 p['design']['compositionContract']['admissibleRepairs']='This separately identified edition adds one two-cell thermometer inside the existing upper leaf. No given digits, cage changes or new rule family.'
 p['design']['visualReview']={'status':'carried-forward-minor-edit'}
 assert validate(p)['ok'];policy=require_standard(p)
 path=ROOT/'designs'/f'{ID}.json';save(path,p);sha=hashlib.sha256(path.read_bytes()).hexdigest()

 report=analyze(p,seconds=10,max_nodes=200000)
 witness,independent=smt(p,seed=261129600,seconds=10)
 board={f'r{i//9+1}c{i%9+1}':d for i,d in enumerate(witness)}
 assert report['status']=='unique'and report['uniquenessProved']and report['searchExhausted']
 assert independent['status']=='unique'
 assert board==original['board']and not Model(p).validate(witness)and not _rule_violations(p,board)
 restricted=elementary(p)
 assert restricted['solvedCells']==81 and restricted['board']==board

 # These are the published blind route's Sudoku/pencil-mark candidates just
 # before its step23. The local comparison uses neither the witness nor r1c4.
 domains={'r1c5':[6,7,8],'r1c6':[2,7,8],'r2c6':[5,7,9]}
 before=[v for v in itertools.product(*domains.values())if len(set(v))==3 and sum(v)==19]
 after=[v for v in before if v[2]<v[1]]
 assert before==[(6,8,5),(8,2,9)]and after==[(6,8,5)]
 local={'sourceRun':SOURCE_RUN,'sourceStep':23,'cellOrder':list(domains),'domains':domains,'cageOnlyAssignments':before,'cageAndBudAssignments':after,'scope':'The same recorded local candidates now have one increasing19-cage assignment. This proof does not use the external r1c4 cell or branch beyond the cage.'}
 save(OUT/'construction-SPOILERS.json',{'puzzleId':ID,'designSha256':sha,'constructorOnly':True,'full':p,'solution':board,'board':board,'engineReport':report,'elementaryRoute':restricted,'elementaryRouteScope':'The unchanged restricted route still finishes81/81. It conservatively ignores the new short thermometer; the targeted local proof separately establishes how that clue removes the observed blind-test bottleneck. A fresh blind chronology remains required.','targetedLocalProof':local,'sameWitnessAs':PARENT})
 save(OUT/'proof.json',{'puzzleId':ID,'designSha256':sha,'cacheEntry':{'sha':sha,'status':'unique','seconds':10,'exhausted':True},'exactProof':{k:report[k]for k in ['status','uniquenessProved','searchExhausted','inputHash','engineVersion','statistics']},'independentProof':independent,'constructionPolicy':policy,'witnessPath':f'work/{ID}/construction-SPOILERS.json','sameWitnessAs':PARENT,'scope':'Exact mathematics only. Difficulty target remains unassessed for this edition; parent assessment does not transfer.'})
 save(OUT/'refinement-reason-SPOILERS.json',{'id':ID,'parentId':PARENT,'parentDesignSha256':parent_sha,'designSha256':sha,'sourceRun':SOURCE_RUN,'observedDifficulty':{'blindTester':4,'scale':'1–10','reveals':0,'wrong':0},'changes':[{'clue':CLUE,'target':'Step23: rejecting r2c6=9 by noticing that its valid19-cage pair exhausts the external cell r1c4.','reason':'The small bud makes r2c6 smaller than r1c6. It therefore rules out9 immediately, and the remaining recorded local19-cage assignments reduce directly to6/8/5. No external cell-emptying argument is needed.','alternativeConsidered':'A black dot cannot touch the witness5 at r2c6. A white dot to r3c6 would add another rule family; the short thermometer reuses the existing vocabulary inside one colored leaf.','localProof':local}],'preserved':['All12cage shapes,totals and whole fills','The main diagonal stem,even tip and9black dots','The complete solution','The original public puzzle and all its evidence'],'givensAdded':0,'expectedEffect':'Remove the named upper-leaf bottleneck with one local existing-rule clue. Other parts of the fresh route still require independent assessment.','scope':'Constructor repair hypothesis, not an independent difficulty or hint review.'})
 save(OUT/'visual-note.json',{'id':ID,'designSha256':sha,'status':'carried-forward-minor-edit','basis':'All cages, fills, prior marks and the main diagonal geometry are fixed. The two-cell copper bud fits entirely inside the existing upper leaf at r2c6–r1c6, away from its total at r1c5. It adds no rule family, crossing or newly occupied cage-free cell.','changedClues':['upper-bud'],'materialVisualChange':False,'scope':'Overall composition assessment carried forward. A targeted geometry/render spot-check concerns only the new bud; fresh mathematics and solve review are separate.'})
 assert parent_path.read_bytes()==parent_bytes
 print(json.dumps({'id':ID,'sha':sha,'CSP':report['status'],'exhausted':report['searchExhausted'],'Z3':independent['status'],'sameWitness':True,'restrictedSolved':restricted['solvedCells'],'localAssignmentsBefore':len(before),'localAssignmentsAfter':len(after)},indent=2))

if __name__=='__main__':main()
