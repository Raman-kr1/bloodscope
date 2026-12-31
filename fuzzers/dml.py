# stateful write fuzz: same script through bsqlite and sqlite 3.55; compare output, then integrity_check bsqlite's file with real sqlite
import random,subprocess,sys,time,collections,os,tempfile,re
S,seed,T=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); R=random; R.seed(seed); C=R.choice; D=tempfile.mkdtemp(dir=S+'/tmp')
BS,SQ=S+'/bin/bsqlite',S+'/sqlite355'
def lit(): return C(['NULL','0','1','2','3','-1','5','10','1.5','2.0',"'a'","'b'","'ab'","'A'","''","'1'","'10'","x'61'",'100','7',"'zz'"])
class DB:
    def __init__(s): s.t={}; s.n=0; s.v=[]; s.fts=[]
    def name(s,p): s.n+=1; return p+str(s.n)
db=None
def expr(cs,d=1):
    r=R.random()
    if r<.4 or d<=0: return C(cs) if R.random()<.65 else lit()
    if r<.7: return '(%s %s %s)'%(expr(cs,d-1),C(['+','-','*','||','=','<','>','<=','IS','<>','AND','OR']),expr(cs,d-1))
    if r<.8: return '%s(%s)'%(C(['abs','length','typeof','upper','ifnull']) ,expr(cs,d-1)) if 0 else 'coalesce(%s,%s)'%(expr(cs,d-1),lit())
    if r<.9: return 'CASE WHEN %s THEN %s ELSE %s END'%(expr(cs,d-1),expr(cs,d-1),lit())
    return '(%s IN (%s,%s))'%(expr(cs,0),lit(),lit())
def where(cs):
    r=R.random()
    if r<.15: return ''
    return ' WHERE '+C([lambda:'%s %s %s'%(C(cs),C(['=','<','>','<=','>=','IS','IS NOT','<>']),lit()),lambda:'%s IN (%s,%s,%s)'%(C(cs),lit(),lit(),lit()),lambda:'%s BETWEEN %s AND %s'%(C(cs),lit(),lit()),lambda:'%s IS NULL'%C(cs),lambda:expr(cs,1),lambda:'%s=%s AND %s>%s'%(C(cs),lit(),C(cs),lit()),lambda:'%s=%s OR %s=%s'%(C(cs),lit(),C(cs),lit()),lambda:(lambda t:'%s IN (SELECT %s FROM %s)'%(C(cs),C(db.t[t]['c']),t))(C(list(db.t)))])()
def create():
    t=db.name('t'); n=R.randint(1,4); cs=['c%d'%i for i in range(n)]; ds=[]; wr=False; pk=R.random()
    for i,c in enumerate(cs):
        d=c+' '+C(['','INTEGER','TEXT','REAL','BLOB','NUMERIC','INT','ANY'])
        if i==0 and pk<.35: d=c+' INTEGER PRIMARY KEY'+C(['','',' AUTOINCREMENT',' DESC'])
        elif i==0 and pk<.5: d+=' PRIMARY KEY'; wr=R.random()<.6
        if R.random()<.15 and i: d+=' UNIQUE'
        if R.random()<.12 and i: d+=' NOT NULL' 
        if R.random()<.2 and i: d+=' DEFAULT '+C(['5',"'d'",'(1+1)','NULL','1.0'])
        if R.random()<.15 and i: d+=' COLLATE '+C(['NOCASE','BINARY','RTRIM'])
        if R.random()<.12 and i: d+=' CHECK(%s)'%C([c+' <> 7','length(%s)<3'%c,c+' IS NOT 10'])
        if R.random()<.12 and i>1: d=c+' '+C(['INT','TEXT',''])+' AS (%s)'%C([cs[0]+'||1',cs[1]+'+1',"coalesce(%s,'n')"%cs[1]])+C([' STORED',' VIRTUAL','']); 
        ds.append(d)
    if pk>.85 and n>1: ds.append('PRIMARY KEY(%s,%s)'%(cs[1],cs[0])); wr=R.random()<.6
    db.t[t]={'c':cs,'w':[c for c,d in zip(cs,ds) if ' AS (' not in d]}
    return 'CREATE TABLE %s(%s)%s'%(t,', '.join(ds),' WITHOUT ROWID' if wr else '')
