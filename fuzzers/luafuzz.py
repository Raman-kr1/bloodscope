import random, subprocess, sys, collections, re
S,kind,seed,N=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4]); R=random; R.seed(seed)
PRE='''local function V(v) local t=type(v) if t=="string" then return '"'..v:gsub("[^%w%p ]",function(c) return "\\\\"..c:byte() end)..'"' elseif t=="number" then return string.format("%.17g",v) elseif t=="table" or t=="function" then return t else return tostring(v) end end
local function P(...) local r={} for i=1,select("#",...) do r[i]=V((select(i,...))) end print(table.concat(r,",")) end
'''
def q(s): return '"'+''.join(c if c.isalnum() or c in ' .,-+*%[]()^$_:=<>/' else '\\%03d'%ord(c) for c in s)+'"'
def word(): return ''.join(R.choice('aabbc012 .,-_%x\n\0\xe9A') for _ in range(R.randint(0,9)))
def pat():
    o=''; depth=0
    if R.random()<.15: o='^'
    for _ in range(R.randint(1,4)):
        r=R.random()
        if r<.12: o+='('; depth+=1; 
        if r<.05: o+=')'; depth-=1; continue
        a=R.choice(['a','b','.','%a','%d','%s','%w','%W','%p','%x','[ab]','[^a]','[a-c]','[%d_]','[^%s]','[]a]','[a-]','%.','%%','-',' ','%l','%u','%c','%A','%D','%S','%z'])
        if R.random()<.08: a=R.choice(['%b()','%bab','%f[%w]','%f[%W]','%f[a]','%1','%0','[a','%','%g','[%a-z]','[a-%d]','[^]]','[%]'])
        o+=a
        if a[:2] not in('%b','%f','%1') : o+=R.choice(['']*5+['*','+','-','?'])
        if depth and R.random()<.5: o+=')'; depth-=1
    o+=')'*depth
    if R.random()<.15: o+='$'
    if R.random()<.02: o+=R.choice(['(',')','$','^'])
    return o
def num(): return R.choice(['0','1','-1','2','3','5','-3','10','255','256','65','0.5','-0.5','2.5','1e15','1e100','-1e100','1/0','-1/0','2^53','2^31','-2^31','2^63','1e14','123456789012345','0.1','1e-5','1e-300','100','3.999','-7','1e16','(0/0)','2^32'])
def sm(): return R.choice(['0','1','-1','2','3','-2','4','5','-4','9','-9','100','-100','2.5','1.9','-1.5'])
def st(): return q(word())
def nstr(): return R.choice(['"10"','" 10 "','"0x1F"','"0x"','"1e2"','"1e"','"."','".5"','"5."','"-3"','"- 3"','"+3"','"1 2"','""','" "','"1e400"','"0b1"','"-0"','"\\t7\\n"','"1_0"','"0xfffffffffffffffff"','"-0x10"','"1e-400"','"z"','"ff"','"08"','"1f"','"1..2"'])
def any_(): return R.choice([num,sm,st,nstr,lambda:R.choice(['nil','true','false','{}','print'])])()
def fmt():
    s=''
    a=[]
    for _ in range(R.randint(1,2)):
        s+=R.choice(['',' ','a','%%'])
        c=R.choice('ddiuxXoceEfgGgqss'); f=''.join(R.sample('-+ #0',R.randint(0,2))); w=R.choice(['','','3','10','1','02','20']); p=R.choice(['','','','.','.0','.3','.10','.1','.20'])
        s+='%'+f+(w if w else '')+(p if c not in 'cq' else '')+(c)
        a.append(num() if c in 'diuxXoceEfgG' and R.random()<.93 else R.choice([st,nstr,num])())
        if c=='c': a[-1]=R.choice(['65','66','97','300','-1'])
        if c in 'uxXo' and a[-1][0]=='-' : a[-1]='7'
        if c in 'diuxXo' and re.search(r'e1|/0|2\^63|0/0|1e16',a[-1]): a[-1]='42'
    return q(s).replace('\\035','#')+', '+', '.join(a)
