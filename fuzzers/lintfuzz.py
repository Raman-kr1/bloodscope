"""lint --fix must not change what a program does: generate programs, test, fix, test again.  lintfuzz.py WORK seed tests [programs]"""
import collections, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W, seed, n = sys.argv[1], int(sys.argv[2]), sys.argv[3]; K = int((sys.argv + ['6'])[4]); B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood')); H = os.path.dirname(os.path.abspath(__file__))
def go(d, *a): p = subprocess.run([B, *a], cwd=d, capture_output=True, text=True, errors='replace', env=dict(os.environ, BLOOD_JOBS='2', NO_COLOR='1')); return p.returncode, p.stdout + p.stderr
def tests(src): return re.findall(r'^test "(\w+)" \{\n.*?^\}\n', src, re.M | re.S)
def one(i):
    s = seed * 1000 + i; d = f'{W}/tmp/lz{s}'; os.makedirs(d, exist_ok=True); f = d + '/main.blood'; open(d + '/package.blood', 'w').write('Package { name: "g2", entry: "g2.main", caps: [.Stdio] }\n')
    subprocess.run([sys.executable, H + '/gen2.py', str(s), n, f], check=True); T = lambda: go(d, 'test', '--all-reaching', '--engine', 'vm')
    for k in range(15):   # drop every fn or test the compiler refuses: they would stop lint
        src = open(f).read(); rc, o = go(d, 'check', '--all-errors'); o += T()[1] if rc == 0 else ''; L = [int(x) for x in re.findall(r' at main\.blood:(\d+):', o)]
        if not L: break
        ln = src.split('\n'); st = [n for n, x in enumerate(ln) if re.match(r'fn |test |struct |enum |@|pub ', x)] + [len(ln)]
        gone = {max(n for n in st if n < l) for l in L}
        open(f, 'w').write('\n'.join(x for a, b in zip([0] + st, st) if a not in gone or not re.match('fn |test ', ln[a]) for x in ln[a:b]))
    a = T()[1]; l = go(d, 'lint', '--fix'); new = open(f).read(); b = T()[1]; c = go(d, 'check')
    S = lambda o: next((x for x in o.split('\n') if ' picked=' in x), o[-300:]); ch = sum(x != y for x, y in zip(src.split('\n'), new.split('\n')))
    ok = re.sub(r'(cached|executed)=\d+ ?', '', S(a)) == re.sub(r'(cached|executed)=\d+ ?', '', S(b)) and c[0] == 0
    if ok: subprocess.run(['rm', '-rf', d])
    return s, len(tests(src)), ch, ok, S(a), S(b), l[1], b, c[1]
with ThreadPoolExecutor(3) as ex:
    tot = 0; rules = collections.Counter()
    for s, t, ch, ok, a, b, l, bo, c in ex.map(one, range(K)):
        tot += ch; rules.update(re.findall(r'lint\[(\w+)\]', l)); m = re.search(r'lint --fix: .*', l); print('same   ' if ok else 'CHANGED', s, f'{t} tests, {ch} lines edited |', m[0] if m else re.sub(r'\s+', ' ', l)[-200:])
        if not ok: print('   before', a, '\n   after ', b, '\n', bo[:1500], '\n', c[:600])
print('lines edited', tot, dict(rules))
