# one check over all functions; list the functions that were NOT refused
import subprocess,re,sys,os
S,src=sys.argv[1:3]; W=S+'/tmp/'+src; D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data','')
os.makedirs(W,exist_ok=True); open(W+'/package.blood','w').write('Package { name: "g2", entry: "g2.main" }\n')
head=open(D+'ref_head.txt').read(); fs=[l for l in open(D+src).read().split('\n') if l.strip()]
open(W+'/main.blood','w').write(head+'\n'.join(fs)+'\npub fn main() -> u8 { 0 }\n')
p=subprocess.run([os.environ.get('BLOODBIN',os.path.expanduser('~/.blood/bin/blood')),'--all-errors','check'],cwd=W,capture_output=True,text=True)
t=p.stdout+p.stderr; ref={}
if 'belongs to workspace' in t: print('WRONG STORE'); sys.exit(1)
for m in re.finditer(r'^\[(.*?)\] (.*?)\((?:g2:)?g2\.(\w+)\)',t,re.M): ref.setdefault(m.group(3),m.group(2)[:130])
names=[re.match(r'fn (\w+)',f).group(1) for f in fs]
other=[l for l in t.split('\n') if re.match(r'\[',l) and not re.search(r'g2\.\w+\)',l)]
if (other or not ref) and 'definition(s) refused' not in t: print('LOAD FAILED\n'+t[:2500]); sys.exit(1)
print(t.strip().split('\n')[-1]); print('refused',len(ref),'of',len(names)); print('\n'.join(other[:10]))
if '-v' in sys.argv:
    for n in names: print(n,ref.get(n,'ACCEPTED'))
else:
    for f,n in zip(fs,names):
        if n not in ref: print('ACCEPTED',f)
        elif 'type_mismatch' not in ref[n] and 'contract_violation' not in ref[n]: print('  other',n,ref[n])
if not ref: print(t[:1500])
