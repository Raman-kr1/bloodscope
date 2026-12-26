# typed random programs; Python computes expected values.  gen2.py seed ntests outfile
import sys, random
seed,NT,out=int(sys.argv[1]),int(sys.argv[2]),sys.argv[3]; R=random.Random(seed); C=R.choice; rnd=R.random
class Fail(Exception): pass
class Ret(Exception): pass
class Brk(Exception): pass
class Cont(Exception): pass
decl=[]; ST={}; EN={}; FN=[]; uid=[0]
def new(p='v'): uid[0]+=1; return f"{p}{uid[0]}"
def ts(t):
    if isinstance(t,str): return t
    k=t[0]
    return {'opt':lambda:f"Option<{ts(t[1])}>",'vec':lambda:f"Vec<{ts(t[1])}>",'tup':lambda:'('+', '.join(map(ts,t[1:]))+')','st':lambda:t[1],'en':lambda:t[1],'res':lambda:f"Result<{ts(t[1])}, Bad>"}[k]()
def copy(t):
    if t in('u64','i64','bool','u8'): return True
    if isinstance(t,str): return False
    if t[0]=='opt' : return copy(t[1])
    if t[0]=='tup': return all(map(copy,t[1:]))
    return False
def ty(d=2):
    if d<=0 or rnd()<.45: return C(['u64','u64','i64','bool','str','str','u8'])
    r=rnd()
    if r<.3: return('opt',ty(d-1))
    if r<.5: return('tup',ty(d-1),ty(d-1))
    if r<.7: return('vec',ty(d-1))
    if r<.85 and ST: return('st',C(list(ST)))
    if EN: return('en',C(list(EN)))
    return('opt',ty(d-1))
def lit(v,t):
    if t=='bool': return 'true' if v else 'false'
    if t=='str': return '"'+v+'"'
    if t in('u64','u8'): return str(v)+t
    if t=='i64': return f'{v}i64' if v>=0 else f"(-{-v}i64)"
    if t[0]=='opt': return '.None' if v is None else f".Some({lit(v[1],t[1])})"
    if t[0]=='tup': return '('+', '.join(lit(x,u) for x,u in zip(v,t[1:]))+')'
    if t[0]=='vec': return '['+', '.join(lit(x,t[1]) for x in v)+']'
    if t[0]=='st': return t[1]+' { '+', '.join(f"{n}: {lit(x,u)}" for x,(n,u) in zip(v,ST[t[1]]))+' }'
    if t[0]=='en':
        n,us=EN[t[1]][v[0]]; return f"{t[1]}.{n}"+('('+', '.join(lit(x,u) for x,u in zip(v[1:],us))+')' if us else '')
def val(t):
    if t=='u64': return C([0,1,2,3,5,9,10,41,255,1000])
    if t=='u8': return C([0,1,7,65,200,255])
    if t=='i64': return C([0,1,-1,2,-5,7,-100,99])
    if t=='bool': return rnd()<.5
    if t=='str': return C(['','a','b','ab','xyz','a string longer than twenty-three bytes','é','A b'])
    if t[0]=='opt': return None if rnd()<.35 else('S',val(t[1]))
    if t[0]=='tup': return tuple(val(u) for u in t[1:])
    if t[0]=='vec': return [val(t[1]) for _ in range(C([0,1,2,3]))]
    if t[0]=='st': return tuple(val(u) for _,u in ST[t[1]])
    i=R.randrange(len(EN[t[1]])); return (i,)+tuple(val(u) for u in EN[t[1]][i][1])
