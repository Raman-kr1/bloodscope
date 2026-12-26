# bsed vs macOS sed on the POSIX subset both define
import random,subprocess,sys,time,collections
S,seed,T=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); R=random; R.seed(seed)
at=lambda:R.choice(['a','b','.','[ab]','[^a]','c','x','[0-9]','\\.',' '])
def rx(): 
    o=''.join(at()+R.choice(['','','','*','\\{1,2\\}']) for _ in range(R.randint(1,3)))
    if R.random()<.3: o='\\('+o+'\\)'+R.choice(['','*',at()])
    return R.choice(['','','^'])+o+R.choice(['','','$'])
def addr(): return R.choice(['']*4+['1','2','$','3','/%s/'%rx(),'2,3','1,/%s/'%rx(),'/%s/,/%s/'%(rx(),rx()),'/%s/,2'%rx(),'2,$','1!','$!','/%s/!'%rx(),'2,1','2,4!'])
def cmd(d=1):
    a=addr(); r=R.random()
    if r<.4:
        x=rx(); return a+'s/%s/%s/%s'%(x,R.choice(['','X','[&]','&&','\\&']+(['\\1','<\\1>'] if '\\(' in x else [])),R.choice(['','g','p','2','2p','gp']))
    if r<.5 and d: return a+'{\n'+'\n'.join(cmd(d-1) for _ in range(R.randint(1,3)))+'\n}'
    if r<.55: return a+'y/abc/xyz/'
    if r<.62: return R.choice(['','1','$','2','/a/'])+R.choice(['a','i'])+'\\\n'+R.choice(['T1','T2\\\nT3',' t'])
    if r<.66: return a+'c\\\nCH'
    if r<.70: return a+R.choice(['b','t','b e','t e'])
    return a+R.choice(['p','d','D','P','N','n','h','H','g','G','x','=','l','N','$!N' if not a else 'N'])
end=time.time()+T; n=0; k=collections.Counter(); bad=[]
while time.time()<end:
    n+=1; s='\n'.join(cmd() for _ in range(R.randint(1,5))); s+='\n:e' if ' e' in s else ''
    t=''.join(''.join(R.choice('aabbc x.1') for _ in range(R.randint(0,6)))+'\n' for _ in range(R.randint(0,5)))
    f=['-n'] if R.random()<.35 else []
    def go(b):
        try: p=subprocess.run([b]+f+['-e',s],input=t.encode(),capture_output=True,timeout=1); return p.returncode,p.stdout,p.stderr[:120]
        except subprocess.TimeoutExpired: return 'HANG',b'',b''
    x,y=go(S+'/bin/bsed'),go('/usr/bin/sed')
    if y[0]=='HANG' and x[0]=='HANG': k['both loop']+=1; continue
    if x[:2]!=y[:2]: bad.append((s,f,t,x,y)); k['refused' if x[0] not in(0,'HANG') else 'mac refuses' if y[0] else 'output']+=1
print('seed',seed,'scripts',n,'diff',len(bad),dict(k))
sc=collections.Counter()
for z in sorted(bad,key=lambda z:len(z[0])+len(z[2])):
    c=(z[3][0],z[4][0]); sc[c]+=1
    if sc[c]<=14: print('%r %s in=%r\n    bsed %s\n    mac  %s'%(z[0],z[1],z[2],z[3],z[4]))
