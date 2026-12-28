import random,subprocess,sys,os,time,collections,shutil
S,seed,T=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); R=random; R.seed(seed); C=R.choice
CL='/usr/bin/rg' if sys.platform=='linux' else os.path.realpath('/opt/homebrew/bin/claude')
D=S+'/tmp/rg%d'%seed; shutil.rmtree(D,ignore_errors=True); os.makedirs(D)
names=['a','b','c.txt','d.rs','.h','e.py','ab','foo','foo.txt','x y','[z]','É.md','bar','t.c','build','target']
words=['foo','Foo','bar','a','ab','aab','foo_bar','1','12','é','É','ß','x','--',' ','  ','\t','.','foo bar','fo','oo','K','\u212a','-','(','日本']
globs=['*','*.txt','*.rs','a','a/','/a','a/*','a/**','**/a','**/a/**','a/b','!a','!*.txt','!foo','foo*','?','[ab]','[!a]','{a,b}','*.{txt,rs}','/*','!/a','b/','**','a/**/b','\\!a','f[o-z]o','*.t?t','/a/b','!/a/b','foo/','.h','!.h','[z]','\\[z\\]','a//b','a/','*/b','*/','!*/','a**','**b','a ','a\\ ','#x','x y','/**/a','[[]z]','{foo,bar}*','!b/**']
def tree():
    d=D+'/t'; shutil.rmtree(d,ignore_errors=True); os.makedirs(d); 
    if R.random()<.8: os.makedirs(d+'/.git')
    ds=[d]
    for _ in range(R.randint(1,5)):
        p=C(ds)+'/'+C(names)
        if not os.path.exists(p): os.makedirs(p); ds.append(p)
    for _ in range(R.randint(3,10)):
        p=C(ds)+'/'+C(names)
        if not os.path.exists(p): open(p,'wb').write(C(['\n','\n','\r\n']).join(''.join(C(words) for _ in range(R.randint(0,5))) for _ in range(R.randint(1,6))).encode()+C([b'\n',b'\n',b'']))
    for x in ds:
        if R.random()<.5: open(x+'/'+C(['.gitignore','.gitignore','.ignore','.rgignore']),'w').write(''.join(C(globs)+C(['\n','\n','\n',' \n','\r\n']) for _ in range(R.randint(1,4))))
def pat(): return C(['foo','a','ab|foo','fo+','\\bfoo','\\w+','^','$','^foo','bar$','.','a*','é','\\d+','(a)(b)?','(?i)foo','[^a]','\\s','k','foo bar','^$','x*$','oo|foo','\\bé','(?P<n>fo)o','a|ab|aab','--','\\w+$','\\W'])
def args():
    a=['--no-config','--sort','path']
    if R.random()<.4: return a+['--files']+walk()+paths()
    for f,p in [('-i',.12),('-S',.08),('-v',.1),('-w',.18),('-x',.08),('-F',.06),('-n',.5),('-o',.2),('-c',.08),('-l',.05),('--column',.12),('-b',.08),('--vimgrep',.05),('--count-matches',.06),('--files-without-match',.03),('--heading',.06),('-U',.08),('--trim',.05),('--crlf',.08),('--no-unicode',.05),('--passthru',.05),('-0',.03),('-H',.05),('-I',.05),('--include-zero',.03),('--json',0)]:
        if R.random()<p: a.append(f)
    if R.random()<.15: a+=[C(['-A','-B','-C']),str(R.randint(0,2))]
    if R.random()<.08: a+=['-m',C(['1','2'])]
    if R.random()<.15: a+=['-r',C(['X','$1','${n}','[$0]','$$','$1a','${1}a',''])]
    if R.random()<.06: a+=['-M',C(['3','8'])]+(['--max-columns-preview'] if R.random()<.5 else [])
    a+=sum((['-e',pat()] for _ in range(C([1,1,1,2]))),[])
    return a+(walk() if R.random()<.3 else [])+paths()
def walk():
    a=[]
    for f,p in [('--hidden',.4),('--no-ignore',.06),('--no-ignore-vcs',.06),('--no-ignore-parent',.06),('--no-require-git',.2),('--glob-case-insensitive',.05),('-L',.05)]:
        if R.random()<p: a.append(f)
    for _ in range(C([0,0,1,1,2])): a+=['-g',C(globs)]
    if R.random()<.1: a+=['-d',C(['0','1','2'])]
    if R.random()<.08: a+=[C(['-t','-T']),C(['rust','py','txt','c','md'])]
    if R.random()<.05: a+=['--iglob',C(globs)]
    return a
def paths():
    if R.random()<.7: return []
    return [C(['.','./','a','./a','a/','b','foo','../t','c.txt'])]
def run(exe,argv0,a):
    try: p=subprocess.run([argv0]+a,executable=exe,cwd=D+'/t',stdin=subprocess.DEVNULL,capture_output=True,timeout=10); return p.returncode,p.stdout.decode('utf-8','replace'),p.stderr.decode('utf-8','replace')
    except subprocess.TimeoutExpired: return 'HANG','',''
end=time.time()+T; n=0; k=collections.Counter(); rows=[]
while time.time()<end:
    tree()
    for _ in range(12):
        a=args(); r=run(CL,'rg',a); b=run(S+'/bin/bgrep','bgrep',a); n+=1
        if r[:2]!=b[:2]:
            kind='files' if '--files' in a else 'search'
            if b[0]==2 and r[0]!=2: kind+='-refused'
            k[kind]+=1
            # drop flags that are not needed
            i=3
            while i<len(a):
                for w in (2,1):
                    z=a[:i]+a[i+w:]; r2,b2=run(CL,'rg',z),run(S+'/bin/bgrep','bgrep',z)
                    if r2[0]!=2 and r2[:2]!=b2[:2] and (b2[0]==2)==(b[0]==2) and ('--files' in z)==('--files' in a) and ('--files' in z or '-e' in z): a=z; break
                else: i+=1
            r=run(CL,'rg',a); b=run(S+'/bin/bgrep','bgrep',a)
            files={os.path.relpath(os.path.join(x,f),D+'/t'):open(os.path.join(x,f),'rb').read()[:80] for x,_,fs in os.walk(D+'/t') for f in fs}
            rows.append((kind,a[3:],r,b,files,os.path.exists(D+'/t/.git')))
print('seed',seed,'runs',n,dict(k)); seen=collections.Counter()
for kind,a,r,b,f,g in sorted(rows,key=lambda x:(len(x[1]),len(str(x[4])))):
    key=(kind,tuple(x for x in a if x.startswith('-')))
    seen[key]+=1
    if seen[key]>2 or sum(seen.values())>40: continue
    dif=sorted(set(r[1].split('\n'))^set(b[1].split('\n')))[:5]
    print(' [%s] git=%s %r\n    rg %s %r\n    bg %s %r %r\n    diff %r\n    tree %r'%(kind,g,a,r[0],r[1][:160],b[0],b[1][:160],b[2][:120],dif,f if len(str(f))<700 else str(f)[:700]))