# V: name -> (type, isview)
def own(n,t,view): return n if copy(t) and not view else n+'.clone()'
def pat(t,d,V,owned=False):
    """returns src, matcher(v,env)->bool, irrefutable"""
    r=rnd()
    if r<.18: return '_',lambda v,e:True,True
    if r<.42 or (d<=0 and r<.8):
        n=new('p'); V[n]=(t,not owned)
        def m(v,e): e[n]=v; return True
        return n,m,True
    if t in('u64','u8'):
        if rnd()<.3:
            a,b=C([(1,5),(2,9),(0,3),(5,200)]); return f"{a}..={b}" if False else f"{a} | {b}",lambda v,e:v in(a,b),False
        x=val(t); return str(x),lambda v,e:v==x,False
    if t=='i64': x=abs(val(t)); return str(x),lambda v,e:v==x,False
    if t=='bool': x=val(t); return lit(x,t),lambda v,e:v==x,False
    if t=='str': x=C(['a','ab','']); return '"'+x+'"',lambda v,e:v==x,False
    if t[0]=='opt':
        if rnd()<.25: return '.None',lambda v,e:v is None,False
        s,m,_=pat(t[1],d-1,V,owned); return f".Some({s})",lambda v,e:v is not None and m(v[1],e),False
    if t[0]=='tup':
        ps=[pat(u,d-1,V,owned) for u in t[1:]]; return '('+', '.join(p[0] for p in ps)+')',lambda v,e:all([p[1](x,e) for p,x in zip(ps,v)]),all(p[2] for p in ps)
    if t[0]=='st':
        fs=ST[t[1]]; ps=[(f,pat(u,d-1,V,owned)) for f,u in fs]; keep=[i for i in range(len(fs)) if rnd()<.7] or [0]; 
        dropped=[i for i in range(len(fs)) if i not in keep]
        for i in dropped:
            ps[i]=(fs[i][0],('_',lambda v,e:True,True))
        # names bound only in dropped patterns were removed: rebuild V lazily
        return t[1]+' { '+', '.join([f"{ps[i][0]}: {ps[i][1][0]}" for i in keep]+(['..'] if dropped else []))+' }',lambda v,e:all([ps[i][1][1](v[i],e) for i in keep]),all(ps[i][1][2] for i in keep)
    if t[0]=='en':
        i=R.randrange(len(EN[t[1]])); n,us=EN[t[1]][i]; ps=[pat(u,d-1,V,owned) for u in us]
        return C([t[1],''])+f".{n}"+('('+', '.join(p[0] for p in ps)+')' if us else ''),lambda v,e:v[0]==i and all([p[1](x,e) for p,x in zip(ps,v[1:])]),False
    n=new('p'); V[n]=(t,not owned)
    def m(v,e): e[n]=v; return True
    return n,m,True
import re
def fixV(src,V,base): # drop binders that no longer appear in the pattern text
    names=set(re.findall(r'\bp\d+\b',src))
    return {k:v for k,v in V.items() if k in base or k in names}
def scrut(V,d):
    """a scrutinee: (src, eval, type)"""
    vs=[n for n,(t,_) in V.items() if not isinstance(t,str) or rnd()<.4]
    if vs and rnd()<.7: n=C(vs); return n,(lambda e:e[n]),V[n][0],False
    t=ty(2)
    if t=='str' and rnd()<.5 : t=('opt','str')
    s,f=E(t,d-1,V); return f"gid<{ts(t)}>({s})",f,t,True
def cond(V,d):
    """returns src, eval, V' with binders for the true branch"""
    if rnd()<.55:
        s,f,t,_=scrut(V,d)
        if isinstance(t,str) or t[0] not in('opt','en') or '{' in s: s,f=E('bool',d-1,V); return P(s),f,V
        W=dict(V); p,m,irr=pat(t,2,W); 
        if irr or p=='_': s,f=E('bool',d-1,V); return P(s),f,V
        W=fixV(p,W,V)
        def g(e): return m(f(e),e)
        if rnd()<.4:
            s2,f2=E('bool',d-1,W); return f"{s} is {p} && {P(s2)}",(lambda e:g(e) and f2(e)),W
        return f"{s} is {p}",g,W
    s,f=E('bool',d-1,V); return P(s),f,V
def P(s): return '('+s+')'
def cl(f): # evaluate in a child scope copy
    return f
