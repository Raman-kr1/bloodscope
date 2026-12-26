import random,subprocess,sys,collections,struct
from fractions import Fraction as F
S,seed,N=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); R=random; R.seed(seed); M=2**96
def rq(n,d,r): # round n/d to int
    s=-1 if (n<0)!=(d<0) and n else 1; n,d=abs(n),abs(d); q,m=divmod(n,d)
    if m: 
        up={'E':2*m>d or 2*m==d and q&1,'U':2*m>=d,'D':2*m>d,'Z':0,'A':1,'C':s>0,'F':s<0}[r]; q+=bool(up)
    return s*q
def fmt(m,s): 
    a=str(abs(m)).rjust(s+1,'0'); return ('-' if m<0 else '')+(a[:-s]+'.'+a[-s:] if s else a)
def fit(v,smax,r): # largest scale<=smax whose mantissa fits
    for s in range(min(smax,28),-1,-1):
        m=rq((v*10**s).numerator,(v*10**s).denominator,r)
        if abs(m)<M: return fmt(m,s)
    return 'OVF'
def num():
    s=R.choice([0,0,1,2,3,5,9,14,20,27,28]); m=R.choice([lambda:R.randrange(M),lambda:R.randrange(10**R.randint(1,28)),lambda:M-1-R.randrange(3),lambda:R.randrange(20),lambda:10**R.randint(0,28),lambda:5*10**R.randint(0,27),lambda:2**R.randint(0,95)+R.randint(-1,1),lambda:2**64+R.randint(-2,2)])()%M
    return fmt(R.choice([1,-1])*m if m else 0,s),F(0)
def P(x): 
    n=x.startswith('-'); a=x.lstrip('-'); i,_,f=a.partition('.'); return (-1 if n else 1)*int(i+f),len(f)
L=[];E=[]
for _ in range(N):
    x,_a=num(); y,_b=num(); r=R.choice('EUDZACF'); n=R.choice([0,1,2,5,10,27,28]); o=R.choice(['add','sub','mul','div','rem','cmp','mulr','divr','resc','f64','sum','norm','parse'])
    (ma,sa),(mb,sb)=P(x),P(y); a,b=F(ma,10**sa),F(mb,10**sb); fx=lambda v,s:(lambda m:fmt(m,s) if abs(m)<M else 'OVF')(rq((v*10**s).numerator,(v*10**s).denominator,r))
    if o=='parse':
        e=R.randint(-35,35); x=x+'e%d'%e if R.random()<.5 else x+''.join(R.choice('0123456789') for _ in range(R.randint(1,12))) if '.' in x else x
        i,_,ex=x.partition('e'); m,s=P(i); s-=int(ex or 0); v=F(m)*F(10)**-s; w=fit(v,max(s,0),r)
    elif o in('add','sub'): w=fit(a+b if o=='add' else a-b,max(sa,sb),r)
    elif o=='mul': w=fit(a*b,sa+sb,r) if a and b else ('v',F(0))
    elif o=='sum': r='E'; h=a+b+a if sa==sb else fit(a+b,max(sa,sb),r); z=(0,0) if sa==sb else P(h) if h!='OVF' else 0; w=fit(h if sa==sb else F(z[0],10**z[1])+a,max(sa,z[1]),r) if z else 'OVF'   # same scale: exact sum, rounded once; otherwise rounded after each step
    elif o=='div': w='DZ' if not b else fit(a/b,28,r); w=w if w in('DZ','OVF') else ('v',F(*(lambda z:(z[0],10**z[1]))(P(w))))
    elif o=='rem': 
        if not b: w='DZ'
        else: q=abs(a)%abs(b); w=('v',-q if a<0 else q)
    elif o=='cmp': w=('Ordering.Less' if a<b else 'Ordering.Greater' if a>b else 'Ordering.Equal')+' '+('true' if a==b else 'false')
    elif o=='mulr': w=fx(a*b,n)
    elif o=='divr': w='DZ' if not b else fx(a/b,n)
    elif o=='resc': w=fx(a,n)
    elif o=='f64': w=str(struct.unpack('<Q',struct.pack('<d',float(a)))[0])
    elif o=='norm': w=('v',a)
    L.append('|'.join([o,x,y,r,str(n)])); E.append(w)
p=subprocess.run([S+'/bin/decdiff'],input='\n'.join(L)+'\n',capture_output=True,text=True); O=p.stdout.split('\n')[:-1]
if len(O)!=N: print('!! stopped',p.returncode,len(O),L[len(O)] if len(O)<N else '',p.stderr[:400]); sys.exit()
k=collections.Counter(); t=collections.Counter()
for l,w,g in zip(L,E,O):
    o=l.split('|')[0]; t[o]+=1; ok=g==w
    if isinstance(w,tuple):
        if g in('OVF','DZ','BAD'): ok=(w[0]=='q' and g=='OVF' and abs(w[1])>=M-1)
        else:
            m,s=P(g); v=F(m,10**s); ok=v==w[1] if w[0]=='v' else abs(v-w[1])<F(1,10**s) and (v==w[1] or v==F(rq((w[1]*10**s).numerator,(w[1]*10**s).denominator,l.split('|')[3]),10**s))
            if ok and w[0]=='q' and v!=w[1] and s<28 and abs(m)*10<M-10: ok=False
    if not ok:
        k[o]+=1
        if k[o]<=4: print(l,'\n   want',w,'\n   got ',g)
print('seed',seed,'cases',N,'diff',dict(k),dict(t))
