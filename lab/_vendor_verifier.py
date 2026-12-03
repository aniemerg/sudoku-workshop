#!/usr/bin/env python3
"""Independent, fail-closed Sudoku constraint verifier.

This program never reads a published answer. A separately reviewed semantics
profile is required because rendering primitives do not define solving rules.
Search is explicitly reported separately from root constraint propagation.
"""
import argparse
import collections
import functools
import hashlib
import itertools
import json
import pathlib
import random
import re
import time

ALL = sum(1 << n for n in range(1, 10))
DIGITS = {mask: tuple(n for n in range(1, 10) if mask & (1 << n)) for mask in range(1024)}
VERSION = 'independent-csp-1'
ANSWER_KEYS = {'solution', 'solutions', 'answer', 'answers', 'initialState'}


class Unsupported(ValueError): pass
class Contradiction(Exception): pass
class BudgetExceeded(Exception): pass


def cell(ref):
    if isinstance(ref, str):
        match = re.fullmatch(r'r([1-9])c([1-9])', ref, re.I)
        if match: return (int(match[1])-1)*9+int(match[2])-1
    if isinstance(ref, list) and len(ref) == 2 and all(isinstance(x, int) and 1 <= x <= 9 for x in ref):
        return (ref[0]-1)*9+ref[1]-1
    raise Unsupported('Invalid or non-cell-center coordinate: %r' % (ref,))


