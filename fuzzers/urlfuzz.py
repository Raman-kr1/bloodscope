import random,subprocess,sys,json,collections
S,seed,N=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); R=random; R.seed(seed); C=R.choice
odd=[' ','\t','\n','%','%2e','%2E','%zz','%41','\\','/','?','#','@',':','[',']','|','^','`','{','}','<','>','"',"'",'é','ß','日','\u00ad','\u3002','&','=','+',';','~','!','*','(',')','$',',','\x00','\x1f','\x7f','.','..','-','_','😀','\ufffd','%C3%A9','%00','%25']
def w(n=3): return ''.join(C(['a','b','C','1','0','x','z']) if R.random()<.8 else C(odd) for _ in range(R.randint(0,n)))
def num(): return C(['0','1','127','255','256','0x7f','0X1','01','08','0x','65535','4294967295','4294967296','0377','1e3','','00','0xffffffff','99999999999'])
def host():
    r=R.random()
    if r<.3: return C(['example.com','EXAMPLE.com','a.b','localhost','x','a.','a..b','.a','-a-','xn--nxasmq6b','xn--','xn--a','foo_bar','1.2.3.4a','a.1','a.0x1','é.com','ＥＸ.com','faß.de','a%2eb','%61.b','a b','日本。jp','a\u00adb','%C3%A9.x'])
    if r<.55: return '.'.join(num() for _ in range(C([1,2,3,4,4,4,5])))+C(['','','','.','..'])
    if r<.8:
        g=[C(['0','1','ffff','ABcd','00a','0','0','12345','g','']) for _ in range(C([8,8,8,7,6,3,9,1]))]; s=':'.join(g)
        if R.random()<.6: i=R.randint(0,len(g)); s=':'.join(g[:i])+'::'+':'.join(g[i:i+3])
        if R.random()<.3: s+=C([':','','::'])+'.'.join(num() for _ in range(C([4,4,3,5])))
        return '['+s+C(['','','','%25eth0'])+']'
    return w(6)
def path(): return ''.join('/'+C(['','.','..','%2e','%2E%2e','.%2e','a','b c','C:','C|','c:','é','a;b',w(3),w(5),'%2f','...','~x']) for _ in range(C([0,0,1,2,3,4])))
def url():
    r=R.random(); sch=C(['http','https','http','https','ws','wss','ftp','file','HTTP','foo','postgres','mailto','data','javascript','blob','non-special','a+b.c','1a','redis','h ttp','']); 
    s=sch+':'+C(['//','//','//','//','//','/','','\\\\','///','/\\','////'])
    if R.random()<.35: s+=C(['u','u:p',':p',':','u:p:q','a@b','%40',w(3),'u%3a:é',"it's:x"])+'@'
    s+=host()
    if R.random()<.4: s+=':'+C(['80','443','8080','0','','65535','65536','21','00080','8a','-1','99999','5432',' 80'])
    s+=path()
    if R.random()<.4: s+='?'+C(['','a=b',w(6),"q='x'",'a b','?','é','%zz'])
    if R.random()<.35: s+='#'+C(['','f',w(6),'#','a b','`','é'])
    if R.random()<.08: i=R.randint(0,len(s)); s=s[:i]+C(odd)+s[i:]
    if R.random()<.05: s=C([' ','\n','\x00'])+s+C([' ','\t',''])
    return s
def ref(): return C([url,url,path,lambda:'?'+w(4),lambda:'#'+w(4),lambda:'//'+host()+path(),lambda:w(5),lambda:C(['','.','..','../..','./','C|/x','/C|/x','\\x','file:x','http:x','https:/y','a:b','//','///x','\\\\h\\p','c:/..','?','#','..\\a','%2e%2e/x','http:','foo:'])])()
bases=['http://h/a/b?q#f','https://u:p@h:8/a/b/c','file:///C:/a/b','file://srv/s/t','foo://h/a/b','mailto:x','foo:/a/b','data:x y','file:///','http://[::1]/','foo:///p','non-special:opaque?q#f','ws://h','foo://h','file:///C:/']
cs=[(url(),None) if R.random()<.6 else (ref(),C(bases)) for _ in range(N)]
inp='\n'.join('p|%s|'%s.encode().hex() if b is None else 'r|%s|%s'%(s.encode().hex(),b.encode().hex()) for s,b in cs)+'\n'
p=subprocess.run([S+'/bin/urldiff'],input=inp,capture_output=True,text=True); O=p.stdout.split('\n')[:-1]
if len(O)!=N: print('!! blood stopped rc',p.returncode,len(O),'of',N,repr(cs[len(O)]) if len(O)<N else '',p.stderr[:500])
E=json.loads(subprocess.run(['node',S+'/npmref/url.mjs'],input=json.dumps(cs),capture_output=True,text=True).stdout)
F=['href','scheme','user','pass','host','port','path','search','hash','origin']; k=collections.Counter(); rows=[]; known=0
for c,e,g in zip(cs,E,O):
    # Node takes a relative URL on mailto:x or data:x, which the standard refuses; Blood's handling of xn-- is documented; Node keeps some .. in file: URLs
    if g=='ERR' and e is not None and c[1] in ('mailto:x','data:x y','non-special:opaque?q#f') or e is None and g!='ERR' and 'xn--' in c[0].lower() or e and g!='ERR' and e[0]!=bytes.fromhex(g.split('|')[0]).decode('utf-8','replace') and e[0].startswith('file:') and ('..' in c[0] or '%2e' in c[0].lower()): known+=1; continue
    if g=='ERR': 
        if e is not None: rows.append(('blood refuses',c,e[0],'ERR'))
        continue
    v=[x if i==5 else bytes.fromhex(x).decode('utf-8','replace') for i,x in enumerate(g.split('|'))]
    if e is None: rows.append(('blood accepts',c,None,v[0])); continue
    if v[7]=='?': v[7]=''
    if v[8]=='#': v[8]=''
    for i,n in enumerate(F):
        if e[i]!=v[i]: rows.append((n,c,e[i]+'   <'+e[0]+'>',v[i]+'   <'+v[0]+'>')); break
print('seed',seed,'urls',N,'valid',sum(e is not None for e in E),'diff',len(rows),'known',known,dict(collections.Counter(r[0] for r in rows)))
for r in sorted(rows,key=lambda r:len(r[1][0])+len(r[1][1] or '')):
    k[r[0]]+=1
    if k[r[0]]<=6: print(' [%s] %r base=%r\n     node  %r\n     blood %r'%(r[0],r[1][0],r[1][1],r[2],r[3]))
