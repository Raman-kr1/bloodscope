import random,subprocess,sys,gzip,zlib,collections,math
from fractions import Fraction as Q
S,mode,seed,N=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); R=random; R.seed(seed); C=R.choice; M=1000000007
def run(ls):
    p=subprocess.run([S+'/bin/newdiff'],input='\n'.join(ls)+'\n',capture_output=True,text=True); o=p.stdout.split('\n')[:-1]
    if len(o)!=len(ls): print('!! stopped rc',p.returncode,len(o),'of',len(ls),p.stderr[:600])
    return o
B=str
def dg(xs):
    h=0
    for x in xs: h=(h*31+x+1)%M
    return h
def T(b): return 'true' if b else 'false'
base=[0,65536,131072,4294901760]
def val():
    b=C(base[:3] if R.random()<.95 else base); return b+C([0,1,2,63,64,65,4095,4096,65535,65534,R.randint(0,65535),R.randint(0,200),R.randint(0,5000)])
def rng():
    a=val(); r=R.random()
    if r<.5: b=a+C([0,1,2,63,64,65,100,4095,4096,4097,5000])
    elif r<.9: b=val()
    else: a=C(base)//1; b=a+65536*C([1,1,2])
    return (min(a,b),min(max(a,b),1<<32))
def many():
    r=R.random()
    if r<.4: return [val() for _ in range(R.randint(0,30))]
    if r<.7: a=val(); return [min(a+i*C([1,1,2,1]),4294967295) for i in range(C([5,300,4096,4097]))]
    x=[val() for _ in range(C([10,200]))]+list(range(65536,65536+C([10,70,5000]))); R.shuffle(x); return x
def bits():
    s=[set(),set(),set()]; ops=[]; out=''
    for _ in range(R.randint(3,16)):
        k=R.randrange(3); c=C('iidmmmSRRRDDFFooOcksnCUIMXuupexYZqqq'); e=''
        if c in 'idck': x=val(); ops.append(f'{c} {k} {x}')
        if c=='i': e=T(x not in s[k]); s[k].add(x)
        elif c=='d': e=T(x in s[k]); s[k].discard(x)
        elif c=='c': e=T(x in s[k])
        elif c=='k': e=str(x)+'?' ; ranks=(sum(1 for y in s[k] if y<=x),sum(1 for y in s[k] if y<x)); e=str(ranks[RK])
        elif c in 'mS': xs=many(); ops.append(f'{c} {k} {",".join(map(str,xs))}'); s[k]=(s[k] if c=='m' else set())|set(xs)
        elif c in 'RDFC':
            a,b=rng(); ops.append(f'{c} {k} {a} {b}'); r=set(range(a,b)) if b-a<=140000 else None
            if r is None: ops.pop(); continue
            if c=='R': s[k]=s[k]|r
            elif c=='D': s[k]=s[k]-r
            elif c=='F': s[k]=s[k]^r
            else: e='%d,%s'%(len(s[k]&r),T(r<=s[k]))
        elif c in 'oO': ops.append(f'{c} {k}')
        elif c=='s': o=sorted(s[k]); i=C([0,1,len(o),max(0,len(o)-1),R.randint(0,len(o)+1)]); ops.append(f's {k} {i}'); e=str(o[i]) if i<len(o) else '-'
        elif c=='n': x=val(); ops.append(f'n {k} {x}'); g=[y for y in s[k] if y>=x]; e=str(min(g)) if g else '-'
        elif c in 'UIMXupexYZq':
            j=R.randrange(3); t=R.randrange(3); ops.append(f'{c} {k} {j} {t}'); a,b=s[k],s[j]
            if c in 'Uu': s[t]=a|b
            elif c in 'Ip': s[t]=a&b
            elif c in 'Me': s[t]=a-b
            elif c in 'Xx': s[t]=a^b
            elif c=='Y': s[t]=s[0]|s[1]|s[2]
            elif c=='Z': s[t]=s[0]&s[1]&s[2]
            else: e='%d,%d,%d,%d,%s,%s,%s'%(len(a&b),len(a|b),len(a-b),len(a^b),T(not a&b),T(a<=b),T(a==b))
        out+=e+'|'
    for x in s:
        o=sorted(x); out+='%d:%d:%d:%s:%s:true:true|'%(len(o),dg(o),len(o),o[0] if o else '-',o[-1] if o else '-')
    return 'b#'+';'.join(ops),out