def ref(index): return 'r%dc%d' % (index//9+1, index%9+1)
def singleton(mask): return bool(mask) and mask & (mask-1) == 0
def digit(mask): return mask.bit_length()-1
def box(index): return (index//27)*3+(index%9)//3
def grid_values(rows):
    if not isinstance(rows, list) or len(rows) != 9 or any(not isinstance(r,str) or len(r)!=9 for r in rows):
        raise Unsupported('Expected nine rows of nine characters.')
    if any(ch not in '.0123456789' for row in rows for ch in row): raise Unsupported('Unexpected grid character.')
    return [int(ch) if ch in '123456789' else 0 for row in rows for ch in row]
def as_rows(values): return [''.join(str(x) for x in values[i:i+9]) for i in range(0,81,9)]
def assert_blind(value):
    if isinstance(value, dict):
        if ANSWER_KEYS.intersection(value):raise Unsupported('Input is not blind: remove answer fields and initialState first.')
        for child in value.values():assert_blind(child)
    elif isinstance(value, list):
        for child in value:assert_blind(child)


class Constraint:
    def __init__(self, cells, reason): self.cells, self.reason = tuple(cells), reason
    def supports(self, domains): raise NotImplementedError
    def valid(self, values): raise NotImplementedError


class Different(Constraint):
    def __init__(self,cells,reason,complete=False):
        super().__init__(cells,reason); self.complete=complete
        if len(set(cells)) != len(cells): raise Unsupported('Repeated cell in all-different group.')
    def supports(self, domains):
        masks=[domains[c] for c in self.cells]
        singles=[m for m in masks if singleton(m)]
        if len(singles)!=len(set(singles)): raise Contradiction(self.reason)
        fixed=functools.reduce(int.__or__,singles,0)
        out=[m if singleton(m) else m & ~fixed for m in masks]
        if any(not m for m in out): raise Contradiction(self.reason)
        if self.complete:
            for n in range(1,10):
                loc=[i for i,m in enumerate(out) if m & (1<<n)]
                if not loc: raise Contradiction(self.reason)
                if len(loc)==1: out[loc[0]]=1<<n
        # Hall sets (pairs/triples/quads) are deductions, not guesses.
        small=[i for i,m in enumerate(out) if 1 < len(DIGITS[m]) <= 4]
        for size in (2,3,4):
            for subset in itertools.combinations(small,size):
                union=functools.reduce(int.__or__,(out[i] for i in subset),0)
                count=len(DIGITS[union])
                if count<size: raise Contradiction(self.reason)
                if count==size:
                    for i in range(len(out)):
                        if i not in subset: out[i] &= ~union
        return out
    def valid(self, values):
        vals=[values[c] for c in self.cells]
        return len(set(vals))==len(vals) and (not self.complete or set(vals)==set(range(1,10)))


class Pair(Constraint):
    def __init__(self,a,b,predicate,reason):
        super().__init__((a,b),reason); self.allowed={(x,y) for x in range(1,10) for y in range(1,10) if predicate(x,y)}
    def supports(self,domains):
        a,b=(DIGITS[domains[c]] for c in self.cells)
        return [sum(1<<x for x in a if any((x,y) in self.allowed for y in b)),sum(1<<y for y in b if any((x,y) in self.allowed for x in a))]
    def valid(self,values): return tuple(values[c] for c in self.cells) in self.allowed


class Linear(Constraint):
    def __init__(self,cells,coefficients,total,reason):
        combined=collections.Counter()
        for c,k in zip(cells,coefficients): combined[c]+=k
        combined={c:k for c,k in combined.items() if k}
        super().__init__(combined.keys(),reason); self.coefficients=tuple(combined.values()); self.total=total
    @functools.lru_cache(maxsize=20000)
    def calculate(self,masks):
        arrays=[tuple(k*v for v in DIGITS[m]) for k,m in zip(self.coefficients,masks)]
        prefix=[{0}]
        for values in arrays: prefix.append({a+b for a in prefix[-1] for b in values})
        if self.total not in prefix[-1]: return tuple(0 for _ in masks)
        suffix=[None]*(len(masks)+1);suffix[-1]={0}
        for i in range(len(masks)-1,-1,-1): suffix[i]={a+b for a in arrays[i] for b in suffix[i+1]}
        out=[]
        for i,(m,k) in enumerate(zip(masks,self.coefficients)):
            result=0
            left,right=prefix[i],suffix[i+1]
            if len(left)>len(right): left,right=right,left
            for value in DIGITS[m]:
                target=self.total-k*value
                if any(target-a in right for a in left): result|=1<<value
            out.append(result)
        return tuple(out)
    def supports(self,domains):
        if not self.cells and self.total!=0:raise Contradiction(self.reason)
        return self.calculate(tuple(domains[c] for c in self.cells))
    def valid(self,values): return sum(k*values[c] for c,k in zip(self.cells,self.coefficients))==self.total


class DistinctSum(Constraint):
    def __init__(self,cells,total,reason):
        super().__init__(cells,reason);self.total=total
        if len(cells)>9 or len(set(cells))!=len(cells): raise Unsupported('Invalid non-repeating cage.')
    @functools.lru_cache(maxsize=30000)
    def calculate(self,masks):
        n=len(masks);order=sorted(range(n),key=lambda i:len(DIGITS[masks[i]]));out=[0]*n;assignment=[0]*n
        def visit(depth,used,remaining):
            if all(out[i]==masks[i] for i in range(n)): return
            if depth==n:
                if remaining==0:
                    for i,v in enumerate(assignment): out[i]|=1<<v
                return
            available=[masks[i]&~used for i in order[depth:]]
            if any(not m for m in available):return
            if sum(DIGITS[m][0] for m in available)>remaining or sum(DIGITS[m][-1] for m in available)<remaining:return
            i=order[depth]
            for value in DIGITS[masks[i]&~used]:
                if value>remaining:continue
                assignment[i]=value;visit(depth+1,used|(1<<value),remaining-value)
        visit(0,0,self.total)
        return tuple(out)
    def supports(self,domains): return self.calculate(tuple(domains[c] for c in self.cells))
    def valid(self,values):
        vals=[values[c] for c in self.cells];return len(set(vals))==len(vals) and sum(vals)==self.total


def has_matching(masks):
    order=sorted(range(len(masks)),key=lambda i:len(DIGITS[masks[i]]));owners={}
    def augment(i,seen):
        for value in DIGITS[masks[i]]:
            if value in seen:continue
            seen.add(value)
            if value not in owners or augment(owners[value],seen):owners[value]=i;return True
        return False
    return all(augment(i,set()) for i in order)


class Renban(Constraint):
    @functools.lru_cache(maxsize=20000)
    def calculate(self,masks):
        n=len(masks);out=[0]*n
        for start in range(1,11-n):
            interval=sum(1<<d for d in range(start,start+n));restricted=[m&interval for m in masks]
            if any(not m for m in restricted) or not has_matching(restricted):continue
            for i,mask in enumerate(restricted):
                for value in DIGITS[mask & ~out[i]]:
                    fixed=list(restricted);fixed[i]=1<<value
                    if has_matching(fixed):out[i]|=1<<value
        return tuple(out)
    def supports(self,domains):return self.calculate(tuple(domains[c] for c in self.cells))
    def valid(self,values):
        vals=[values[c] for c in self.cells];return len(set(vals))==len(vals) and max(vals)-min(vals)==len(vals)-1


class Quadruple(Constraint):
    def __init__(self,cells,clue,reason):super().__init__(cells,reason);self.clue=collections.Counter(clue)
    @functools.lru_cache(maxsize=20000)
    def calculate(self,masks):
        out=[0]*len(masks)
        for vals in itertools.product(*(DIGITS[m] for m in masks)):
            count=collections.Counter(vals)
            if all(count[v]>=n for v,n in self.clue.items()):
                for i,v in enumerate(vals):out[i]|=1<<v
        return tuple(out)
    def supports(self,domains):return self.calculate(tuple(domains[c] for c in self.cells))
    def valid(self,values):
        count=collections.Counter(values[c] for c in self.cells);return all(count[v]>=n for v,n in self.clue.items())


class Model:
    def __init__(self,puzzle,profile):
        assert_blind(puzzle)
        if profile.get('reviewedAgainstAuthorRules') is not True or profile.get('standardSudoku') is not True:
            raise Unsupported('Semantics profile must explicitly confirm author-rule review and standard sudoku.')
        self.puzzle=puzzle;self.profile=profile;self.givens=grid_values(puzzle.get('grid'));self.constraints=[]
        self.domains=[1<<v if v else ALL for v in self.givens]
        self.collections={};self.rule_map=[]
        for r in range(9):self.add(Different([r*9+c for c in range(9)],'row %d contains 1–9'%(r+1),True))
        for c in range(9):self.add(Different([r*9+c for r in range(9)],'column %d contains 1–9'%(c+1),True))
        for br in range(3):
            for bc in range(3):self.add(Different([(br*3+r)*9+bc*3+c for r in range(3) for c in range(3)],'box %d contains 1–9'%(br*3+bc+1),True))
        known=('lines','cages','thermos','arrows','dots','markers','diagonals','quadruples','inequalities','regions','borders','bars','clues','fog','overlays','graphics','globalConstraints')
        metadata={'id','title','author','tags','rules','grid','design'}
        declared=profile.get('metadataFields',{})
        for key in set(puzzle)-set(known)-metadata:
            if not isinstance(declared.get(key),str) or not declared[key].strip():raise Unsupported('Unreviewed input field: '+key)
        ignored=profile.get('decorativeCollections',{})
        for collection in known:
            objects=puzzle.get(collection,[])
            if not objects:continue
            self.collections[collection]=len(objects)
            if collection in ignored:
                if not isinstance(ignored[collection],str) or not ignored[collection].strip():raise Unsupported('Decorative collections need a written reason.')
                self.rule_map.append({'collection':collection,'treatment':'decorative','reason':ignored[collection]});continue
            if collection not in profile:raise Unsupported('Unreviewed rendered collection: '+collection)
            handler=getattr(self,'compile_'+collection,None)
            if handler is None:raise Unsupported('Unsupported semantic collection: '+collection)
            for index,obj in enumerate(objects):handler(obj,profile[collection],'%s:%s'%(collection,obj.get('id',index)))
        self.peers=[set() for _ in range(81)]
        for con in self.constraints:
            if isinstance(con,(Different,DistinctSum,Renban)):
                for c in con.cells:self.peers[c].update(set(con.cells)-{c})
    def add(self,constraint):self.constraints.append(constraint)
    def path(self,obj,key='cells'):
        if not isinstance(obj.get(key),list) or not obj[key]:raise Unsupported('Missing cell list: '+key)
        cells=tuple(cell(c) for c in obj[key])
        if len(set(cells))!=len(cells):raise Unsupported('Path revisits a cell; semantics need manual review.')
        if obj.get('points'):raise Unsupported('Numeric-point path needs explicit cell transcription.')
        return cells
    def compile_cages(self,obj,sem,label):
        if sem.get('unique') is not True:raise Unsupported('Only standard non-repeating killer cages supported.')
        cells=self.path(obj)
        total=obj.get('sum')
        if total is None and obj.get('label') not in (None,''):raise Unsupported('Arbitrary cage labels are not sum clues.')
        if total is None:self.add(Different(cells,label+' has no repeated digit'))
        elif isinstance(total,int) and 1<=total<=45:self.add(DistinctSum(cells,total,label+' has distinct digits summing to %d'%total))
        else:raise Unsupported('Invalid cage sum.')
    def compile_thermos(self,obj,sem,label):
        if sem!='strictIncreasing':raise Unsupported('Unsupported thermometer rule.')
        cells=self.path(obj)
        for a,b in zip(cells,cells[1:]):self.add(Pair(a,b,lambda x,y:x<y,label+' strictly increases from its bulb'))
    def compile_arrows(self,obj,sem,label):
        if sem!='singleDigitSum':raise Unsupported('Only single-digit arrow circles are supported.')
        if obj.get('bulbCells') and len(obj['bulbCells'])!=1:raise Unsupported('Pill arrow needs a separate arithmetic model.')
        bulb=cell(obj['bulb']);cells=list(self.path(obj,'path'))
        if cells[0]==bulb:cells=cells[1:]
        if not cells or bulb in cells:raise Unsupported('Invalid arrow path.')
        self.add(Linear([bulb]+cells,[1]+[-1]*len(cells),0,label+' arrow sum equals circle'))
    def compile_dots(self,obj,sem,label):
        cells=self.path(obj,'between')
        if len(cells)!=2:raise Unsupported('Dot needs two cells.')
        kind=sem.get(obj.get('kind'))
        if kind=='difference1':pred=lambda x,y:abs(x-y)==1
        elif kind=='ratio2':pred=lambda x,y:max(x,y)==2*min(x,y)
        else:raise Unsupported('Unreviewed dot type.')
        self.add(Pair(*cells,pred,label+' '+kind))
    def compile_markers(self,obj,sem,label):
        cells=self.path(obj,'between');kind=str(obj.get('kind',obj.get('label',''))).upper();total=sem.get(kind)
        if len(cells)!=2 or total not in (5,10):raise Unsupported('Only reviewed V/X sum markers are supported.')
        self.add(Pair(*cells,lambda x,y:x+y==total,label+' sums to %d'%total))
    def compile_diagonals(self,obj,sem,label):
        if sem!='allDifferent':raise Unsupported('Unreviewed diagonal semantics.')
        if obj.get('direction')=='main':cells=[r*9+r for r in range(9)]
        elif obj.get('direction')=='anti':cells=[r*9+8-r for r in range(9)]
        else:raise Unsupported('Unknown diagonal direction.')
        self.add(Different(cells,label+' has digits 1–9',True))
    def compile_lines(self,obj,sem,label):
        kind=sem.get(obj.get('id'),sem.get('byType',{}).get(obj.get('type')))
        if not kind:raise Unsupported('Unreviewed line '+str(obj.get('id')))
        cells=self.path(obj)
        if kind=='renban':self.add(Renban(cells,label+' is a non-repeating consecutive set'))
        elif kind in ('whisper5','whisper4'):
            threshold=int(kind[-1])
            for a,b in zip(cells,cells[1:]):self.add(Pair(a,b,lambda x,y,t=threshold:abs(x-y)>=t,label+' neighboring digits differ by at least %d'%threshold))
        elif kind=='palindrome':
            for i in range(len(cells)//2):self.add(Pair(cells[i],cells[-1-i],lambda x,y:x==y,label+' reads the same in either direction'))
        elif kind=='regionSum':
            segments=[]
            for c in cells:
                if not segments or box(segments[-1][-1])!=box(c):segments.append([])
                segments[-1].append(c)
            for other in segments[1:]:self.add(Linear(segments[0]+other,[1]*len(segments[0])+[-1]*len(other),0,label+' box segments have equal sums'))
        else:raise Unsupported('Unsupported line semantics: '+str(kind))
    def compile_quadruples(self,obj,sem,label):
        if sem!='multiset':raise Unsupported('Unreviewed quadruple semantics.')
        cells=self.path(obj);values=[int(x) for x in obj['values']]
        if len(cells)!=4 or not 1<=len(values)<=4 or any(not 1<=x<=9 for x in values):raise Unsupported('Invalid quadruple clue.')
        self.add(Quadruple(cells,values,label+' contains clue digits with multiplicity'))
    def compile_inequalities(self,obj,sem,label):
        if sem!='greaterThan':raise Unsupported('Unreviewed inequality semantics.')
        self.add(Pair(cell(obj['greater']),cell(obj['lesser']),lambda x,y:x>y,label+' greater-than'))
    def validate(self,values):
        errors=[]
        if len(values)!=81 or any(not isinstance(v,int) or not 1<=v<=9 for v in values):return ['Not a complete 9×9 grid.']
        for i,v in enumerate(self.givens):
            if v and values[i]!=v:errors.append('Given changed at '+ref(i))
        for con in self.constraints:
            if not con.valid(values):errors.append(con.reason)
        return errors


class Solver:
    def __init__(self,model,seconds=60,max_nodes=1000000):
        self.model=model;self.deadline=time.monotonic()+seconds;self.max_nodes=max_nodes
        self.stats={'nodes':0,'branches':0,'contradictions':0,'maxDepth':0,'propagationPasses':0,'candidateEliminations':0}
        self.solutions=[];self.trace=[];self.root_domains=None;self.exhausted=False;self.limit_reached=False;self.budget_exceeded=False
    def budget(self):
        if self.stats['nodes']>self.max_nodes or time.monotonic()>self.deadline:raise BudgetExceeded()
    def propagate(self,domains,trace=None):
        changed=True
        while changed:
            self.budget();changed=False;self.stats['propagationPasses']+=1
            for con in self.model.constraints:
                supported=con.supports(domains)
                for c,mask in zip(con.cells,supported):
                    before=domains[c];after=before&mask
                    if not after:raise Contradiction(con.reason)
                    if after!=before:
                        self.stats['candidateEliminations']+=len(DIGITS[before])-len(DIGITS[after]);domains[c]=after;changed=True
                        if trace is not None:trace.append({'cell':ref(c),'before':list(DIGITS[before]),'after':list(DIGITS[after]),'reason':con.reason})
        return domains
    def search(self,domains,limit,depth=0):
        self.budget();self.stats['nodes']+=1;self.stats['maxDepth']=max(depth,self.stats['maxDepth'])
        try:self.propagate(domains)
        except Contradiction:self.stats['contradictions']+=1;return
        if all(singleton(m) for m in domains):
            values=[digit(m) for m in domains]
            errors=self.model.validate(values)
            if errors:raise AssertionError('Propagator admitted invalid complete grid: '+str(errors))
            self.solutions.append(values);return
        target=min((i for i,m in enumerate(domains) if not singleton(m)),key=lambda i:(len(DIGITS[domains[i]]),-len(self.model.peers[i])))
        for value in DIGITS[domains[target]]:
            self.stats['branches']+=1;child=domains.copy();child[target]=1<<value
            self.search(child,limit,depth+1)
            if len(self.solutions)>=limit:self.limit_reached=True;return
    def solve(self,limit=2,assumptions=None):
        if limit<1:raise Unsupported('Solution count limit must be at least one.')
        start=time.monotonic();domains=self.model.domains.copy();root_contradiction=False
        try:
            for assumption in assumptions or []:
                c=cell(assumption['cell'])
                if ('value' in assumption)==('notValue' in assumption):raise Unsupported('Assumption needs exactly one of value or notValue.')
                value=assumption.get('value',assumption.get('notValue'))
                if not isinstance(value,int) or not 1<=value<=9:raise Unsupported('Assumption digit must be in 1–9.')
                if 'value' in assumption:domains[c]&=1<<value
                elif 'notValue' in assumption:domains[c]&=~(1<<value)
                else:raise Unsupported('Assumption needs value or notValue.')
                if not domains[c]:raise Contradiction('Assumption contradicts a given.')
            self.propagate(domains,self.trace);self.root_domains=domains.copy();self.search(domains,limit);self.exhausted=not self.limit_reached
        except Contradiction:root_contradiction=True;self.exhausted=True
        except BudgetExceeded:self.budget_exceeded=True
        count=len(self.solutions)
        return {
            'status':'unique' if count==1 and self.exhausted else 'multiple' if count>=2 else 'unsatisfiable' if count==0 and self.exhausted else 'budget-exhausted' if self.budget_exceeded else 'satisfiable-limit-reached',
            'terminatedBy':'budget' if self.budget_exceeded else 'solution-limit' if self.limit_reached else 'exhaustion',
            'solutionCountFound':count,'solutionCountLimit':limit,'searchExhausted':self.exhausted,
            'uniquenessProved':count==1 and self.exhausted,'elapsedSeconds':round(time.monotonic()-start,6),
            'statistics':self.stats,'solutions':[as_rows(solution) for solution in self.solutions],
            'rootPropagation':{'contradiction':root_contradiction,'solvedCells':sum(singleton(m) for m in self.root_domains) if self.root_domains else 0,'candidates':{ref(i):list(DIGITS[m]) for i,m in enumerate(self.root_domains or [])},'trace':self.trace},
        }


def check_claims(model,claims,seconds):
    results=[];base_cache={};counter_cache={}
    for claim in claims:
        assumptions=claim.get('assumptions',[]);base_key=json.dumps(assumptions,sort_keys=True)
        if base_key not in base_cache:base_cache[base_key]=Solver(model,seconds).solve(1,assumptions)
        base=base_cache[base_key]
        conclusion=claim['conclusion'];opposite={'cell':conclusion['cell']}
        if 'value' in conclusion:opposite['notValue']=conclusion['value']
        elif 'notValue' in conclusion:opposite['value']=conclusion['notValue']
        else:raise Unsupported('Conclusion needs value or notValue.')
        counter_key=json.dumps(assumptions+[opposite],sort_keys=True)
        reused=counter_key in counter_cache
        if not reused:counter_cache[counter_key]=Solver(model,seconds).solve(1,assumptions+[opposite])
        counter=counter_cache[counter_key]
        proved=base['solutionCountFound']>=1 and counter['status']=='unsatisfiable'
        results.append({'id':claim.get('id'),'conclusion':conclusion,'assumptions':assumptions,'proved':proved,'method':'CSP search for a counterexample under the stated assumptions; this checks the conclusion, not the prose explanation','baseSatisfiable':base['solutionCountFound']>=1,'counterexampleStatus':counter['status'],'counterexampleFound':counter['solutionCountFound']>0,'counterexampleSearchNodes':counter['statistics']['nodes'],'counterexampleSearchSeconds':counter['elapsedSeconds'],'reusedIdenticalQuery':reused})
    return results


def check_attempt(model,attempt,seconds):
    start=time.monotonic();claims=[]
    for i,claim in enumerate(attempt.get('claimedPlacements',[])):
        claims.append({'id':'placement-%d'%(i+1),'conclusion':claim})
    for i,deduction in enumerate(attempt.get('deductions',[])):
        for j,claim in enumerate(deduction.get('claims',[])):
            claims.append({'id':'deduction-%d-claim-%d'%(i+1,j+1),'conclusion':claim,'assumptions':deduction.get('assumptions',[])})
    errors=model.validate(grid_values(attempt['grid'])) if attempt.get('grid') else ['No complete grid proposed.']
    checked=check_claims(model,claims,seconds)
    return {
        'attemptMethod':attempt.get('method'),'attemptStatus':attempt.get('status'),
        'validation':{'valid':not errors,'errors':errors},
        'attemptGrid':attempt.get('grid'),'claimCount':len(checked),'claimsProved':sum(x['proved'] for x in checked),
        'claimsDisproved':sum(x['counterexampleFound'] for x in checked),'claimsUnresolved':sum(not x['proved'] and not x['counterexampleFound'] for x in checked),
        'claims':checked,'deductionsAsSubmitted':attempt.get('deductions',[]),
        'elapsedSeconds':round(time.monotonic()-start,6),
        'scope':'The proposed complete grid is checked against every modeled constraint. Every explicit cell conclusion is checked by searching for any valid solution with its opposite, using only stated assumptions. This proves conclusions, not whether the prose supplies every intermediate logical step.',
    }


def self_test():
    # Synthetic examples only; these do not expose or solve experiment puzzles.
    tests=[]
    def check(name,con,vals,expected):
        assert con.valid(vals)==expected,name;tests.append(name)
    base=[1]*81
    for a,b,predicate,name in [(2,4,lambda x,y:max(x,y)==2*min(x,y),'ratio'),(4,5,lambda x,y:abs(x-y)==1,'consecutive'),(1,6,lambda x,y:abs(x-y)>=5,'whisper')]:
        vals=base.copy();vals[0:2]=[a,b];check(name,Pair(0,1,predicate,name),vals,True)
    vals=base.copy();vals[:4]=[3,5,4,6];check('renban unordered',Renban(range(4),'r'),vals,True);vals[3]=5;check('renban repeat',Renban(range(4),'r'),vals,False)
    vals=base.copy();vals[:3]=[4,2,2];check('arrow repeat sum',Linear(range(3),(1,-1,-1),0,'a'),vals,True)
    vals=base.copy();vals[:4]=[1,8,2,1];check('quad multiplicity',Quadruple(range(4),[1,1],'q'),vals,True);check('quad absent multiplicity',Quadruple(range(4),[8,8],'q'),vals,False)
    assert DistinctSum((0,1),4,'c').calculate((ALL,ALL))==(sum(1<<v for v in [1,3]),)*2
    assert Renban((0,1),'r').calculate((1<<1,ALL))==(1<<1,1<<2)
    assert Linear((0,1),(1,1),5,'s').calculate((1<<2,ALL))==(1<<2,1<<3)
    # All-different detects a hidden single and a Hall contradiction.
    con=Different(range(9),'unit',True);masks=[(1<<1)|(1<<2)]*2+[(1<<n) for n in range(3,10)]
    assert con.supports(masks)==masks
    try:Different((0,1,2),'bad').supports([1<<1,1<<1,ALL]);raise AssertionError('Duplicate missed')
    except Contradiction:pass
    try:Linear((0,0),(1,-1),1,'impossible').supports([ALL]*81);raise AssertionError('Constant contradiction missed')
    except Contradiction:pass
    # Compare small-domain support calculations with exhaustive independent
    # tuple enumeration, including impossible and repeated-digit cases.
    rng=random.Random(81291)
    constraints=[Linear(range(4),(1,-1,-1,-1),0,'arrow'),Linear(range(4),(1,1,-1,-1),0,'equal sums'),DistinctSum(range(4),19,'cage'),Renban(range(4),'renban'),Quadruple(range(4),[1,1,4],'quad'),Different(range(4),'distinct')]
    comparisons=0
    for con in constraints:
        for _ in range(100):
            masks=[sum(1<<v for v in rng.sample(range(1,10),rng.randint(1,4))) for c in con.cells]
            expected=[0]*len(masks)
            for values in itertools.product(*(DIGITS[m] for m in masks)):
                if con.valid(list(values)+[1]*(81-len(values))):
                    for i,v in enumerate(values):expected[i]|=1<<v
            try:actual=con.supports(masks+[ALL]*(81-len(masks)))
            except Contradiction:
                assert not any(expected),(con.reason,masks,expected);comparisons+=1;continue
            assert all((a&e)==e for a,e in zip(actual,expected)),(con.reason,masks,actual,expected)
            if not isinstance(con,Different):assert tuple(actual)==tuple(expected),(con.reason,masks,actual,expected)
            comparisons+=1
    rows=[''.join(str((r*3+r//3+c)%9+1) for c in range(9)) for r in range(9)]
    profile={'reviewedAgainstAuthorRules':True,'standardSudoku':True}
    synthetic={'grid':rows.copy()};synthetic['grid'][0]='.'+rows[0][1:]
    report=Solver(Model(synthetic,profile)).solve()
    assert report['status']=='unique' and report['solutions']==[rows]
    synthetic['grid'][0]='22'+rows[0][2:]
    assert Solver(Model(synthetic,profile)).solve()['status']=='unsatisfiable'
    synthetic['grid']=['.'*9]*9
    report=Solver(Model(synthetic,profile),seconds=10).solve(2)
    assert report['status']=='multiple' and report['solutionCountFound']==2,report['status']
    try:Model({'grid':rows,'mysteryConstraint':[1]},profile);raise AssertionError('Unknown field accepted')
    except Unsupported:pass
    print(json.dumps({'selfTests':'pass','supportOracleComparisons':comparisons,'cases':tests+['distinct cage sum supports','renban support matching','linear supports','all-different supports','constant contradiction','synthetic unique sudoku','synthetic conflicting sudoku','synthetic multiple sudoku','unknown constraint rejected']},indent=2))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',nargs='?');parser.add_argument('--profile');parser.add_argument('--out');parser.add_argument('--seconds',type=float,default=60)
    parser.add_argument('--max-nodes',type=int,default=1000000);parser.add_argument('--limit',type=int,default=2)
    parser.add_argument('--grid',help='JSON file containing nine-row proposed solution');parser.add_argument('--claims',help='JSON file of placement/elimination claims')
    parser.add_argument('--attempt',help='Frozen blind attempt with proposed grid, claimedPlacements and deductions')
    parser.add_argument('--describe',action='store_true');parser.add_argument('--self-test',action='store_true')
    args=parser.parse_args()
    if args.self_test:self_test();return
    if not args.input:parser.error('input is required')
    raw=pathlib.Path(args.input).read_bytes();puzzle=json.loads(raw)
    if args.describe:
        assert_blind(puzzle)
        print(json.dumps({'id':puzzle.get('id'),'title':puzzle.get('title'),'rules':puzzle.get('rules'),'arrays':{k:len(v) for k,v in puzzle.items() if isinstance(v,list) and k not in ('grid','rules')},'lineTypes':collections.Counter(x.get('type') for x in puzzle.get('lines',[]))},indent=2));return
    if not args.profile:parser.error('--profile is required for reviewed semantics')
    profile_raw=pathlib.Path(args.profile).read_bytes();profile=json.loads(profile_raw);model=Model(puzzle,profile)
    report={'algorithm':VERSION,'inputSha256':hashlib.sha256(raw).hexdigest(),'profileSha256':hashlib.sha256(profile_raw).hexdigest(),'id':puzzle.get('id'),'title':puzzle.get('title'),'semanticsProfile':profile,'constraintCount':len(model.constraints),'collections':model.collections,'decorativeDeclarations':model.rule_map,'publishedAnswerRead':False}
    if args.attempt:
        attempt_raw=pathlib.Path(args.attempt).read_bytes();report['attemptSha256']=hashlib.sha256(attempt_raw).hexdigest()
        report.update(check_attempt(model,json.loads(attempt_raw),args.seconds))
    elif args.grid:
        proposed=json.loads(pathlib.Path(args.grid).read_text());proposed=proposed.get('grid',proposed) if isinstance(proposed,dict) else proposed
        errors=model.validate(grid_values(proposed));report['validation']={'valid':not errors,'errors':errors}
    elif args.claims:
        report['claims']=check_claims(model,json.loads(pathlib.Path(args.claims).read_text()),args.seconds)
    else:report.update(Solver(model,args.seconds,args.max_nodes).solve(args.limit))
    if args.out:
        out=pathlib.Path(args.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n')
        # Keep answer grids out of terminal and team messages by default.
        print(json.dumps({k:v for k,v in report.items() if k in ('algorithm','id','title','status','solutionCountFound','uniquenessProved','elapsedSeconds','statistics','validation','claimCount','claimsProved','claimsDisproved','claimsUnresolved') or (k=='claims' and not args.attempt)},indent=2))
    else:raise Unsupported('--out is required so solutions are not printed into a blind experiment transcript.')


if __name__=='__main__':main()