def call():
    r=R.random()
    if r<.30:
        f=R.choice(['find','match','gsub','gmatch','find','match'])
        if f=='gmatch': return 'local n=0 for a,b in string.gmatch(%s,%s) do P(a,b) n=n+1 if n>20 then break end end'%(st(),q(pat()))
        if f=='gsub':
            rep=R.choice([lambda:q(R.choice(['','x','%0','%1','%0%0','[%1]','%2','%%','a%0b'])),lambda:'function(a,b) return %s end'%R.choice(['a','nil','false','b','"<"..a..">"','#a']),lambda:'{a="X",b=false,["1"]=5,ab="Y"}'])()
            return 'P(string.gsub(%s,%s,%s%s))'%(st(),q(pat()),rep,R.choice(['','','',','+sm()]))
        return 'P(string.%s(%s,%s%s))'%(f,st(),q(pat()),R.choice(['','',','+sm(),','+sm()+',true' if f=='find' else ''])) 
    if r<.45: return 'P(string.format(%s))'%fmt()
    if r<.52: return 'P(string.%s(%s,%s,%s))'%(R.choice(['sub','byte','sub']),st(),sm(),sm())
    if r<.56: return 'P(string.%s(%s))'%(R.choice(['rep','rep'])  ,st()+','+R.choice(['0','1','3','-1','2.7','"2"','nil']))
    if r<.60: return 'P(string.%s(%s))'%(R.choice(['upper','lower','reverse','len']),R.choice([st(),num(),nstr(),any_()]))
    if r<.68: return 'P(tonumber(%s%s))'%(R.choice([nstr,nstr,num,any_])(),R.choice(['','','',',10',',16',',36']))
    if r<.74: return 'print(%s, -(%s), %s)'%(num(),num(),R.choice(['1e15','1e14','123456.789e3','0.1+0.2','1/3','100000000000000','1e15+0.5','-0','0/0~=0/0','2^63','1e300*1e10','5%-3','-5%3','5.5%-2','-6%2','5%(1/0)','-5%(1/0)','2^0.5','10^2','-2^2']))
    if r<.80: return 'P(%s %s %s)'%(R.choice([num,nstr,any_])(),R.choice(['+','-','*','/','%','^','..','==','~=','<','<=','>','>=','and','or']),R.choice([num,nstr,any_])())
    if r<.86 and False or r<.86: return 'P(math.%s)'%R.choice(['floor(%s)'%num(),'ceil(%s)'%num(),'abs(%s)'%num(),'max(%s,%s)'%(num(),num()),'min(%s,%s)'%(num(),any_()),'fmod(%s,%s)'%(num(),num()),'modf(%s)'%num(),'frexp(%s)'%num(),'ldexp(%s,%s)'%(num(),sm()),'sqrt(%s)'%num(),'pow(%s,2)'%num(),'max()','floor(%s)'%nstr()])
    if r<.90: return 'P(select(%s,%s))'%(R.choice([sm(),'"#"','"x"']),','.join(any_() for _ in range(R.randint(1,3))))
    if r<.94: return 'P(unpack({%s}%s))'%(','.join(any_() for _ in range(R.randint(0,4))),R.choice(['',','+R.choice(['1','2','0','-1']),',1,'+R.choice(['0','2','6'])]))
    t='{%s}'%','.join(R.choice([sm(),sm(),st(),q('b'),q('a')]) for _ in range(R.randint(0,5)))
    return R.choice(['P(table.concat(%s%s))'%(t,R.choice(['',',","',',%s,%s,%s'%(q('-'),R.choice(['1','2','0']),R.choice(['1','2','3','9'])),',1'])),
      'local t=%s P(table.remove(t%s)) P(#t,unpack(t))'%(t,R.choice(['',',1',',2'])),'local t=%s table.insert(t,%s%s) P(#t,unpack(t))'%(t,R.choice(['','1,']),any_().replace('nil','7')),
      'local t={%s} table.sort(t%s) P(unpack(t))'%(','.join(R.choice(['3','1','2.5','-1','10','0']) for _ in range(R.randint(0,8))),R.choice(['',',function(a,b) return a>b end'])),
      'local t={%s} table.sort(t) P(unpack(t))'%','.join(st() for _ in range(R.randint(0,6))),'P(table.maxn(%s))'%t,'P(#%s)'%t])
