#!/usr/bin/env python3
"""An explicit central spiral and local cage rays; no engine difficulty proxy."""
from pathlib import Path
import sys,json,copy,itertools,argparse
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.engine import analyze,validate
from lab.construction_policy import require_standard
from examples.witness import solver_for
from lab import _vendor_verifier as V
import z3
OUT=ROOT/'work/atelier-easy-sundial'
def cs(s):return [f'r{x[0]}c{x[1]}' for x in s.split()]
def save(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
SPIRAL=cs('55 54 44 45 46 56 66 65 64')
SHAPES=['45 35','46 36','56 57','66 76','65 75','64 74','54 53','44 43','11 12 21','15 14 24','19 18 29','49 39 48','99 98 89','95 96 86','91 92 81','51 61 62']
TOTALS={9:6,11:24,13:6,15:24}
def skeleton():
 clues=[{'id':'sun-coil','type':'thermo','cells':SPIRAL}]
 clues += [{'id':f'corner-curl-{i+1}','type':'thermo','cells':cs(shape)}for i,shape in enumerate(['21 11 12','18 19 29','89 99 98','92 91 81'])]
 clues += [{'id':f'ray-{i+1}','type':'nonrepeat','cells':cs(shape)}for i,shape in enumerate(SHAPES)]
 palette=['#E8D8AA','#E6BFA8','#D8DDB6','#BAD8D6','#CEC9DF','#D9C7BA'];occupied={};colors=[];fills={}
 for n,cage in enumerate([c for c in clues if c['type']=='nonrepeat']):
  adjacent=set()
  for ce in cage['cells']:
   r,c=int(ce[1]),int(ce[3])
   for dr,dc in [(1,0),(-1,0),(0,1),(0,-1)]:
    other=f'r{r+dr}c{c+dc}'
    if other in occupied:adjacent.add(colors[occupied[other]])
  col=next(palette[(n+j)%len(palette)]for j in range(len(palette))if palette[(n+j)%len(palette)]not in adjacent);colors.append(col)
  for ce in cage['cells']:occupied[ce]=n;fills[ce]=col
 return {'schemaVersion':1,'id':'atelier-easy-sundial','title':'Sundial','author':'Sudoku Workshop','kind':'draft','grid':['.........']*9,'constraints':clues,'rules':['Normal Sudoku.'],'appearance':{'byClue':{c['id']:{'color':'#A88C66'if c['type']=='thermo'else'#303833'}for c in clues},'cellColors':fills},'provenance':{'origin':'Original fixed center spiral and radial cage composition. Fresh seeded Sudoku witnesses supply cage totals; no previous puzzle or answer reused.','generator':'examples/build_sundial.py'},'design':{'collection':'atelier-easy','stage':'construction-sketch','motif':'A copper spiral at the heart of a small sun, with eight short colored rays and eight outer petals; the four corner petals curl in copper.','featuredRules':['thermo','killer'],'constructionPolicy':{'id':'zero-givens-v1','maximumGivens':0},'difficultyTarget':{'range':[2,3],'status':'unassessed-target','audience':'Variant-familiar solvers looking for explicit local deductions.'},'compositionContract':{'identity':'One central spiral sends eight short whole-cage rays toward eight separated outer petals, with four repeated corner curls.','clueRoles':'The central coil and four corner curls provide direct entries; small ray sums connect the center with the outer petals.','emptySpace':'40 cells have no line or cage fill; a broad white ring separates the central rays from the outer petals.','admissibleRepairs':'Only fresh cage totals on the fixed shapes, or an explicitly recorded coherent ray revision before freezing; no given digits, singleton cages or scattered dots.','cages':{'requireSums':True},'budgetExceptions':{'cageLabels':{'limit':16,'reason':'Eight two-cell inner rays and eight three-cell outer petals form one repeated radial composition. There are two rule families and 40 cells without line or fill.'},'thermometers':{'limit':5,'reason':'One central spiral and four separated three-cell corner curls establish a balanced five-part motif; the curls stay wholly inside four outer petals.'}}}}}

HOUSES=[[9*r+c for c in range(9)]for r in range(9)]+[[9*r+c for r in range(9)]for c in range(9)]+[[(br*3+r)*9+bc*3+c for r in range(3)for c in range(3)]for br in range(3)for bc in range(3)]
PEERS=[set().union(*(set(h)for h in HOUSES if i in h))-{i}for i in range(81)]
def ref(i):return f'r{i//9+1}c{i%9+1}'
def elementary(p):
 """Only thermo length bounds, Sudoku singles and small cage support.

 No answer is read. Cages are considered only with at most two unknowns, except
 the immediate 123/789 extreme triples. No cross-cage arithmetic or trial.
 """
 ds=[set(range(1,10))for _ in range(81)];trace=[]
 def narrow(i,allowed,rule,clue=None):
  new=ds[i]&set(allowed)
  if not new:raise ValueError(('contradiction',ref(i),rule,clue))
  if new!=ds[i]:
   before=sorted(ds[i]);ds[i]=new;trace.append({'rule':rule,'clue':clue,'cell':ref(i),'before':before,'after':sorted(new)});return True
  return False
 for clue in p['constraints']:
  if clue['type']=='thermo':
   for j,ce in enumerate(clue['cells']):narrow(V.cell(ce),range(j+1,11-len(clue['cells'])+j),'Thermometer length bounds',clue['id'])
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
   if clue['type']=='thermo':
    for a,b in zip(clue['cells'],clue['cells'][1:]):
     i,j=V.cell(a),V.cell(b)
     changed|=narrow(i,{d for d in ds[i] if d<max(ds[j])},'Thermometer increasing bounds',clue['id'])
     changed|=narrow(j,{d for d in ds[j] if d>min(ds[i])},'Thermometer increasing bounds',clue['id'])
   if clue['type']!='killer':continue
   cells=[V.cell(c)for c in clue['cells']];unknown=[i for i in cells if len(ds[i])>1]
   if len(unknown)>2:
    if len(cells)==3 and clue['sum']in(6,24):
     allowed={1,2,3}if clue['sum']==6 else{7,8,9}
     for i in cells:changed|=narrow(i,allowed,'Three-cell extreme sum',clue['id'])
    continue
   combos=[vs for vs in itertools.product(*(ds[i]for i in cells))if len(set(vs))==len(vs)and sum(vs)==clue['sum']]
   if not combos:raise ValueError(('empty cage',clue['id']))
   for j,i in enumerate(cells):changed|=narrow(i,{v[j]for v in combos},'Cage with at most two unknowns',clue['id'])
  for clue in p['constraints']:
   if clue['type']!='killer':continue
   cells={V.cell(c)for c in clue['cells']};digits=set().union(*(ds[i]for i in cells))
   if len(digits)==len(cells):
    for n,h in enumerate(HOUSES):
     if cells<=set(h):
      for i in set(h)-cells:
       if len(ds[i])>1:changed|=narrow(i,ds[i]-digits,'Visible cage set in one house',clue['id'])
  if not changed:break
 return {'solvedCells':sum(len(d)==1 for d in ds),'trace':trace,'remaining':{ref(i):sorted(d)for i,d in enumerate(ds)if len(d)>1},'board':{ref(i):next(iter(d))for i,d in enumerate(ds)if len(d)==1},'method':'Thermometer length bounds; Sudoku singles; cages with at most two unknowns; 123/789 extreme triples; a cage confined to a house removes its known set. No cross-cage arithmetic, answer inspection or search.'}

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--trials',type=int,default=80);args=ap.parse_args()
 base=skeleton();save(OUT/'skeleton.json',base);log=[];best=0
 for trial in range(args.trials):
  seed=261129800+trial;s,x=solver_for(base,seed,3)
  for ci,total in TOTALS.items():s.add(z3.Sum(*[z3.ZeroExt(8,x[V.cell(ce)])for ce in cs(SHAPES[ci-1])])==total)
  a=s.check()
  if a!=z3.sat:
   row={'seed':seed,'witness':str(a)};log.append(row);save(OUT/'search.json',log);print(json.dumps(row),flush=True)
   if a==z3.unsat:break
   continue
  w=[s.model().eval(v).as_long()for v in x];p=copy.deepcopy(base)
  for c in p['constraints']:
   if c['type']=='nonrepeat':c['type']='killer';c['sum']=sum(w[V.cell(ce)]for ce in c['cells'])
  p['rules']=['Normal Sudoku rules apply: place 1–9 once in every row, column and 3×3 box.','Digits strictly increase from the round bulb to the tip of each thermometer; steps need not be consecutive.','Digits in each dashed cage are different and sum to its printed total.','Color follows whole cages and adds no rule.'];p['provenance']['constructionSeed']=seed
  er=elementary(p);row={'seed':seed,'elementarySolved':er['solvedCells']};log.append(row);save(OUT/'search.json',log);print(json.dumps(row),flush=True)
  if er['solvedCells']>best:
   best=er['solvedCells'];save(OUT/'best.json',p);save(OUT/'best-route-SPOILERS.json',er)
  if er['solvedCells']==81:
   r=analyze(p,seconds=10,max_nodes=200000);row.update(status=r['status'],nodes=r['statistics']['nodes']);save(OUT/'search.json',log)
   if r['status']=='unique':
    p['design']['stage']='playable-draft';assert validate(p)['ok'];require_standard(p);save(OUT/'candidate.json',p);save(OUT/'proof-SPOILERS.json',r);save(OUT/'route-SPOILERS.json',er);print('CANDIDATE',seed,flush=True);break
if __name__=='__main__':main()
