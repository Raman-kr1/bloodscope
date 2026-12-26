# property: applying bdiff's own output (via patch, ed, bdiff --apply) to A must give B; option results vs /usr/bin/diff
import random,subprocess,sys,time,collections,os,tempfile
S,seed,T=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); R=random; R.seed(seed); D=tempfile.mkdtemp(dir=S+'/tmp'); os.chdir(D)
L=['a','b','c','','  x','x ','X','a b','a  b','\tq','.','..','+p','-m','--- a','+++ b','@@ -1 +1 @@','é','\\ No newline at end of file','}','{','1','d','x\r']
def text(n): return [R.choice(L) for _ in range(n)]
def mut(a):
    b=list(a)
    for _ in range(R.randint(0,5)):
        i=R.randint(0,len(b)); r=R.random()
        if r<.4: b[i:i]=text(R.randint(1,3))
        elif r<.7: del b[i:i+R.randint(1,3)]
        elif b and i<len(b): b[i]=R.choice([b[i]+' ',b[i].upper(),' '+b[i],R.choice(L)])
    return b
def w(f,x,nl):
    s='\n'.join(x)+('\n' if x and nl else ''); open(f,'wb').write(s.encode()); return s.encode()
def sh(c,**k): p=subprocess.run(c,capture_output=True,timeout=20,**k); return p.returncode,p.stdout,p.stderr
end=time.time()+T; n=0; k=collections.Counter(); bad=[]
while time.time()<end:
    n+=1; a=text(R.choice([0,1,3,8,20])); b=mut(a); A=w('a',a,R.random()<.85); B=w('b',b,R.random()<.85)
    c=R.choice([0,1,3,3,5]); fl=['-d'] if R.random()<.2 else []
    rc,o,e=sh([S+'/bin/bdiff','-U',str(c),'a','b']+fl)
    if rc!=(A!=B): bad.append(('exit code',A,B,(rc,o)))
    if A!=B:
        open('p','wb').write(o)
        r2,o2,e2=sh([S+'/bin/bdiff','--apply','p','a'])
        if o2!=B: bad.append(('bdiff --apply -U%d'%c,A,B,(r2,o2,e2,o)))
        if c>0 and b'\r' not in A+B:
            open('t','wb').write(A); r3,o3,e3=sh(['patch','-s','-f','t','p'])
            if not os.path.exists('t') : got=b''
            else: got=open('t','rb').read()
            if got!=B: bad.append(('patch(1) -U%d'%c,A,B,(r3,o3,e3,o)))
        if A.endswith(b'\n') and (B.endswith(b'\n')) and b'\r' not in A+B:
            r4,o4,e4=sh([S+'/bin/bdiff','-e','a','b']); open('t','wb').write(A)
            r5,o5,e5=sh(['ed','-s','t'],input=o4+b'w\nq\n')
            if open('t','rb').read()!=B: bad.append(('ed script',A,B,(r5,o5,e5,o4)))
    f=R.choice([['-w'],['-b'],['-i'],['-Z'],['-B'],['-w','-B'],['-b','-i'],['--strip-trailing-cr'],['-b','-B']])
    m=R.choice([[],['-u'],['-c'],['-n'],['-e'],['-y','-W','40'],['-u','-p'] if 0 else []])
    x=sh([S+'/bin/bdiff']+f+m+(['-L','a','-L','b'] if m in(['-u'],['-c']) else [])+['a','b']); y=sh(['/usr/bin/diff']+f+m+(['-L','a','-L','b'] if m in(['-u'],['-c']) else [])+['a','b'])
    if x[0]!=y[0]: bad.append(('status vs diff '+' '.join(f),A,B,(x,y)))
    elif x[1]!=y[1]: k['text differs '+' '.join(m)]+=1
    for q in('t','t.orig','t.rej','p'):
        if os.path.exists(q): os.remove(q)
print('seed',seed,'pairs',n,'bad',len(bad),dict(k),dict(collections.Counter(z[0] for z in bad))); sc=collections.Counter()
for z in sorted(bad,key=lambda z:len(z[1])+len(z[2])):
    sc[z[0]]+=1
    if sc[z[0]]<=2: print('== %s\n  A %r\n  B %r\n  %s'%(z[0],z[1],z[2],str(z[3])[:600]))