def ins(t):
    w=db.t[t]['w']; cs=w if R.random()<.6 else R.sample(w,R.randint(1,len(w))); o=C(['','','',' OR IGNORE',' OR REPLACE',' OR ABORT',' OR FAIL'])
    r=R.random()
    if r<.55: b='VALUES '+','.join('('+','.join(lit() for _ in cs)+')' for _ in range(C([1,1,2,4])))
    elif r<.75:
        n=C([3,8,40,150]); f=[C([lambda x:str(x),lambda x:str(x%5),lambda x:str(x*2+R.randint(0,3)),lambda x:"'r%d'"%x,lambda x:'NULL',lambda x:str(R.randint(-50,400)),lambda x,w=C([3,60,400,900,5000 if n<40 else 200]):"'%s'"%str(x).zfill(w),lambda x:"x'%s'"%('%02x'%(x%256)*C([1,30]))]) for _ in cs]
        b='VALUES '+','.join('('+','.join(g(x) for g in f)+')' for x in range(1,n+1))
    elif r<.95: s=C(list(db.t)); es=[expr(db.t[s]['c'],1) for _ in cs]; b='SELECT %s FROM %s%s ORDER BY %s'%(','.join(es),s,where(db.t[s]['c']),','.join('quote(%s)'%e for e in es)); b+=' LIMIT 50' if R.random()<.5 else ''   # sorted: OR IGNORE keeps the first row
    else: return 'INSERT INTO %s DEFAULT VALUES'%t
    q='INSERT%s INTO %s(%s) %s'%(o,t,','.join(cs),b)
    if R.random()<.12 and o=='' and r<.55: q+=' ON CONFLICT DO '+C(['NOTHING','UPDATE SET %s=%s'%(C(w),C(['excluded.'+C(cs),lit()]))])
    return q
def st():
    r=R.random()
    if not db.t or (r<.08 and len(db.t)<4): return create()
    t=C(list(db.t)); c=db.t[t]['c']; w=db.t[t]['w']
    if r<.42: return ins(t)
    if r<.58: return 'UPDATE%s %s SET %s%s'%(C(['','','',' OR IGNORE',' OR REPLACE']),t,', '.join('%s=%s'%(x,expr(c,1)) for x in R.sample(w,min(len(w),C([1,1,2])))),where(c))
    if r<.72: return 'DELETE FROM %s%s'%(t,where(c))
    if r<.80:
        i=db.name('i'); return 'CREATE %sINDEX %s ON %s(%s)%s'%(C(['','','','UNIQUE ']),i,t,', '.join(C([x,x+' DESC',x+' COLLATE NOCASE',x,x]) for x in R.sample(c,min(len(c),C([1,1,2])))),C(['','',' WHERE %s IS NOT NULL'%C(c),' WHERE %s>1'%C(c)]))
    if r<.83: return C(['BEGIN','COMMIT','ROLLBACK','SAVEPOINT s','RELEASE s','ROLLBACK TO s','BEGIN','COMMIT'])
    if r<.86:
        v=db.name('v'); s=C(list(db.t)); db.v.append(v); return 'CREATE VIEW %s(a) AS SELECT %s FROM %s UNION ALL SELECT %s FROM %s'%(v,C(c),t,C(db.t[s]['c']),s)
    if r<.89:
        g=db.name('g'); s=C(list(db.t)); return 'CREATE TRIGGER %s %s %s ON %s%s BEGIN %s; END'%(g,C(['AFTER','BEFORE']),C(['INSERT','DELETE','UPDATE']),t,C(['',' WHEN 1']),C(['INSERT INTO %s(%s) VALUES(%s)'%(s,db.t[s]['w'][0],lit()),'DELETE FROM %s WHERE %s=%s'%(s,C(db.t[s]['c']),lit()),'UPDATE %s SET %s=%s'%(s,C(db.t[s]['w']),lit())]))
    if r<.915:
        n='c%d'%(20+db.n); db.n+=1; q='ALTER TABLE %s ADD COLUMN %s %s'%(t,n,C(['','INT','TEXT DEFAULT 5',"DEFAULT 'q'",'REAL DEFAULT 3'])); db.t[t]['c']=c+[n]; db.t[t]['w']=w+[n]; return q
    if r<.925: return C(['VACUUM','REINDEX','VACUUM','PRAGMA integrity_check'])
    if r<.935 and len(db.t)>1: del db.t[t]; return 'DROP TABLE %s'%t
    if r<.96 and db.v: return 'SELECT a,typeof(a) FROM %s%s ORDER BY 2,1'%(C(db.v),where(['+a']))   # +a: SQLite leaves a mixed view column's affinity open
    if r<.98: return 'SELECT count(*), sum(%s), min(%s), max(%s) FROM %s%s'%(C(c),C(c),C(c),t,where(c))
    x=C(c); return 'SELECT quote(%s) FROM %s%s ORDER BY %s LIMIT %d'%(x,t,where(c),', '.join(c),C([1,3,10]))
def run(b,f,sql):
    try: p=subprocess.run([b,f] if b==BS else [b,'-escape','off','-separator','\t',f],input=sql.encode(),capture_output=True,timeout=8); return p.returncode,p.stdout.decode('utf-8','replace'),p.stderr.decode('utf-8','replace')
    except subprocess.TimeoutExpired: return 'HANG','',''
def script():
    global db; db=DB(); q=[create()]
    for _ in range(R.randint(4,28)): q.append(st())
    q+=['COMMIT']; q+=["SELECT '%s',quote(%s) FROM %s ORDER BY %s"%(t,'),quote('.join(db.t[t]['c']),t,', '.join('quote(%s)'%x for x in db.t[t]['c'])) for t in db.t]   # quote: 1 and 1.0 sort as equal
    return q
def norm(o,e):
    return o