def E(t,d,V):
    vs=[n for n,(u,_) in V.items() if u==t]
    if vs and rnd()<(.75 if d<=0 else .22):
        n=C(vs); return own(n,t,V[n][1]),lambda e:e[n]
    if d<=0:
        # maybe project
        v=val(t); return lit(v,t),lambda e:v
    r=rnd()
    if r<.13: # if
        c,cf,W=cond(V,d); a,af=B(t,d-1,W); b,bf=B(t,d-1,V)
        return f"if {c} {{ {a} }} else {{ {b} }}",lambda e:(af if cf(e) else bf)(e)
    if r<.27: # match
        s,f,u,tmp=scrut(V,d); s=P(s) if '{' in s else s
        arms=[]; seen=set()
        for _ in range(C([1,2,2,3])):
            W=dict(V); p,m,irr=pat(u,2,W); W=fixV(p,W,V); g=None; gs=''
            if irr or p in seen: break
            seen.add(p)
            if rnd()<.35: gs0,g=E('bool',0,W); gs=' if '+gs0; 
            if '{' in gs: gs='';g=None
            b,bf=E(t,d-1,W); arms.append((p+gs+' => '+b,m,g,bf))
        W=dict(V)
        if rnd()<.5: p,m,irr=pat(u,2,W)
        else: irr=False
        if not irr: p,m='_',lambda v,e:True; W=dict(V)
        W=fixV(p,W,V); b,bf=E(t,d-1,W); arms.append((p+' => '+b,m,None,bf))
        def go(e):
            v=f(e)
            for _,m,g,bf in arms:
                if m(v,e) and (g is None or g(e)): return bf(e)
        return f"match {s} {{ "+', '.join(a[0] for a in arms)+' }',go
    if r<.33: return (lambda x:(f"{{ {x[0]} }}",x[1]))(B(t,d-1,V))
    if r<.40 and FN: # call
        fs=[x for x in FN if x['ret']==t]
        if fs:
            fn=C(fs); a=[E(u,d-1,V) for u in fn['args']]; 
            call=f"{fn['n']}({', '.join(('move ' if False else '')+x[0] for x in a)})"
            def ev(e): return fn['f']([x[1](e) for x in a])
            if fn['fails']:
                b,bf=E(t,d-1,V); 
                def ev2(e):
                    try: return ev(e)
                    except Fail as x: e['code']=x.args[0]; return bf(e)
                return C([f"({call} ?? {P(b)})",f"try {{ {call}? }} catch {{ Bad {{ .. }} => {b} }}",f"try {{ {call}? }} catch {{ _ => {b} }}"]),ev2
            return call,ev
    if r<.45: # generic / closure helpers
        k=C(['id','ap','fst','pick'])
        a,af=E(t,d-1,V)
        if k=='id': return f"gid({a})",af
        if k=='fst': u=ty(1); b,bf=E(u,d-1,V); return f"gfst<{ts(t)}, {ts(u)}>({a}, {b})",lambda e:(af(e),bf(e))[0]
        if k=='pick': b,bf=E(t,d-1,V); c,cf=E('bool',d-1,V); return f"gpick({c}, {a}, {b})",lambda e:(lambda c,x,y:x if c else y)(cf(e),af(e),bf(e))
        u=C(['u64','i64','str']); n=new('c'); W=dict(V); W[n]=(u,True); b,bf=E(t,d-1,W); x,xf=E(u,d-1,V)
        def ap(e): e[n]=xf(e); return bf(e)
        return f"gap<{ts(u)}, {ts(t)}>({x}, {{ {n} => {b} }})",ap
    if r<.52: # project from tuple/struct var
        for n,(u,w) in R.sample(list(V.items()),len(V)):
            if isinstance(u,str): continue
            if u[0]=='tup':
                for i,x in enumerate(u[1:]):
                    if x==t: return own(f"{n}.{i}",t,False),lambda e,n=n,i=i:e[n][i]
            if u[0]=='st':
                for i,(fn,x) in enumerate(ST[u[1]]):
                    if x==t: return own(f"{n}.{fn}",t,False),lambda e,n=n,i=i:e[n][i]
            if u[0]=='opt' and u[1]==t and copy(t):
                b,bf=E(t,d-1,V); return f"({n} ?? {P(b)})",lambda e,n=n:e[n][1] if e[n] is not None else bf(e)
    # type directed
    if t=='u64':
        k=R.randrange(8)
        if k<3:
            o=C('+*-'); a,f=E(t,d-1,V); b,g=E(t,d-1,V)
            if o=='-': return f"(({P(a)} % 50) + 50 - ({P(b)} % 50))",lambda e:f(e)%50+50-g(e)%50
            return f"((({P(a)} % 1000) {o} ({P(b)} % 1000)) % 997)",lambda e:(f(e)%1000+g(e)%1000 if o=='+' else f(e)%1000*(g(e)%1000))%997
        if k==3: a,f=E('str',d-1,V); n=new(); return f"{{ let {n}: str = {a}; {n}.len() }}",lambda e:len(f(e).encode())
        if k==4: u=('vec',ty(1)); a,f=E(u,d-1,V); n=new(); return f"{{ let {n}: {ts(u)} = {a}; {n}.len() }}",lambda e:len(f(e))
        if k==5: # stateful loop
            i,a=new('i'),new('s'); W=dict(V); W[i]=('u64',False); W[a]=('u64',False); m=C([0,1,3,5]); st,sf=E('u64',d-1,V); b,bf=E('u64',d-1,W); 
            def lp(e):
                e[a]=sf(e); e[i]=0
                while True:
                    if e[i]>=m: return e[a]
                    x=bf(e); e[i],e[a]=e[i]+1,x
            return f"loop ({i}: u64 = 0, {a}: u64 = {st}) {{ if {i} >= {m} {{ break {a} }}; continue({i} + 1, {b}) }}",lp
        if k==6:
            v,s,x=new(),new(),new(); u=ty(1); a,f=E(('vec',u),d-1,V); W=dict(V); W[x]=(u,True); W[s]=('u64',False); b,bf=E('u64',d-1,W); skip,skf=E('bool',d-1,W); how=C(['continue','break'])
            def fo(e):
                L=list(f(e)); e[s]=0
                for q in L:
                    e[x]=q
                    if skf(e): 
                        if how=='break': break
                        continue
                    e[s]=(e[s]+bf(e)%100)
                return e[s]
            return f"{{ let {v}: Vec<{ts(u)}> = {a}; let {s}: u64 = 0; for {x} in {v} {{ if {P(skip)} {{ {how} }}; {s} += {P(b)} % 100 }}; {s} }}",fo
        a,f=E('u8',d-1,V); return f"{P(a)}.to_u64()",f
    if t=='i64':
        o=C('+-'); a,f=E(t,d-1,V); b,g=E(t,d-1,V); return f"(({P(a)} {o} {P(b)}) % 1000)",lambda e:(lambda z:(abs(z)%1000)*(1 if z>=0 else -1))(f(e)+g(e) if o=='+' else f(e)-g(e))
    if t=='u8': a,f=E('u64',d-1,V); return f"{P(a)}.to_u8()",lambda e:f(e)&255
    if t=='bool':
        k=R.randrange(5)
        if k==0: a,f=E(t,d-1,V); return f"!{P(a)}",lambda e:not f(e)
        if k==1: o=C(['&&','||']); a,f=E(t,d-1,V); b,g=E(t,d-1,V); return f"({P(a)} {o} {P(b)})",lambda e:(f(e) and g(e)) if o=='&&' else (f(e) or g(e))
        if k==2: u=C(['u64','i64','u8']); o=C(['<','<=','>','>=','==','!=']); a,f=E(u,d-1,V); b,g=E(u,d-1,V); n=new(); return f"{{ let {n}: {u} = {a}; {n} {o} {P(b)} }}",lambda e:(lambda x,y:{'<':x<y,'<=':x<=y,'>':x>y,'>=':x>=y,'==':x==y,'!=':x!=y}[o])(f(e),g(e))
        u=ty(2); a,f=E(u,d-1,V); b,g=E(u,d-1,V); n,m=new(),new(); o=C(['==','!=']); return f"{{ let {n}: {ts(u)} = {a}; let {m}: {ts(u)} = {b}; {n} {o} {m} }}",lambda e:(f(e)==g(e))==(o=='==')
    if t=='str':
        ps=[]
        for _ in range(C([1,2,3])):
            u=C(['u64','str','bool','i64','lit']); 
            if u=='lit': x=C(['-','<',' ','é']); ps.append((x,lambda e,x=x:x)); continue
            a,f=E(u,d-1,V); sh={'u64':str,'i64':str,'str':str,'bool':lambda x:'true' if x else 'false'}[u]; 
            if a.lstrip('-').isdigit(): a=P(a)+('.to_u64()' if False else ''); a='gu('+a+')' if u=='u64' else 'gi('+a+')'
            ps.append(('${'+a+'}',lambda e,f=f,sh=sh:sh(f(e))))
        return '"'+''.join(p[0] for p in ps)+'"',lambda e:''.join(p[1](e) for p in ps)
    if t[0]=='opt': 
        if rnd()<.3 : return '.None',lambda e:None
        a,f=E(t[1],d-1,V); return f".Some({a})",lambda e:('S',f(e))
    if t[0]=='tup': ps=[E(u,d-1,V) for u in t[1:]]; return '('+', '.join(p[0] for p in ps)+')',lambda e:tuple(p[1](e) for p in ps)
    if t[0]=='vec':
        if rnd()<.45:
            v,x=new(),new(); u=ty(1); a,f=E(('vec',u),d-1,V); W=dict(V); W[x]=(u,True); b,bf=E(t[1],d-1,W); c,cf=E('bool',d-1,W); wc=rnd()<.5
            def co(e):
                o=[]
                for q in list(f(e)):
                    e[x]=q
                    if not wc or cf(e): o.append(bf(e))
                return o
            return f"{{ let {v}: Vec<{ts(u)}> = {a}; [{b} for {x} in {v}{' if '+P(c) if wc else ''}] }}",co
        ps=[E(t[1],d-1,V) for _ in range(C([0,1,2,3]))]; return '['+', '.join(p[0] for p in ps)+']',lambda e:[p[1](e) for p in ps]
    if t[0]=='st':
        ps=[(n,E(u,d-1,V)) for n,u in ST[t[1]]]; base=[n for n,(u,w) in V.items() if u==t]
        order=list(range(len(ps)))
        if base and rnd()<.4:
            n=C(base); i=R.randrange(len(ps)); return f"{t[1]} {{ {ps[i][0]}: {ps[i][1][0]}, ..{n}.clone() }}",lambda e:(lambda x:tuple(x if j==i else e[n][j] for j in order))(ps[i][1][1](e))
        return t[1]+' { '+', '.join(f"{n}: {p[0]}" for n,p in ps)+' }',lambda e:tuple(p[1](e) for _,p in ps)
    i=R.randrange(len(EN[t[1]])); n,us=EN[t[1]][i]; ps=[E(u,d-1,V) for u in us]
    return f"{t[1]}.{n}"+('('+', '.join(p[0] for p in ps)+')' if us else ''),lambda e:(i,)+tuple(p[1](e) for p in ps)
