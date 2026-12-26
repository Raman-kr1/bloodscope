# each program gets its own project: test, lint --fix, test again; report differences
import subprocess,sys,os,re,concurrent.futures as cf
S,src=sys.argv[1:3]; B=os.environ.get('BLOODBIN',os.path.expanduser('~/.blood/bin/blood')); head=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','')+'lint_head.txt').read(); ts=[l for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','')+src).read().split('\n') if l.strip()]
def one(i):
    d=S+'/tmp/lf_%d'%i; os.makedirs(d,exist_ok=True)
    open(d+'/package.blood','w').write('Package { name: "lf" }\n'); f=d+'/main.blood'; open(f,'w').write(head+'test "t" {\n    '+ts[i].replace('; ','\n    ')+'\n}\n')
    r=lambda *a:(lambda p:(p.returncode,p.stdout+p.stderr))(subprocess.run([B,*a],cwd=d,capture_output=True,text=True,env=dict(os.environ,BLOOD_JOBS='2')))
    a=r('test'); l=r('lint','--fix'); new=open(f).read(); b=r('test'); return i,a,l,new!=head+'test "t" {\n    '+ts[i].replace('; ','\n    ')+'\n}\n',b,new
with cf.ThreadPoolExecutor(4) as ex:
    for i,a,l,ch,b,new in ex.map(one,range(len(ts))):
        st='CHANGED-RESULT' if (a[0]==0)!=(b[0]==0) else 'same'
        print('%2d before=%d after=%d edited=%s %s | %s'%(i,a[0],b[0],ch,st,ts[i][:110]))
        if a[0]: print('      before:',re.sub(r'\s+',' ',a[1])[:260])
        if st!='same': print('      after:',re.sub(r'\s+',' ',b[1])[:300]); print(new[len(head):])
        if ch and st=='same': print('      now:',' '.join(new[len(head):].split())[:200])
        elif 'fix' in l[1] and not ch: print('      lint:',re.sub(r'\s+',' ',l[1])[:260])
