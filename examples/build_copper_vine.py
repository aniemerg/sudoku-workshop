#!/usr/bin/env python3
"""A generous visible stem opening, followed by a deliberately local route.

The elementary diagnostic is a constructor filter, not a human difficulty rating.
It uses no answer, search, multi-cage subtraction or global inventory propagation.
"""
from pathlib import Path
import sys,json,copy,itertools,argparse
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.engine import analyze,validate
from lab.construction_policy import require_standard
from examples.witness import solver_for
from lab import _vendor_verifier as V
import z3
OUT=ROOT/'work/atelier-easy-copper-vine'
def cs(s):return [f'r{x[0]}c{x[1]}' for x in s.split()]
def save(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
STEM=cs('91 82 73 64 55 46 37 28')
BRANCHES=[cs('28 29 39 49'),cs('64 65 66'),cs('73 74 84'),cs('46 47 57')]
SHAPES=['18 19 28 29','36 37 46','47 48 57 58','54 55 64 65','66 67 77','73 74 83','84 94 95','81 82 91 92','12 22 23','32 33 43','51 61 62','15 16 26']
TOTALS={1:20,3:15,5:8,7:12,8:20,9:6,10:24}
def skeleton():
 clues=[{'id':'copper-stem','type':'thermo','cells':STEM},{'id':'even-tip','type':'even','cells':['r2c8']}]
 for n,path in enumerate(BRANCHES,1):
  for j,(a,b) in enumerate(zip(path,path[1:]),1):clues.append({'id':f'bead-branch-{n}-{j}','type':'kropki-black','cells':[a,b]})
 for i,shape in enumerate(SHAPES,1):clues.append({'id':f'leaf-{i}','type':'nonrepeat','cells':cs(shape)})
 palette=['#E8D9B8','#D9E5CB','#CDDDE3','#E9CCD0','#DCD2E7'];occupied={};colors=[];fills={}
 for n,cage in enumerate([c for c in clues if c['type']=='nonrepeat']):
  adjacent=set()
  for ce in cage['cells']:
   r,c=int(ce[1]),int(ce[3])
   for dr,dc in [(1,0),(-1,0),(0,1),(0,-1)]:
    other=f'r{r+dr}c{c+dc}'
    if other in occupied:adjacent.add(colors[occupied[other]])
  col=next(palette[(n+j)%5]for j in range(5)if palette[(n+j)%5]not in adjacent);colors.append(col)
  for ce in cage['cells']:occupied[ce]=n;fills[ce]=col
 return {'schemaVersion':1,'id':'atelier-easy-copper-vine','title':'Copper Vine','author':'Sudoku Workshop','kind':'draft','grid':['.........']*9,'constraints':clues,'rules':['Normal Sudoku.'],'appearance':{'byClue':{c['id']:{'color':'#B98D6B'if c['type']=='thermo'else'#B9BEC8'if c['type']=='even'else'#303833'}for c in clues},'cellColors':fills},'provenance':{'origin':'Original single diagonal stem and short bead branches with fixed whole-cage leaves. Fresh seeded Sudoku witnesses supply unspecified cage totals. No previous puzzle or answer reused.','generator':'examples/build_copper_vine.py'},'design':{'collection':'atelier-easy','stage':'construction-sketch','motif':'One copper diagonal rises through pastel geometric leaves, with short black beads beside the stem. The large lower-right gap keeps the composition open.','featuredRules':['thermo','even','kropki-black','killer'],'constructionPolicy':{'id':'zero-givens-v1','maximumGivens':0},'difficultyTarget':{'range':[2,3],'status':'unassessed-target','audience':'Variant-familiar solvers looking for explicit local deductions.'},'compositionContract':{'identity':'One rising copper stroke and short black beads amid small whole-cage leaves.','clueRoles':'One visible eight-cell stem and its even tip give a generous opening. Short bead branches and small leaf sums make local handoffs; Sudoku singles carry the middle.','emptySpace':'Forty-one cells are free of cages or paths. The lower-right quadrant is a deliberate clear counterweight to the upper-left leaves.','admissibleRepairs':'Change fixed local leaf totals or coherent leaf geometry before freezing, never given digits or singleton cages.','cages':{'requireSums':True},'budgetExceptions':{'cageLabels':{'limit':12,'reason':'Twelve compact leaves are the entire colored composition; a single main stroke replaces a tangle of support lines.'},'conceptualFamilies':{'limit':4,'reason':'The single parity mark directly orients the long stem; black beads and local leaf sums supply the rest of the route.'}}}}}

HOUSES=[[9*r+c for c in range(9)]for r in range(9)]+[[9*r+c for r in range(9)]for c in range(9)]+[[(br*3+r)*9+bc*3+c for r in range(3)for c in range(3)]for br in range(3)for bc in range(3)]
PEERS=[set().union(*(set(h)for h in HOUSES if i in h))-{i}for i in range(81)]
def ref(i):return f'r{i//9+1}c{i%9+1}'
def opening():
 out=dict(zip(STEM,range(1,9)))
 for path,values in zip(BRANCHES,[[8,4,2,1],[4,2,1],[3,6,3],[6,3,6]]):out.update(zip(path,values))
 return out
def elementary(p):
 """Sudoku singles and independent small-clue support; no answer inspection.

Killer support is used only when at most two cells remain unknown, or a pristine
three-cell 6/24 cage explicitly gives the elementary 123/789 set. A fixed set in
one house may eliminate those digits from that same house (a visible cage set).
No arbitrary hidden subsets, crossing-cage equations or contradiction search.
 """
 ds=[set(range(1,10))for _ in range(81)];trace=[]
 for ce,d in opening().items():ds[V.cell(ce)]={d}
 def narrow(i,allowed,rule,clue=None):
  new=ds[i]&set(allowed)
  if not new:raise ValueError(('contradiction',ref(i),rule,clue))
  if new!=ds[i]:
   before=sorted(ds[i]);ds[i]=new;trace.append({'rule':rule,'clue':clue,'cell':ref(i),'before':before,'after':sorted(new)});return True
  return False
 for roundno in range(200):
  changed=False
  for i in range(81):
   if len(ds[i])>1:changed|=narrow(i,ds[i]-{next(iter(ds[j]))for j in PEERS[i]if len(ds[j])==1},'Sudoku peers')
  for n,h in enumerate(HOUSES):
   for d in range(1,10):
    places=[i for i in h if d in ds[i]]
    if not places:raise ValueError(('missing digit',n,d))
    if len(places)==1:changed|=narrow(places[0],{d},'Sudoku hidden single',f'house-{n+1}')
  for clue in p['constraints']:
   cells=[V.cell(c)for c in clue['cells']];kind=clue['type'];unknown=[i for i in cells if len(ds[i])>1]
   if kind=='killer':
    if len(unknown)>2:
     if len(cells)==3 and clue['sum']in(6,24):
      allowed={1,2,3}if clue['sum']==6 else{7,8,9}
      for i in cells:changed|=narrow(i,allowed,'Three-cell extreme sum',clue['id'])
     continue
    combos=[vs for vs in itertools.product(*(ds[i]for i in cells))if len(set(vs))==len(vs)and sum(vs)==clue['sum']]
    if not combos:raise ValueError(('empty cage',clue['id']))
    for j,i in enumerate(cells):changed|=narrow(i,{v[j]for v in combos},'Cage with at most two unknowns',clue['id'])
   elif kind=='kropki-black':
    # Only an already-known end triggers this rule; no large bead-chain search.
    if len(unknown)<=1:
     a,b=cells;pairs=[(u,v)for u in ds[a]for v in ds[b]if u==2*v or v==2*u]
     for j,i in enumerate(cells):changed|=narrow(i,{v[j]for v in pairs},'One-known-end black dot',clue['id'])
  # A cage whose allowed set fills its own size is a direct visible house set.
  for clue in p['constraints']:
   if clue['type']!='killer':continue
   cells={V.cell(c)for c in clue['cells']};digits=set().union(*(ds[i]for i in cells))
   if len(digits)==len(cells):
    for n,h in enumerate(HOUSES):
     if cells<=set(h):
      for i in set(h)-cells:
       if len(ds[i])>1:changed|=narrow(i,ds[i]-digits,'Visible cage set in one house',clue['id'])
  if not changed:break
 return {'solvedCells':sum(len(d)==1 for d in ds),'opening':opening(),'trace':trace,'remaining':{ref(i):sorted(d)for i,d in enumerate(ds)if len(d)>1},'board':{ref(i):next(iter(d))for i,d in enumerate(ds)if len(d)==1},'method':'Known-end dots; Sudoku singles; cages with at most two unknowns; 123/789 extreme triples; a cage confined to a house removes its known set. No multi-cage arithmetic or search.'}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--trials',type=int,default=80);args=ap.parse_args()
 base=skeleton();save(OUT/'skeleton.json',base);log=[];best=0
 for trial in range(args.trials):
  seed=261129600+trial;s,x=solver_for(base,seed,3)
  for ci,total in TOTALS.items():s.add(z3.Sum(*[z3.ZeroExt(8,x[V.cell(ce)])for ce in cs(SHAPES[ci-1])])==total)
  a=s.check()
  if a!=z3.sat:
   row={'seed':seed,'witness':str(a)};log.append(row);save(OUT/'search.json',log);print(json.dumps(row),flush=True)
   if a==z3.unsat:break
   continue
  w=[s.model().eval(v).as_long()for v in x];p=copy.deepcopy(base)
  for ce,d in opening().items():assert w[V.cell(ce)]==d
  for c in p['constraints']:
   if c['type']=='nonrepeat':c['type']='killer';c['sum']=sum(w[V.cell(ce)]for ce in c['cells'])
  p['rules']=['Normal Sudoku rules apply: place 1–9 once in every row, column and 3×3 box.','Digits strictly increase from the round bulb to the tip of the thermometer; steps need not be consecutive.','The shaded square contains an even digit.','Digits joined by a black dot have a 1:2 ratio. Not all possible dots are given.','Digits in each dashed cage are different and sum to its printed total.','Color follows whole cages and adds no rule.'];p['provenance']['constructionSeed']=seed
  er=elementary(p);row={'seed':seed,'elementarySolved':er['solvedCells']};log.append(row);save(OUT/'search.json',log);print(json.dumps(row),flush=True)
  if er['solvedCells']>best:
   best=er['solvedCells'];save(OUT/'best.json',p);save(OUT/'best-route-SPOILERS.json',er)
  if er['solvedCells']==81:
   r=analyze(p,seconds=10,max_nodes=200000);row.update(status=r['status'],nodes=r['statistics']['nodes']);save(OUT/'search.json',log)
   if r['status']=='unique':
    p['design']['stage']='playable-draft';assert validate(p)['ok'];require_standard(p);save(OUT/'candidate.json',p);save(OUT/'proof-SPOILERS.json',r);save(OUT/'route-SPOILERS.json',er);print('CANDIDATE',seed,flush=True);break
if __name__=='__main__':main()