def B(t,d,V,fails=False):
    """block body: statements then tail"""
    V=dict(V); ss=[]; fs=[]
    for _ in range(C([0,0,1,1,2])):
        r=rnd()
        if r<.6 or not V:
            u=ty(2); a,f=E(u,d,V); n=new(); V[n]=(u,False); ss.append(f"let {n}: {ts(u)} = {a}"); fs.append(lambda e,n=n,f=f:e.__setitem__(n,f(e)))
        elif r<.8:
            c=[n for n in V if n[0]=='v' and not V[n][1] and n in LOCAL[-1]]
            if not c: continue
            n=C(c); a,f=E(V[n][0],d,V); g,gf=E('bool',d,V); ss.append(f"if {P(g)} {{ {n} = {a} }}"); fs.append(lambda e,n=n,f=f,gf=gf:e.__setitem__(n,f(e)) if gf(e) else None)
        else:
            u=('opt',ty(1)); a,f=E(u,d,V); W=dict(V); p=new('p'); n=p; q,qf=E(u[1],d,V); ss.append(f"let {n}: {ts(u[1])} = {a_(a)} ?? {P(q)}" if False else f"let {n}q: {ts(u)} = {a}; let {n}: {ts(u[1])} = {n}q ?? {P(q)}"); V[n]=(u[1],False)
            fs.append(lambda e,n=n,f=f,qf=qf:e.__setitem__(n,(lambda x:x[1] if x is not None else qf(e))(f(e))))
        if ss and ss[-1].startswith('let v'): LOCAL[-1].add(n)
    a,f=E(t,d,V); return '; '.join(ss+[a]),lambda e:([x(e) for x in fs],f(e))[1]
