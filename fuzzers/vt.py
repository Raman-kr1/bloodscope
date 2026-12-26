# each line of data/lang_tests.txt becomes one test; syntax errors drop that test and are listed
import subprocess,re,sys,os
S,src=sys.argv[1],sys.argv[2]; W=S+'/tmp/lang'; D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data',''); head=open(D+'lang_head.txt').read()
os.makedirs(W,exist_ok=True); open(W+'/package.blood','w').write('Package { name: "%s" }\n'%re.search(r'namespace (\w+)',head)[1])
raw=open(D+src).read(); ts=[]; 
for l in raw.split('\n'):
    if l.startswith('let ') or l.startswith('assert') or l.startswith('provide'): ts.append(l)
    elif l.strip() and ts: ts[-1]+='\n'+l
env=dict(os.environ); drop=[]
B=[os.environ.get('BLOODBIN',os.path.expanduser('~/.blood/bin/blood')),'--all-errors']
def write():
    t=head; at=[]; 
    for i,b in enumerate(ts):
        if i in drop: continue
        at.append((t.count('\n')+1,i)); t+='test "t%d" { %s }\n'%(i,b)
    open(W+'/main.blood','w').write(t); return at
def run(*a):
    p=subprocess.run(B+list(a),cwd=W,capture_output=True,text=True,env=env); return p.stdout+p.stderr
for _ in range(40):
    at=write(); o=run('check')
    if '[load]' not in o: break
    m=re.search(r'\[load\] (.*?)main\.blood:(\d+)',o,re.S); L=int(m.group(2)); i=[j for n,j in at if n<=L]
    if not i: print('HEAD',o[:600]); sys.exit()
    drop.append(i[-1]); print('LOAD t%d %s\n     %s'%(i[-1],re.sub(r'\s+',' ',o.split('\n')[0])[:230],ts[i[-1]][:200]))
seen=set()
for m in re.finditer(r'^\[(\w+)\] (.*?) at main\.blood:(\d+):(\d+)',o,re.M):
    L=int(m.group(3)); i=[j for n,j in at if n<=L]
    if i: drop.append(i[-1]) if i[-1] not in drop else None; print('CHECK t%d %s :%s\n     %s'%(i[-1],m.group(2)[:300],m.group(4),ts[i[-1]][:260]))
    else: print('HEAD',m.group(0)[:300])
write()
for e in sys.argv[3:] or ['vm','dev','release']:
    a={'vm':['--engine','vm'],'dev':['--engine','native','--dev'],'release':['--engine','native','--release']}[e]
    o=run('test',*a); print('==',e,o.strip().split('\n')[-1][:200])
    for l in o.split('\n'):
        if re.match(r'\s*(fail|FAIL|\[)',l): print('   ',l[:300])
