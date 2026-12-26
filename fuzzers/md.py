import random,subprocess,sys,json,time,collections
S,seed,T=sys.argv[1],int(sys.argv[2]),float(sys.argv[3]); R=random; R.seed(seed); C=R.choice
inl=['a','b','foo','*','**','_','__','***','`','``',' ','  ','[','](','](/u)','](<b c>)','](/u "t")',']','![','[x]','[x][]','[y][x]','<','>','<b>','</b>','<a href="x">','<!-- c -->','<http://a.b>','<m@x.y>','&amp;','&copy;','&#35;','&#x22;','&','\\','\\*','\\[','\\\n','  \n','\n','!','(',')','"',"'",'.','1','é','“','\t','_a_','*b*','~','|',':','#','-','+','http://x.y','<?p?>','<![CDATA[x]]>','`` ` ``','$','£']
def line(n=8): return ''.join(C(inl) for _ in range(R.randint(1,n))).replace('\n','\n' if R.random()<.5 else ' ')
def block(d=2):
    r=R.random()
    if r<.28: return line()
    if r<.36: return '#'*R.randint(1,7)+C([' ','','\t'])+line(4)+C([' #',' ##','#',''])
    if r<.42: return line(3)+'\n'+C(['===','---','=','-','--- ',' ===','- -'])
    if r<.50: f=C(['```','~~~','````','``']); return C(['',' ','   ','    '])+f+C(['',' x','a b',' `'])+'\n'+line(3)+'\n'+C([f,f+'`',f+' ','',' '*4+f])
    if r<.55: return C(['---','***','* * *','_ _ _','+++','- - -','--','    ***'])
    if r<.60: return C(['    ','\t','  \t','     '])+line(3)
    if r<.67: return C(['<div>','<p>','</div>','<!-- a','<pre>','<script>','<custom>','<b>x','<?php','<!X','<table><tr>'])+C(['','\n'])+line(3)+C(['','\n-->','\n</pre>','\n</div>'])
    if r<.74: return C(['','  ','    '])+'[x]:'+C([' ','\n','',' \n '])+C(['/u','<>','<a b>','/u "t"',"/u 't\nu'",'/u (t)','/u "t" x',''])
    if d<=0: return line(4)
    b='\n'.join(block(d-1)+C(['','\n']) for _ in range(R.randint(1,3)))
    if r<.86:
        m=C(['> ','>',' > ','   > ','>\t']); ls=b.split('\n'); return '\n'.join((m if R.random()<.88 else '')+l for l in ls)
    m=C(['-','*','+','1.','1)','2.','10.','0.','123456789.']); sp=C([' ','  ','    ','     ','\t',' ']); w=len(m)+(len(sp) if sp!='\t' else 2)
    out=[]
    for _ in range(C([1,2,2,3])):
        ls=b.split('\n'); out.append(m+sp+ls[0]); out+=[(' '*(w if R.random()<.9 else R.randint(0,w+1))+l) if l else l for l in ls[1:]]
        if R.random()<.35: out.append('')
        b=block(d-1) if R.random()<.8 else ''
    return '\n'.join(out)
def doc(): return C(['\n','\n\n','\n\n']).join(block() for _ in range(C([1,1,2,2,3])))+C(['\n','\n',''])
def node(ds): return json.loads(subprocess.run(['node',S+'/npmref/cm.mjs'],input=json.dumps(ds),capture_output=True,text=True).stdout)
def bl(d):
    try: p=subprocess.run([S+'/bin/bmd','--commonmark','--unsafe-html'],input=d.encode(),capture_output=True,timeout=10); return p.stdout.decode('utf-8','replace') if p.returncode==0 else 'RC%d %s'%(p.returncode,p.stderr[:200])
    except subprocess.TimeoutExpired: return 'HANG'
def shrink(d):
    i=0; k=8
    while k:
        i=0
        while i<len(d):
            z=d[:i]+d[i+k:]
            if z and node([z])[0]!=bl(z): d=z
            else: i+=k
            if time.time()>end+25: return d
        k//=2
    return d
end=time.time()+T; n=bad=0; seen=[]
while time.time()<end:
    ds=[doc() for _ in range(300)]; ex=node(ds)
    for d,e in zip(ds,ex):
        n+=1; g=bl(d)
        if g!=e: bad+=1; seen.append(d)
print('seed',seed,'docs',n,'diff',bad)
done=set()
for d in sorted(seen,key=len)[:12]:
    d=shrink(d)
    if d in done: continue
    done.add(d); print('  %r\n     ref   %r\n     blood %r'%(d,node([d])[0],bl(d))); sys.stdout.flush()