LOCAL=[set()]
def fdecl():
    n=new('fn_'); args=[ty(2) for _ in range(C([1,2,2,3]))]; ret=ty(2); fails=rnd()<.35; V={}; names=[]
    for u in args: a=new('a'); names.append(a); V[a]=(u,True)
    LOCAL.append(set()); pre='';pf=lambda e:None
    if fails:
        c,cf=E('bool',1,V); pre=f"if {P(c)} {{ fail Bad {{ code: 7 }} }}; "
        def pf(e,cf=cf):
            if cf(e): raise Fail(7)
    if rnd()<.3:
        c,cf,W=cond(V,1); x,xf=E(ret,1,W); pre+=f"if {c} {{ return {x} }}; "; p0=pf
        def pf(e,p0=p0,cf=cf,xf=xf):
            p0(e)
            if cf(e): raise Ret(xf(e))
    b,bf=B(ret,2,V); LOCAL.pop()
    def run(av):
        e=dict(zip(names,av))
        try: pf(e); return bf(e)
        except Ret as r: return r.args[0]
    decl.append(f"fn {n}({', '.join(f'{a}: {ts(u)}' for a,u in zip(names,args))}) -> {ts(ret)}{' fails { Bad }' if fails else ''} {{\n    {pre}{b}\n}}"); FN.append({'n':n,'args':args,'ret':ret,'fails':fails,'f':run})
