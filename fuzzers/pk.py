# usage: pk.py S kind seed n   -- generates cases, runs blood harness + reference, prints differences
import random, subprocess, sys, json, collections, math
S,kind,seed,N=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); random.seed(seed); R=random
H=lambda s:s.encode('utf-8','surrogatepass').hex()
U=lambda h:bytes.fromhex(h).decode('utf-8','replace')
def blood(lines):
    p=subprocess.run([S+'/bin/pkgdiff'],input='\n'.join(lines)+'\n',capture_output=True,text=True)
    o=p.stdout.split('\n')[:-1]
    if len(o)!=len(lines): print('!! blood stopped: rc',p.returncode,'got',len(o),'of',len(lines),p.stderr[:600]); sys.exit()
    return o
def node(js,cases):
    p=subprocess.run(['node',S+'/npmref/'+js],input=json.dumps(cases),capture_output=True,text=True)
    if p.returncode: print('!! node',p.stderr[:800]); sys.exit()
    return json.loads(p.stdout)
def go(cases):
    p=subprocess.run([S+'/bin/goref'],input=json.dumps(cases),capture_output=True,text=True)
    if p.returncode: print('!! go',p.stderr[:800]); sys.exit()
    return json.loads(p.stdout)
TOTAL=0   # over every report, because yaml and toml make two
def report(items,cls=lambda i,e,g:'diff',show=6):
    global TOTAL; TOTAL+=sum(e!=g for _,e,g in items); k=collections.Counter(); print(kind,'seed',seed,'cases',len(items),'diff',sum(e!=g for _,e,g in items),'ref-ok',sum(not str(e).startswith('ERR') for _,e,g in items))
    for i,e,g in sorted((x for x in items if x[1]!=x[2]),key=lambda x:len(str(x[0]))):
        c=cls(i,e,g); k[c]+=1
        if k[c]<=show: print(' [%s] %r\n     ref   %s\n     blood %s'%(c,i,str(e)[:260],str(g)[:260]))
    print(dict(k))
if kind in('re','rc','pc'):
    def atom(d):
        r=R.random()
        if r<.45: return R.choice('abcAB1_ -')
        if r<.6: return R.choice(['.','\\w','\\d','\\s','\\W','\\D','\\S','[ab]','[^a]','[a-c]','[^b1]','[[:alpha:]]','[\\w-]','[^\\s]'])
        if r<.7: return R.choice(['^','$','\\b','\\B','\\b'])
        if d<=0: return R.choice('abc')
        if kind=='pc' and r<.78: return R.choice(['(?=%s)','(?!%s)','(?<=%s)','(?<!%s)','(?>%s)'])%(R.choice(['a','b','ab','[ab]','\\w','^a','b$']))
        if kind=='pc' and r<.81: return '\\1'
        return R.choice(['(%s)','(%s)','(?:%s)','(?i:%s)'])%alt(d-1)
    def rep(d):
        a=atom(d)
        if a in('^','$','\\b','\\B') or a.startswith(('(?=','(?!','(?<')): return a
        q=R.choice(['']*6+['*','+','?','{2}','{1,2}','{0,2}','{2,}','*?','+?','??','{1,2}?'])
        if kind=='pc' and q and R.random()<.1 and not q.endswith('?'): q+='+'
        return a+q
    def seq(d): return ''.join(rep(d) for _ in range(R.randint(1,4)))
    def alt(d): return '|'.join(seq(d) for _ in range(R.choice([1,1,1,2,2,3])))
    cs=[]
    for _ in range(N):
        p=alt(2)
        if kind=='pc' and '\\1' in p and '(' not in p.replace('(?',''): p='(a|b)'+p
        if R.random()<.15: p=R.choice(['(?i)','(?m)','(?s)'])+p
        cs.append((p,''.join(R.choice('aaabbbcAB1_ -\n'+('é' if kind=='pc' and 0 else '')) for _ in range(R.randint(0,12)))))
    if kind=='pc':
        out=blood(['pc|%s|%s|'%(H(p),H(s)) for p,s in cs])
        q=subprocess.run(['perl',S+'/npmref/ref.pl'],input='\n'.join(H(p)+'|'+H(s) for p,s in cs)+'\n',capture_output=True,text=True); ref=q.stdout.split('\n')[:-1]
        if len(ref)!=len(cs): print('!! perl',len(ref),q.stderr[:500]); sys.exit()
    else:
        lazy=lambda p: '?' in p.replace('(?','')
        ref=go([[kind,p,s] for p,s in cs]); out=blood(['%s|%s|%s|'%(kind,H(p),H(s)) for p,s in cs])
    report([(c,e,g.strip()) for c,e,g in zip(cs,ref,out) if not(' OR ' in e and g.strip() in e.split(' OR '))],lambda i,e,g:'refusal' if g=='REF' else 'ref-err' if e.startswith('ERR') else 'match')
