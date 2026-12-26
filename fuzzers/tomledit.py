# property: parse(edit(doc)) == edit(parse(doc)); every comment survives
import random,subprocess,sys,json,time,copy,collections,re
from pip._vendor import tomli
S,seed,T=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); R=random; R.seed(seed); B=S+'/bin/btoml'
K=['a','b','c','d','"x.y"',"'q'",'a-1']; bare=lambda k:k.strip('"\'')
def key(n=2): return '.'.join(R.choice(K) for _ in range(R.choice([1,1,1,n])))
cn=[0]
def cm():
    if R.random()<.7: return ''
    cn[0]+=1; return R.choice([' ','  ',''])+'# c%d'%cn[0]
def val(d=2,ml=True):
    r=R.random()
    if d and r<.2:
        sep=R.choice([', ',',']+([',\n  ',', # z\n '] if ml else [])); 
        return '['+R.choice(['','\n' if ml else ' '])+sep.join(val(d-1,ml) for _ in range(R.randint(0,3)))+R.choice(['','\n' if ml else ' '])+']'
    if d and r<.35:
        ks=R.sample(K,R.randint(0,3)); return '{'+R.choice([' ',''])+', '.join(k+' = '+val(d-1,False) for k in ks)+R.choice([' ',''])+'}'
    return R.choice(['1','2.5','true','"s"',"'l'",'"""\nm\nn"""',"'''x'''",'1979-05-27','"#n"','"a]b"','"}"'])
def doc():
    o=[]
    for _ in range(R.randint(1,8)):
        r=R.random()
        if r<.2: o.append(R.choice(['','','  '])+'['+key(3)+']'+cm())
        elif r<.32: o.append('[['+key()+']]'+cm())
        elif r<.4: o.append(R.choice(['','# only %d'%len(o)]))
        else: o.append(R.choice(['','','  '])+key()+R.choice([' = ','='])+val()+cm())
    return R.choice(['\n','\n','\n','\r\n']).join(o)+R.choice(['\n','\n',''])
def paths(v,p=()):
    if p: yield p
    if isinstance(v,dict):
        for k,x in v.items(): yield from paths(x,p+(k,))
    elif isinstance(v,list):
        for i,x in enumerate(v): yield from paths(x,p+(i,))
def ps(p): return ''.join(('[%d]'%x if isinstance(x,int) else ('.' if i else '')+(x if re.fullmatch('[A-Za-z0-9_-]+',x) else '"%s"'%x)) for i,x in enumerate(p))
def run(args,d):
    p=subprocess.run([B]+args,input=d.encode(),capture_output=True,timeout=10); return p.returncode,p.stdout.decode('utf-8','replace'),p.stderr.decode('utf-8','replace')
end=time.time()+T; n=0; k=collections.Counter(); found=[]
while time.time()<end:
    d=doc()
    try: j=tomli.loads(d)
    except Exception: continue
    n+=1; allp=list(paths(j)); op=R.choice(['set','set','new','del'])
    if op!='new' and not allp: continue
    want=copy.deepcopy(j)
    if op=='new':
        base=R.choice([()]+[p for p in allp if isinstance(get(want,p) if 0 else __import__('functools').reduce(lambda a,b:a[b],p,want),dict)]); p=base+tuple(R.choice(['n1','n2','z z']) for _ in range(R.choice([1,1,2])))
    else: p=R.choice(allp)
    v=val(1,False); vv=tomli.loads('x='+v)['x']; c=want
    try:
        for x in p[:-1]: c=c.setdefault(x,{}) if isinstance(c,dict) else c[x]
        if op=='del': del c[p[-1]]
        else: c[p[-1]]=vv
    except Exception: continue
    rc,out,err=run(['--del',ps(p)] if op=='del' else ['--set',ps(p)+'='+v],d)
    if rc: k[op+' refused: '+re.sub(r'[\d"\'].*','',err.strip())[:70]]+=1; cls='refused '+re.sub(r'\d+','N',err.strip())[-60:]; got=None; 
    else:
        try: got=tomli.loads(out)
        except Exception as e: got='INVALID '+str(e)
        if op=='del' and got!=want and not isinstance(got,str):
            pr=lambda v:{a:b for a,b in ((a,pr(b)) for a,b in v.items()) if b not in({},[])} if isinstance(v,dict) else [pr(x) for x in v] if isinstance(v,list) else v
            if pr(got)==pr(want): k['del dropped empty container']+=1; continue
        if got==want: 
            lost=[x for x in re.findall(r'# c\d+',d) if not re.search(x+r'\b',out)]
            if lost and op!='del' and not isinstance(vv,(dict,list)): found.append(('COMMENT LOST',op,d,ps(p)+('='+v if op!='del' else ''),out,lost)); k['COMMENT LOST']+=1
            continue
        cls='INVALID OUTPUT' if isinstance(got,str) else 'WRONG VALUE'; k[cls+' '+op]+=1
    if cls.startswith('refused') and re.search(r'existing table|cannot extend|inline',err): continue
    found.append((cls,op,d,ps(p)+('='+v if op!='del' else ''),out if not rc else err,want))
print('seed',seed,'edits',n,dict(k)); sh=collections.Counter()
for f in sorted(found,key=lambda f:len(f[2])):
    c=f[0]+f[1]; sh[c]+=1
    if sh[c]<=2: print('== %s | %s %s\n   doc  %r\n   out  %r\n   want %s'%(f[0],f[1],f[3],f[2],f[4][:300],str(f[5])[:200]))