# --- programs
class G:
    def __init__(s): s.v=[]; s.n=0
    def new(s): s.n+=1; return 'v%d'%s.n
    def e(s,d=3):
        r=R.random()
        if d<=0 or r<.28: return R.choice(s.v) if s.v and R.random()<.65 else R.choice(['1','2','0','-1','"a"','"10"','nil','true','false','3.5','"b"','{}' if 0 else '7'])
        if r<.50: o=R.choice(['+','-','*','==','~=','and','or','and','or','..','%','<','<=','>','/']); w='N(%s)' if o in '+-*%/<=>' and o!='==' and R.random()<.97 else 'U(%s)' if o=='..' and R.random()<.97 else '%s'; return '(%s %s %s)'%(w%s.e(d-1),o,w%s.e(d-1))
        if r<.56: return R.choice(['not (%s)','-N(%s)','#U(%s)'])%s.e(d-1)
        if r<.64: return 'f%d(%s)'%(R.randint(1,3),', '.join(s.e(d-1) for _ in range(R.randint(0,3))))
        if r<.70: return 'T(%s)[%s]'%(', '.join(s.e(d-1) for _ in range(R.randint(0,3))),R.choice(['1','2','3',s.e(d-1)]))
        if r<.75: return '(function(...) %s return %s end)(%s)'%(R.choice(['','local a,b=...','local t={...}','local n=select("#",...)']),R.choice(['...','(...)','a,b','n','select("#",...)',s.e(d-2)]),', '.join(s.e(d-1) for _ in range(R.randint(0,3))))
        if r<.80: return '#T(%s)'%', '.join(R.choice(['1','2','"x"','f1(1)','f2(3,4)']) for _ in range(R.randint(0,4)))
        if r<.86: return 'M(%s) %s %s'%(s.e(0),R.choice(['+','-','*','..','==','<','<=','%','/']),R.choice(['M(%s)'%s.e(0),s.e(0)])) if R.random()<.99 else '-M(1)'
        if r<.92: return 'M(%s)%s'%(s.e(0),R.choice(['.k','[1]','(2,3)',':m(4)','.zz']))
        return 'select("#", %s)'%', '.join(s.e(d-1) for _ in range(R.randint(1,3)))
    def b(s,d,ind=1,loop=False):
        k=len(s.v); o=[]
        for _ in range(R.randint(1,4)): o+=s.s(d,loop)
        if loop and R.random()<.25: o.append('if %s then break end'%s.e(1))
        del s.v[k:]; return o
    def s(s,d,loop=False):
        r=R.random(); I=lambda x:['  '+y for y in x]
        if d<=0 or r<.22:
            e=s.e(); v=s.new(); s.v.append(v); return ['local %s = %s'%(v,e)]
        if r<.30:
            es=[s.e(2) for _ in range(R.randint(1,3))]; vs=[s.new() for _ in range(R.randint(1,4))]; s.v+=vs; return ['local %s = %s'%(', '.join(vs),', '.join(es))]
        if r<.42 and s.v: 
            n=min(len(s.v),R.randint(1,3)); return ['%s = %s'%(', '.join(R.sample(s.v,n)),', '.join(s.e(2) for _ in range(R.randint(1,3))))]
        if r<.55: return ['P(%s)'%', '.join(s.e(2) for _ in range(R.randint(1,3)))]
        if r<.64: return ['if %s then'%s.e(2)]+I(s.b(d-1,loop=loop))+(['elseif %s then'%s.e(1)]+I(s.b(d-1,loop=loop)) if R.random()<.3 else [])+(['else']+I(s.b(d-1,loop=loop)) if R.random()<.5 else [])+['end']
        if r<.72:
            v=s.new(); a=R.choice(['1,3','3,1,-1','1,2,0.5','0,-1','1,0','10,1,-4','"1",2','0.1,0.35,0.1']); s.v.append(v); x=s.b(d-1,loop=True); s.v.remove(v); return ['for %s=%s do'%(v,a)]+I(x)+['end']
        if r<.78:
            v=s.new(); c=s.new(); k=len(s.v); s.v.append(v); x=s.b(d-1,loop=False)
            y=['local %s=0'%c,'repeat','  %s=%s+1'%(c,c),'  local %s=%s'%(v,s.e(1).replace(v,'nil'))]+I(x)+['until %s>2 or %s'%(c,R.choice([v,'false','not '+v]))]; del s.v[k:]; return y
        if r<.84:
            c=s.new(); return ['local %s=0'%c,'while %s<3 do'%c,'  %s=%s+1'%(c,c)]+I(s.b(d-1,loop=True))+['end']
        if r<.90:
            a,b=s.new(),s.new(); s.v+=[a,b]; x=s.b(d-1,loop=True); s.v.remove(a); s.v.remove(b); return ['for %s,%s in ipairs(T(%s)) do'%(a,b,', '.join(s.e(1) for _ in range(R.randint(1,3))))]+I(x)+['end']
        if r<.96:
            f=s.new(); a=s.new(); s.v.append(a); x=s.b(d-1); s.v.remove(a); s.v and None
            y=['local function %s(%s, ...)'%(f,a)]+I(x)+['  return %s'%R.choice(['...',a,s.e(1),a+', ...'])+'','end','P(pcall(%s, %s))'%(f,', '.join(s.e(1) for _ in range(R.randint(0,3))))]; return y
        return ['C[#C+1] = function(x) %s return %s end'%(R.choice(s.v)+'=x' if s.v and R.random()<.5 else '',R.choice(s.v) if s.v else '1'),'P(C[#C](%s), C[1](nil))'%s.e(0)]