elif kind=='toml':
    def key(): return R.choice(['a','b','c','a-b','1','"q k"',"'lit'",'"\\u00e9"','a.b','b.c','a."x y".c','3.14','"" '])
    def s(): return R.choice(['""','"a\\tb"','"\\u00E9\\U0001F600"',"'c:\\x'",'"""\nml\\\n   x"""',"'''\nl'q''s'''",'"""a""b"""','"""""two"""""','"\\""',"''",'"""\r\nx\r\n"""','"a#b"',"''''two'''''"])
    def num(): return R.choice(['0','+1','-17','1_000','0x_1','0xDEAD_beef','0o17','0b1101','9223372036854775807','-9223372036854775808','01','-0','+0','1__0','1_','0xg','1.5','-0.0','+1e5','1e-7','5e+22','1_0.0_1','.5','5.','1.e3','inf','-inf','+nan','1e06','6.626e-34','1.7976931348623157e308','4.9e-324','0.1e1_0'])
    def dt(): return R.choice(['1979-05-27T07:32:00Z','1979-05-27 00:32:00.999999-07:00','1979-05-27T07:32:00','1979-05-27','07:32:00','07:32:00.5','2023-02-29','2024-02-29','1979-13-01','24:00:00','1979-05-27T07:32:00+25:00','1979-05-27T07:32:00-00:00','0001-01-01','1979-5-27','2000-01-01T00:00:00.123456789Z'])
    def val(d=2):
        r=R.random()
        if d and r<.12: return '['+R.choice([',',', ',' ,\n',' , # c\n']).join(val(d-1) for _ in range(R.randint(0,3)))+R.choice(['',',','\n','#x\n'])+']'
        if d and r<.24: return '{'+R.choice(['',' '])+', '.join(key()+' = '+val(d-1) for _ in range(R.randint(0,3)))+R.choice(['',' '])+'}'
        return R.choice([s,num,num,dt,lambda:R.choice(['true','false','True'])])()
    def line():
        r=R.random()
        if r<.2: return '['+R.choice(['','',' '])+key()+R.choice(['','',' '])+']'+R.choice(['','',' # c'])
        if r<.35: return '[['+key()+']]'
        if r<.4: return R.choice(['# c','','   ','\t','#\ttab'])
        return R.choice(['','',' '])+key()+R.choice([' = ','=','\t= '])+val()+R.choice(['','','',' # c'])
    cs=[R.choice(['\n','\n','\r\n']).join(line() for _ in range(R.randint(1,5)))+R.choice(['','\n']) for _ in range(N)]
    from pip._vendor import tomli; import datetime as D
    def ty(v):
        if isinstance(v,dict): return {k:ty(x) for k,x in v.items()}
        if isinstance(v,list): return [ty(x) for x in v]
        if isinstance(v,bool): return ['bool',v]
        if isinstance(v,int): return ['integer',v]
        if isinstance(v,float): return ['float',repr(v)]
        if isinstance(v,str): return ['string',v]
        return ['dt',v.isoformat() if not (isinstance(v,D.datetime) and v.tzinfo) else v.astimezone(D.timezone.utc).isoformat()]
    def ut(v):
        if isinstance(v,list): return [ut(x) for x in v]
        if set(v)=={'type','value'} and isinstance(v['type'],str):
            t,x=v['type'],v['value']
            if t=='bool': return ['bool',x=='true']
            if t=='integer': return ['integer',int(x)]
            if t=='float': return ['float',repr(float(x))]
            if t=='string': return ['string',x]
            if '.' in x:
                import re; x=re.sub(r'\.(\d+)',lambda m:'.'+m[1][:6].ljust(6,'0'),x)
            x=x.upper().replace('Z','+00:00').replace(' ','T')
            try:
                if t=='datetime': return ['dt',D.datetime.fromisoformat(x).astimezone(D.timezone.utc).isoformat()]
                if t=='datetime-local': return ['dt',D.datetime.fromisoformat(x).isoformat()]
                if t=='date-local': return ['dt',D.date.fromisoformat(x).isoformat()]
                return ['dt',D.time.fromisoformat(x).isoformat()]
            except Exception as e: return ['dt?',t,x]
        return {k:ut(x) for k,x in v.items()}
    def ref(d):
        try: return json.dumps(ty(tomli.loads(d)),sort_keys=True)
        except (tomli.TOMLDecodeError,ValueError) as e: return 'ERR '+str(e)
    def dec(g):
        if g.startswith('TERR'): return 'ERR '+g[5:]
        return json.dumps(ut(json.loads(U(g))),sort_keys=True)
    out=[dec(g) for g in blood(['toml|%s||'%H(d) for d in cs])]; fm=[dec(g) for g in blood(['tfmt|%s||'%H(d) for d in cs])]
    rf=[ref(d) for d in cs]; n=lambda x:'ERR' if x.startswith('ERR') else x
    # tomli takes [[a.b]], then [a], then b.c = 1. The official tests call that invalid (extend-defined-aot.toml), and so does Blood
    aot=lambda d,g:'[[' in d and g=='ERR cannot extend an array of tables with a dotted key'
    items=[(d,e if n(e)!=n(g) else 0,g if n(e)!=n(g) else 0) for d,e,g in zip(cs,rf,out) if not aot(d,g)]
    report(items,lambda i,e,g:'blood rejects '+g[4:60] if g[:3]=='ERR' else 'blood accepts; '+e[4:45] if e[:3]=='ERR' else 'VALUE',3)
    report([('fmt',d) and (d,n(o),n(f)) for d,o,f in zip(cs,out,fm)],lambda i,e,g:'FORMAT CHANGES MEANING',5)