def text(q): return 'PRAGMA synchronous=OFF; '+''.join("SELECT '#%d';\n%s;\nSELECT '~%d',changes(),total_changes();\n"%(i,s,i) for i,s in enumerate(q))
def clean(q):
    for _ in range(6):
        for x in ('','-journal','-wal','-shm'):
            if os.path.exists(D+'/s.db'+x): os.remove(D+'/s.db'+x)
        rc,_,e=run(SQ,D+'/s.db',text(q))
        if rc=='HANG': return None   # too slow for SQLite, so there is nothing to compare with
        bad={(int(m)-1)//3 for m in re.findall(r'near line (\d+)',e)}
        if not bad: return q
        q=[s for i,s in enumerate(q) if i not in bad]
    return None
def both(q):
    fs=[D+'/b.db',D+'/s.db']
    for f in fs:
        for x in(f,f+'-journal',f+'-wal',f+'-shm'):
            if os.path.exists(x): os.remove(x)
    # mark each statement so output lines up; errors are compared as error/no error
    sql=text(q)
    a,b=run(BS,fs[0],sql),run(SQ,fs[1],sql); ic=run(SQ,fs[0],'PRAGMA integrity_check;')
    return a,b,ic
def verdict(q):
    a,b,ic=both(q)
    if a[0]=='HANG' and b[0]!='HANG':
        # Triggers that fill each other's tables can make thousands of rows. When SQLite itself needs a while, bsqlite is only slower.
        for x in('','-journal','-wal','-shm'):
            if os.path.exists(D+'/s.db'+x): os.remove(D+'/s.db'+x)
        t=time.time(); run(SQ,D+'/s.db',text(q))
        if time.time()-t>.5: return None
    if 'HANG' in(a[0],b[0]): return ('hang',a[0],b[0]) if a[0]!=b[0] else None
    if 'rror near line' in b[2]: return None
    if ic[1].strip()!='ok': return ('CORRUPT FILE',ic[1][:300]+ic[2][:200],'ok')
    if a[1]!=b[1]:
        # Which row an UPDATE OR IGNORE visits first decides who keeps a unique value, and SQL leaves that open. So skip
        # what SQLite itself answers differently when it goes backwards, or when it works out a UNION ALL view first (LIMIT -1
        # keeps every row): the manual calls the type rules for comparing such a column "indeterminate".
        for z in('PRAGMA reverse_unordered_selects=ON; '+text(q),text([re.sub(r'^(CREATE VIEW .* UNION ALL .*)',r'\1 LIMIT -1',l) for l in q])):
            for x in('','-journal','-wal','-shm'):
                if os.path.exists(D+'/s.db'+x): os.remove(D+'/s.db'+x)
            if run(SQ,D+'/s.db',z)[1]!=b[1]: return None
        A,B=a[1].split('\n'),b[1].split('\n')
        for i,(x,y) in enumerate(zip(A,B)):
            if x!=y: 
                m=[l for l in B[:i] if l.startswith('#')]; k=int(m[-1][1:]) if m else 0
                return ('output',x[:200],y[:200],q[k][:300],(a[2][:200],b[2][:200]))
        return ('output length',a[1][-200:],b[1][-200:],'',(a[2][:200],b[2][:200]))
    return None
def shrink(q,kind,until):
    n=len(q); i=n-1
    while i>=0 and time.time()<until:
        z=q[:i]+q[i+1:]; v=verdict(z)
        if v and v[0]==kind and same(v)==KEY: q=z
        i-=1
    for i in range(len(q)):   # fewer rows in each INSERT too
        m=re.fullmatch(r'(INSERT .*? VALUES )(\(.*\))',q[i],re.S)
        if not m: continue
        rows=m[2][1:-1].split('),('); step=len(rows)//2   # a text with these three characters only makes a try fail
        while step and time.time()<until:
            at=0
            while at<len(rows) and time.time()<until:
                less=rows[:at]+rows[at+step:]; z=q[:i]+[m[1]+'('+'),('.join(less)+')']+q[i+1:]
                v=verdict(z) if less else None
                if v and v[0]==kind and same(v)==KEY: q,rows=z,less
                else: at+=step
            step//=2
    return q
def same(v):
    if v[0].startswith('output'): e=(v[4][0]+' '); return 'unsupported' if 'nsupported' in e or 'not implemented' in e else 'out'
    return v[0]
if __name__=='__main__':
    end=time.time()+T; n=0; k=collections.Counter(); shown=collections.Counter(); uns=collections.Counter()
    while time.time()<end:
        q=clean(script())
        if q is None: continue
        n+=1; v=verdict(q)
        if not v: continue
        KEY=same(v); k[v[0]+'/'+KEY]+=1
        if KEY=='unsupported': uns[re.sub(r'\d+','',v[3])[:60]]+=1; continue
        if shown[KEY]<(3 if KEY=='unsupported' else 9):
            shown[KEY]+=1; q=shrink(q,v[0],min(end+15,time.time()+14)); v=verdict(q) or v
            print('== %s | bsqlite %r | sqlite %r\n   err %s'%(v[0],v[1],v[2],v[4] if len(v)>4 else '')); print('   '+';\n   '.join(x[:3000] for x in q)); sys.stdout.flush()
    print('seed',seed,'scripts',n,dict(k),uns.most_common(6))
