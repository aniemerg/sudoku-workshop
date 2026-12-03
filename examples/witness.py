"""Seeded Z3 witness search used by the example builders.

A builder draws the picture first (lines, cage shapes, colours) and leaves some
numbers open. solver_for() returns a Z3 solver for that skeleton so the builder
can ask for a completed grid, a "witness", and read the open numbers off it.
Different seeds give different witnesses. smt() is an independent uniqueness
check: solve, block that whole grid, and solve again.

The example builders keep this encoding because they were written against it and
reproduce their published designs exactly with it. It covers the rule types
those builders use. For a new builder, lab.construction_z3.build_solver covers
every rule type the engine supports.
"""
from collections import Counter
import hashlib
import json
import time

from lab import _vendor_verifier as V
from lab.agent_board import _rule_violations
from lab.engine import Model


def ref(r,c):return f'r{r}c{c}'
def sha(p):return hashlib.sha256(json.dumps(p,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def solver_for(p,seed,seconds):
 import z3
 x=[z3.BitVec('cn_'+str(i),4)for i in range(81)];s=z3.SolverFor('QF_BV');s.set(timeout=max(1,int(seconds*1000)),random_seed=seed%2147483647)
 s.add(*[z3.And(z3.UGE(v,1),z3.ULE(v,9))for v in x])
 houses=[[9*r+c for c in range(9)]for r in range(9)]+[[9*r+c for r in range(9)]for c in range(9)]+[[(br*3+r)*9+bc*3+c for r in range(3)for c in range(3)]for br in range(3)for bc in range(3)]
 s.add(*[z3.Distinct(*[x[i]for i in h])for h in houses]);s.add(*[x[i]==v for i,v in enumerate(V.grid_values(p['grid']))if v])
 cat=lambda v:z3.If(z3.ULE(v,3),z3.BitVecVal(0,2),z3.If(z3.ULE(v,6),z3.BitVecVal(1,2),z3.BitVecVal(2,2)))
 total=lambda vs:z3.Sum(*[z3.ZeroExt(8,v)for v in vs])
 for c in p['constraints']:
  vs=[x[V.cell(k)]for k in c['cells']];k=c['type']
  if k in ('killer','nonrepeat','diagonal'):s.add(z3.Distinct(*vs))
  if k in ('killer','xv'):s.add(total(vs)==c['sum'])
  elif k=='thermo':s.add(*[z3.ULT(a,b)for a,b in zip(vs,vs[1:])])
  elif k=='palindrome':s.add(*[a==b for a,b in zip(vs,vs[::-1])])
  elif k=='renban':
   s.add(z3.Distinct(*vs));s.add(*[z3.Or(z3.And(z3.UGE(a,b),z3.ULT(a-b,len(vs))),z3.And(z3.UGE(b,a),z3.ULT(b-a,len(vs))))for a in vs for b in vs])
  elif k=='whisper':s.add(*[z3.Or(z3.And(z3.UGE(a,b),z3.UGE(a-b,c.get('difference',5))),z3.And(z3.UGE(b,a),z3.UGE(b-a,c.get('difference',5))))for a,b in zip(vs,vs[1:])])
  elif k=='arrow':s.add(total(vs)==z3.ZeroExt(8,x[V.cell(c['bulb'])]))
  elif k in ('odd','even'):s.add(*[(v&1)==int(k=='odd')for v in vs])
  elif k=='kropki-white':s.add(z3.Or(z3.And(z3.UGT(vs[0],vs[1]),vs[0]-vs[1]==1),z3.And(z3.UGT(vs[1],vs[0]),vs[1]-vs[0]==1)))
  elif k=='kropki-black':s.add(z3.Or(z3.ZeroExt(4,vs[0])==2*z3.ZeroExt(4,vs[1]),z3.ZeroExt(4,vs[1])==2*z3.ZeroExt(4,vs[0])))
  elif k=='between':s.add(z3.Or(z3.And(*[z3.And(z3.ULT(vs[0],v),z3.ULT(v,vs[-1]))for v in vs[1:-1]]),z3.And(*[z3.And(z3.ULT(vs[-1],v),z3.ULT(v,vs[0]))for v in vs[1:-1]])))
  elif k=='entropic':
   cs=[cat(v)for v in vs];s.add(z3.Distinct(*cs[:3]),*[v==cs[i%3]for i,v in enumerate(cs)])
  elif k=='region-sum':
   seg=[];last=None
   for cell,v in zip(c['cells'],vs):
    box=((int(cell[1])-1)//3,(int(cell[3])-1)//3)
    if box!=last:seg.append([])
    seg[-1].append(v);last=box
   totals=[total(v)for v in seg];s.add(*[t==totals[0]for t in totals[1:]])
  elif k=='quadruple':
   for d,n in Counter(c['digits']).items():s.add(z3.PbGe([(v==d,1)for v in vs],n))
  elif k not in ('killer','nonrepeat','diagonal','xv'):raise ValueError(k)
 return s,x

def smt(p,seed=0,seconds=10,unique=True):
 import z3
 t=time.monotonic();s,x=solver_for(p,seed,seconds);r=s.check();w=None;second=None
 if r==z3.sat:
  w=[s.model().eval(v).as_long()for v in x];assert not Model(p).validate(w);assert not _rule_violations(p,{ref(i//9+1,i%9+1):d for i,d in enumerate(w)})
  if unique:s.add(z3.Or(*[v!=d for v,d in zip(x,w)]));second=s.check()
 status='unique'if second==z3.unsat else 'multiple'if second==z3.sat else 'satisfiable'if r==z3.sat and not unique else 'unsatisfiable'if r==z3.unsat else 'budget-exhausted'
 return w,{'status':status,'uniquenessProved':status=='unique','inputHash':sha(p),'solver':'Z3 '+z3.get_version_string(),'firstCheck':str(r),'blockedGridCheck':str(second)if second is not None else None,'elapsedSeconds':round(time.monotonic()-t,4)}