elif kind=='semver':
    idn=lambda:R.choice(['0','1','2','10','alpha','beta','rc','x-y','-','1a','00a','99999999999999999999999','88888888888888888888888'])   # npm can't tell closer numbers of this size apart
    def ver(): return '%s.%s.%s'%tuple(R.choice(['0','0','1','1','2','3','10']) for _ in range(3))+(('-'+'.'.join(idn() for _ in range(R.randint(1,3)))) if R.random()<.5 else '')+(('+'+R.choice(['b1','001','x.y-z'])) if R.random()<.2 else '')
    def part():
        v=ver().split('+')[0]; r=R.random(); o=R.choice(['>','>=','<','<=','~','^','=']); 
        if r<.5: return o+v
        a=v.split('-')[0].split('.'); return o+'.'.join(a[:R.randint(1,2)])
    a=[(ver(),ver()) for _ in range(N//2)]; b=[(', '.join(part() for _ in range(R.randint(1,2))),ver()) for _ in range(N//2)]
    ref=node('ref.mjs',{'k':'semver','a':a,'b':b}); out=blood(['sv|%s|%s|'%(H(x),H(y)) for x,y in a]+['svr|%s|%s|'%(H(x),H(y)) for x,y in b])
    # Blood follows Cargo: a short part like <=0 never matches a pre-release version, in npm it can
    cargo=lambda c,e,g:e=='true' and g=='false' and '-' in c[1].split('+')[0] and any(x.split('-')[0].count('.')<2 for x in c[0].split(', '))
    report([(c,g if cargo(c,e,g) else e,g) for c,e,g in ((c,str(e),g.split()[-1].replace('Ordering.','')) for c,e,g in zip(a+b,ref,out))])
elif kind=='cron':
    fld=[(0,59),(0,23),(1,31),(1,12),(0,6)]
    def f(i):
        lo,hi=fld[i]; r=R.random()
        if r<.4: return '*'
        if r<.55: return '*/%d'%R.randint(1,(hi-lo) or 1)
        x=sorted(R.sample(range(lo,hi+1),2))
        if r<.7: return '%d-%d'%tuple(x)
        if r<.8: return '%d-%d/%d'%(x[0],x[1],R.randint(1,5))
        if r<.9: return '%d,%d'%tuple(x)
        return str(x[0])
    cs=[(' '.join(f(i) for i in range(5)),R.randint(946684800,2524608000)) for _ in range(N)]
    import datetime as D
    def st(x,i):
        o=set(); lo,hi=fld[i]
        for q in x.split(','):
            a,_,k=q.partition('/'); 
            if a=='*': l,h=lo,hi
            elif '-' in a: l,h=map(int,a.split('-'))
            else: l=h=int(a)
            o|=set(range(l,h+1,int(k or 1)))
        return o
    def vix(e,t0):
        F=e.split(); m,h,dm,mo,dw=[st(x,i) for i,x in enumerate(F)]; star=F[2][0]=='*' or F[4][0]=='*'
        s=D.datetime(1970,1,1)+D.timedelta(seconds=t0//60*60+60); d=s.date()
        for n in range(366*9):
            if d.month in mo:
                a,b=d.day in dm,(d.weekday()+1)%7 in dw
                if (a and b) if star else (a or b):
                    for hh in sorted(h):
                        for mm in sorted(m):
                            x=D.datetime(d.year,d.month,d.day,hh,mm)
                            if x>=s: return str(int((x-D.datetime(1970,1,1)).total_seconds()))
            d+=D.timedelta(days=1)
        return 'none'
    ref=[vix(*c) for c in cs]; out=blood(['cron|%s|%d|'%(H(c),t*10**9) for c,t in cs])
    report([(c,e,'none' if e=='none' and g.strip()=='CERR' else g[:-9] if g[-1:].isdigit() else g) for c,e,g in zip(cs,ref,out)]   # a date that never comes, like 30 February, is refused by design
        ,lambda i,e,g:'ref-err' if e.startswith('ERR') else 'time')
elif kind=='csv':
    cs=[''.join(R.choice(['a','b',',',',','"','""','\n','\r\n','\r',' ','é','"a,b"','"x\ny"','"q""q"']) for _ in range(R.randint(1,10))) for _ in range(N)]
    import csv,io
    def ref(d):
        try: return [r for r in csv.reader(io.StringIO(d,newline=''),strict=True)]
        except csv.Error as e: return 'ERR '+str(e)
    def dec(g):
        if g.startswith('VERR'): return 'ERR'
        return [[U(x) for x in r.split(',')[:-1]] for r in g.split(';')[:-1]]
    out=blood(['csv|%s||'%H(d) for d in cs])
    report([(d,'ERR' if isinstance(e,str) else e,dec(g)) for d,e,g in zip(cs,map(ref,cs),out) if not isinstance(e,str)],lambda i,e,g:'one errors' if 'ERR' in(e,g) else 'fields')
elif kind=='yaml':
    def sc(): return R.choice(['a','b c','"d"',"'e'",'1','~','null','true','"\\n\\x41"',"'it''s'",'a#b','a:b','-1','- x','? q','"a\n  b"','!!str 1','&x a','*x','a, b','é','"\\u263A"','x y  z','!t v','%d','@bad','`bad','"unterminated','a: b','|','>-','[',']','{}','[]','-','--- a','...','<<','=','"a" b',"'a'b"])
    def fl(d): 
        r=R.random()
        if d and r<.3: return '['+R.choice([', ',',',' ,\n  ']).join(fl(d-1) for _ in range(R.randint(0,3)))+R.choice(['',',',' '])+']'
        if d and r<.6: return '{'+', '.join(R.choice([sc()+': '+fl(d-1),sc(),'"k":'+sc(),'? '+sc()+' : '+sc()]) for _ in range(R.randint(0,3)))+'}'
        return sc()
    def node_(ind,d):
        p='  '*ind; r=R.random()
        if d and r<.35: return '\n'+''.join(p+R.choice(['k%d: ','"k%d": ','k%d : ','? k%d\n'+p+': '])%i+node_(ind+1,d-1).lstrip(' ') for i in range(R.randint(1,3)))
        if d and r<.6: return '\n'+''.join(p+'- '+node_(ind+1,d-1).lstrip(' ') for _ in range(R.randint(1,3)))
        if r<.72: return R.choice(['|','>','|-','>+','|2','>1-','|+'])+R.choice(['',' # c'])+'\n'+''.join(R.choice([p+'  ',p+'  ',p+'   ',''])+R.choice(['t','u v','# no','',' w','\tz'])+'\n' for _ in range(R.randint(0,4)))
        if r<.85: return fl(2)+R.choice(['',' # c'])+'\n'
        return R.choice(['','','&a ','!!str ','!t ','&a !t '])+sc()+R.choice(['','',' # c'])+'\n'
    cs=[(R.choice(['','','---\n','--- ','# c\n','%YAML 1.2\n---\n'])+node_(0,3).lstrip('\n')+R.choice(['','','...\n','---\nx\n'])) for _ in range(N)]
    ref=node('ref.mjs',{'k':'yaml','c':cs}); out=blood(['yev|%s||'%H(d) for d in cs]); em=blood(['yem|%s||'%H(d) for d in cs])
    lib=subprocess.run(['ruby',S+'/npmref/ref.rb'],input=json.dumps(cs),capture_output=True,text=True); lb=json.loads(lib.stdout)
    dec=lambda g:'ERR '+g[5:] if g.startswith('YERR') else U(g)
    out=[dec(g) for g in out]; em=[dec(g) for g in em]; n=lambda x:'ERR' if x.startswith('ERR') else x
    # only cases where both references agree with each other
    both=[(d,a,g) for d,a,l,g in zip(cs,ref,lb,out) if n(a)==n(l)]
    report([(d,a if n(a)!=n(g) else 0,g if n(a)!=n(g) else 0) for d,a,g in both],lambda i,e,g:'blood rejects '+g[4:70] if g[:3]=='ERR' else 'blood accepts' if e[:3]=='ERR' else 'EVENTS',3)
    dis=[(d,a,l,g) for d,a,l,g in zip(cs,ref,lb,out) if n(a)!=n(l)]; k=collections.Counter()
    # npm's yaml makes an empty document out of a lone `...`, and drops the last lines of a block text when they hold only spaces. Blood follows the YAML standard in both.
    import re; ok=lambda x:'\n'.join(re.sub(r'(?:\\n| )+$','',y) if re.match(r'=VAL (?:[&<!]\S* )*[|>]',y) else y for y in x.replace('+DOC\n=VAL :\n-DOC ...\n','').split('\n'))
    for d,a,l,g in sorted(dis,key=lambda x:len(x[0])):
        c='blood=npm-yaml' if n(a)==n(g) else 'blood=libyaml' if n(l)==n(g) else 'BLOOD ALONE '+('rejects' if n(g)=='ERR' else 'accepts' if n(a)==n(l)=='ERR' else 'differs'); c='npm-yaml is wrong' if c[-7:]=='differs' and ok(a)==ok(g) else c; k[c]+=1; TOTAL+=c[0]=='B'
        if c[0]=='B' and k[c]<=12: print(' <<%s>> %r\n   npm %r\n   lib %r\n   blood %r'%(c,d,a[:200],l[:200],g[:200]))
    print(dict(k))
    st=lambda x:'\n'.join(l.replace(' []','').replace(' {}','').replace('+DOC ---','+DOC').replace('-DOC ...','-DOC') for l in x.split('\n'))
    vs=lambda x:re.sub(r'(=VAL(?: [&<!][^ ]*)*) ([:\'"|>])',r'\1 ~',st(x))
    nl=lambda x:re.sub(r'(=VAL(?: [&<!][^ ]*)*) ~(null|~)?\n',r'\1 ~\n',vs(x))   # empty, null and ~ are the same value
    report([(d,nl(o),nl(f)) for d,o,f in zip(cs,out,em) if o[:3]!='ERR'],lambda i,e,g:'EMIT CHANGES DOC',5)
print(TOTAL,'differences')
