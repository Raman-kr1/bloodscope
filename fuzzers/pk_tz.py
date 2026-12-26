# time zones: pkg/time vs Python zoneinfo, same /usr/share/zoneinfo files
import random, subprocess, sys, collections
from zoneinfo import ZoneInfo, available_timezones
from datetime import datetime, timezone, timedelta
S=sys.argv[1]; random.seed(int(sys.argv[2])); N=int(sys.argv[3])
zs=sorted(z for z in available_timezones() if not z.startswith(('right/','posix/')))
Z={z:ZoneInfo(z) for z in zs}
E=datetime(1970,1,1); EU=datetime(1970,1,1,tzinfo=timezone.utc)
lo=-62135510400; hi=253402214400
lines=['zone|%s||'%z for z in zs]; exp=['ok']*len(zs)
def info(d): return '%d,%s,%s'%(d.utcoffset().total_seconds(), 'true' if d.dst() else 'false', d.tzname())
for _ in range(N):
    z=random.choice(zs); r=random.random()
    t=random.randint(lo+10**6,hi-10**6) if r<.2 else random.randint(-2500000000,4500000000)
    if r>.5: # near a transition: bisect between two random instants a year apart
        a,b=t,min(t+15000000,hi-10**6); f=lambda x:(EU+timedelta(seconds=x)).astimezone(Z[z]).utcoffset()
        if f(a)!=f(b):
            while b-a>1:
                m=(a+b)//2
                if f(m)==f(a): a=m
                else: b=m
            t=b+random.choice([-1,0,1,-3600,3600,-1800,1800])
    d=(EU+timedelta(seconds=t)).astimezone(Z[z])
    lines.append('tz|%s|%d|'%(z,t)); exp.append(info(d))
    l=t+int(d.utcoffset().total_seconds())+random.choice([0,0,3600,-3600,1799,-1])
    w=(E+timedelta(seconds=l)).replace(tzinfo=Z[z]); a=w; b=w.replace(fold=1)
    oa,ob=a.utcoffset(),b.utcoffset()
    lines.append('loc|%s|%d|'%(z,l)); exp.append('U '+info(a) if info(a)==info(b) else ('A ' if oa>ob else 'G ' if oa<ob else 'E ')+info(a)+' '+info(b))
out=subprocess.run([S+'/bin/pkgdiff'],input='\n'.join(lines)+'\n',capture_output=True,text=True)
got=out.stdout.split('\n')[:-1]; print('cases',len(lines),'got',len(got),out.stderr[:300])
bad=[(l,e,g) for l,e,g in zip(lines,exp,got) if e!=g]; print('diff',len(bad))
k=collections.Counter()
def offs(s): return [x.split(',')[0] for x in s.split()[-2:]]
for l,e,g in bad:
    c=l.split('|')[0]+(' OFFSET' if offs(e)!=offs(g) or e[0]!=g[0] else ' dstflag/name'); k[c]+=1
    if k[c]<=6: print(c,l,'| py',e,'| blood',g)
print(k)
