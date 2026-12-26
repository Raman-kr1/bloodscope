"""Constants holding strings, lists, structs and enums equal the same value computed at run time, and equal what Python expects, on all engines.
The first program is data/const_copies.blood: changing a copy of a constant leaves the constant alone.
constdata.py WORK seed tests [programs]"""
import collections, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W, seed, n = sys.argv[1], int(sys.argv[2]), sys.argv[3]; K = int((sys.argv + ['3'])[4]); B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood')); H = os.path.dirname(os.path.abspath(__file__))
def go(d, *a): p = subprocess.run([B, *a], cwd=d, capture_output=True, text=True, errors='replace', env=dict(os.environ, BLOOD_JOBS='3', NO_COLOR='1')); return p.returncode, p.stdout + p.stderr
def one(i):
    s = seed * 1000 + i; d = f'{W}/tmp/cd{s}'; os.makedirs(d, exist_ok=True); f = d + '/main.blood'; open(d + '/package.blood', 'w').write('Package { name: "g2", entry: "g2.main", caps: [.Stdio] }\n')
    if i: subprocess.run([sys.executable, H + '/gen2.py', str(s), n, f], check=True)
    src = open(f if i else H + '/data/const_copies.blood').read(); why = collections.Counter()
    # test "t1" { let got: T = {..} let want: T = .. assert } -> a const with the same body, checked against the run-time value and the expected one
    src = re.sub(r'^test "t(\d+)" \{\n    let got: (.*?) = (\{ .* \})\n    let want: .*? = (.*)\n    assert got == want\n\}', lambda m: f'const K{m[1]}: {m[2]} = {m[3]}\nfn rt{m[1]}() -> {m[2]} {m[3]}\ntest "c{m[1]}" {{ let want: {m[2]} = {m[4]}; assert K{m[1]} == want; assert rt{m[1]}() == want; assert K{m[1]}.clone() == rt{m[1]}() }}', src, flags=re.M)
    for _ in range(25):
        open(f, 'w').write(src); rc, o = go(d, 'check', '--all-errors')
        if rc == 0: break
        L = {int(x) for x in re.findall(r' at main\.blood:(\d+):', o) + re.findall(r'\(in main\.blood:(\d+):', o)}; [why.update([re.sub(r'`[^`]*`', '`..`', m)[:75]]) for m in re.findall(r'^\[\w+\] (.*)', o, re.M)]
        ln = src.split('\n'); st = [j for j, x in enumerate(ln) if re.match(r'fn |test |struct |enum |@|pub |const ', x)] + [len(ln)]; gone = {max(j for j in st if j < l) for l in L}
        ks = {m[1] for a in gone for m in [re.match(r'(?:const K|fn rt|test "c)(\d+)', ln[a])] if m}; new = '\n'.join(x for a, b in zip([0] + st, st) if not (a in gone and re.match('fn |test |const ', ln[a])) and not ((m := re.match(r'(?:const K|fn rt|test "c)(\d+)', ln[a])) and m[1] in ks) for x in ln[a:b])
        if new == src: return s, 0, [('stuck', o[:900])], why
        src = new
    out = []; N = len(re.findall(r'^test "c', src, re.M))
    for m in [['--engine', 'vm'], ['--dev'], ['--release']]:
        rc, o = go(d, 'test', '--all-reaching', *m); y = re.search(r'picked=(\d+).*? passed=(\d+)', o)
        if not y or y[1] != y[2] or int(y[1]) != N: out.append((m[-1], (y[0] if y else '') + '\n' + '\n'.join(l[:300] for l in o.split('\n') if re.match(r'^(refused|\[|  fail|g2\.)', l))[:1500]))
    if not out: subprocess.run(['rm', '-rf', d])
    return s, N, out, why
d = f'{W}/tmp/cdbig{seed}'; shutil.copytree(H + '/data/const_big', d, dirs_exist_ok=True)   # large constants, shared between two packages
for m in [['--engine', 'vm'], ['--dev'], ['--release']]: o = go(d + '/app', 'test', '--all-reaching', *m)[1]; print('large constants', m[-1], 'ok' if 'passed=7 failed=0' in o else 'DIFFERENT ' + o[:900])
with ThreadPoolExecutor(3) as ex:
    tot = bad = 0; Y = collections.Counter()
    for s, N, out, why in ex.map(one, range(K)):
        tot += N; Y += why; bad += len(out)
        for e, t in out: print('DIFFERENT', s, e, t)
print(f'{tot} constants checked on 3 engines, {bad} runs with a difference'); print('refused:', Y.most_common(9))