RK=0
def f(q): return str(q.numerator) if q.denominator==1 and 0 else '%d/%d'%(q.numerator,q.denominator)
def rat():
    def n(): return C([0,1,-1,2,3,2**31,2**32,2**62,2**63-1,-2**63,2**63,2**64-1,2**64,-2**64,R.getrandbits(C([4,16,33,63,64,65,100,130])),-R.getrandbits(C([4,16,33,63,64,90]))])
    def d(): return C([1,1,2,4,8,2**31,2**32,2**62,2**63,2**64,2**65,3,6,12,2**20*3,R.getrandbits(C([4,16,33,63,64,65]))or 1])
    a,b=(n(),d()),(n(),d()); x,y=Q(*a),Q(*b)
    if R.random()<.2: b=(b[0],a[1]); y=Q(*b)
    dv=f(x/y) if y else 'DZ'
    if y: q=x/y; t=abs(q.numerator)//q.denominator*(1 if q>=0 else -1); rm=f(x-y*t)
    else: rm='DZ'
    return 'r#%d/%d#%d/%d'%(a+b),' '.join([f(x),f(y),f(x+y),f(x-y),f(x*y),str((x>y)-(x<y)),f(Q(math.floor(x))),f(Q(math.ceil(x))),f(Q(round(x))),f(x**3),dv,rm])
def gz():
    data=b''; out=b''; m=C([1,1,1,2,3])
    for _ in range(m):
        k=C([0,1,10,300,5000,40000,70000]); r=R.random()
        p=bytes(R.getrandbits(8) for _ in range(k)) if r<.25 else (bytes(C(b'ab') for _ in range(min(k,5000)))*(k//5000+1))[:k] if r<.5 else (b'hello world %d '%R.randint(0,9)*(k//10+1))[:k] if r<.7 else b''.join(b'%d,'%R.randint(0,C([9,999])) for _ in range(k//3+1))[:k]
        co=zlib.compressobj(C([0,1,6,9]),8,C([31,31,25,27]),C([1,8,9]),C([0,0,1,2,3,4]))
        z=b''; i=0
        while i<len(p): n=C([100,3000,50000]); z+=co.compress(p[i:i+n])+(co.flush(C([zlib.Z_SYNC_FLUSH,zlib.Z_FULL_FLUSH])) if R.random()<.3 else b''); i+=n
        data+=z+co.flush(); out+=p
    good=True
    if R.random()<.15:
        i=R.randrange(len(data)); data=data[:i] if R.random()<.5 else data[:i]+bytes([data[i]^(1<<R.randrange(8))])+data[i+1:]
        try:
            o=b''; z=data; m=0
            while z: q=zlib.decompressobj(31); o+=q.decompress(z); assert q.eof; z=q.unused_data; m+=1
            assert m; out=o
        except Exception: good=False
    cuts=','.join(str(C([1,1,2,3,7,8,9,64,1000,32768,100000])) for _ in range(R.randint(1,5)))
    if len(data)>3000 and cuts.replace('1','').strip(',')=='' : cuts='1,500'
    return 'g#%s#%s#%d'%(data.hex(),cuts,C([0,0,0,1000,70000,37])),('%d:%d:%d'%(len(out),dg(out),m) if good else 'ERR')
if mode=='b':
    RK=1 if run(['b#i 0 5;k 0 5'])[0].split('|')[1]=='0' else 0
cs=[{'b':bits,'r':rat,'g':gz}[mode]() for _ in range(N)]; O=run([c[0] for c in cs]); bad=[(c,o) for c,o in zip(cs,O) if c[1]!=o]
print(mode,'seed',seed,'cases',len(O),'diff',len(bad),'errs',sum(o=='ERR' for o in O))
for (l,e),o in sorted(bad,key=lambda z:len(z[0][0]))[:4]: print('  ',l[:700],'\n     want ',e[:500],'\n     blood',o[:500])