tests=[]
for k in range(NT):
    if k%6==0:
        ST.clear(); EN.clear(); FN.clear()
        for _ in range(2):
            n=f"S{uid[0]}"; uid[0]+=1; f=[(f"f{i}",ty(1)) for i in range(C([1,2,3]))]; ST[n]=f; decl.append(f"@derive(Eq, Show)\nstruct {n} {{ "+', '.join(f"{a}: {ts(u)}" for a,u in f)+' }')
            n=f"E{uid[0]}"; uid[0]+=1; f=[(f"{'ABCD'[i]}",[ty(1) for _ in range(C([0,1,1,2]))]) for i in range(C([2,3,4]))]; EN[n]=f; decl.append(f"@derive(Eq, Show)\nenum {n} {{ "+', '.join(a+('('+', '.join(map(ts,u))+')' if u else '') for a,u in f)+' }')
        for _ in range(4): fdecl()
    LOCAL.append(set()); t=ty(2); s,f=B(t,3,{}); LOCAL.pop()
    try: w=f({})
    except RecursionError: continue
    tests.append(f"test \"t{k}\" {{\n    let got: {ts(t)} = {{ {s} }}\n    let want: {ts(t)} = {lit(w,t)}\n    assert got == want\n}}")
open(out,'w').write('''namespace g2

pub fn main() -> u8 { 0 }

struct Bad { code: u64 }
fn gid<T>(move x: T) -> T { x }
fn gfst<A, B>(move a: A, move b: B) -> A { a }
fn gpick<T>(c: bool, move a: T, move b: T) -> T { if c { a } else { b } }
fn gap<A, R>(a: A, f: A -> R) -> R { f(a) }
fn gu(x: u64) -> u64 { x }
fn gi(x: i64) -> i64 { x }
'''+'\n'.join(decl)+'\n'+'\n'.join(tests)+'\n')