PRG=PRE+'''local C={} local function N(x) return type(x)=="number" and x==x and x<1e9 and x>-1e9 and x or 1 end local function U(x) local t=type(x) if t=="number" and x~=x then return "nan" end return (t=="string" and #x<50 or t=="number") and tostring(x) or t end local function T(...) return {...} end
local function f1(...) return ... end local function f2(a,b) return b,a,a end local function f3(a) if a then return f1(a,f2(a)) end end
local mt={} local function M(v) return setmetatable({v=v,k=v},mt) end local function u(x) if type(x)=="table" then return rawget(x,"v") end return x end
mt.__add=function(a,b) return "add",u(a),u(b) end mt.__sub=function(a,b) return M(u(a)) end mt.__mul=function(a,b) return u(b) end mt.__concat=function(a,b) return V(u(a)).."~"..V(u(b)) end
mt.__eq=function(a,b) return u(a)==u(b) end mt.__lt=function(a,b) P("lt",u(a),u(b)) return a end mt.__unm=function(a) return u(a) end mt.__call=function(self,...) return u(self),... end
mt.__index=function(t,k) if k=="m" then return function(s,x) return x,u(s) end end return k end mt.__tostring=function(a) return "M" end mt.__le=function(a,b) return nil end mt.__mod=function(a,b) return nil end
'''
def prog():
    g=G(); o=[]
    for _ in range(R.randint(2,6)): o+=g.s(3)
    if g.v: o.append('P(%s)'%', '.join(g.v[:8]))
    return '\n'.join(o)
def run(srcs,pre):
    inp='\n'.join((pre+s).encode('latin-1').hex() for s in srcs)+'\n'
    def go(c):
        p=subprocess.run(c,input=inp,capture_output=True,text=True); o=p.stdout.split('\n')[:-1]
        if len(o)!=len(srcs): print('!! stopped',c[0][-10:],p.returncode,len(o),'of',len(srcs),p.stderr[:500])
        return [bytes.fromhex(x).decode('utf-8','replace') if re.fullmatch('[0-9a-f]*',x) else x for x in o]
    return go([S+'/bin/luadiff']),go([S+'/lua51/lua-5.1.5/src/lua',S+'/py/ref.lua'])
def norm(x):
    x=re.sub(r'ERROR (?!.*HANG).*','ERROR',x,flags=re.S) if 'HANG' not in x else 'HANG'
    x=x.replace('-nan','nan').replace('-0,','0,').replace('\t-0','\t0').replace('-0\n','0\n').replace('-0\t','0\t'); return re.sub(r'^false,".*"$','false,<msg>',x,flags=re.M)
if __name__=='__main__':
    pre,gen=(PRE,call) if kind=='lib' else (PRG,prog)
    srcs=[gen() for _ in range(N)]; b,r=run(srcs,pre); k=collections.Counter(); ok=sum('ERROR' not in x for x in r)
    bad=[(s,x,y) for s,x,y in zip(srcs,b,r) if norm(x)!=norm(y) and norm(y)!='HANG' and 'step limit' not in x]
    print(kind,'seed',seed,'cases',N,'ref ran without error',ok,'diff',len(bad))
    for s,x,y in sorted(bad,key=lambda t:len(t[0])):
        m=re.search(r'string\.\w+|math\.\w+|table\.\w+|tonumber|select|unpack|print',s) or re.search(r'P',s); c=(m[0] if m else '?') if kind=='lib' else 'prog'; k[c]+=1
        if k[c]<=(9 if kind=='lib' else 6): print('--[%s] %s\n     lua   %r\n     blood %r'%(c,s,y[-300:],x[-300:]))
    print(dict(k))
