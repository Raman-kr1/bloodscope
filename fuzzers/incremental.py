"""Incremental build result == clean build result.

Edits one small multi-file program over and over. After each edit it runs a blood command twice: in the
long-lived cache and in an empty one. Any difference is shrunk to the fewest edits and saved in out/.
usage: incremental.py WORK seed seconds [--one out/DIR/history.json | --selftest | --swaps | --rough]
"""
import collections, json, os, random, re, shutil, signal, subprocess, sys, time
W, seed, secs = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'out')
B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood')); R = random.Random(seed)
P = f'{W}/tmp/inc{seed}' + ''.join(a for a in sys.argv[4:] if a[:2] == '--'); WARM, CLEAN, PROJ = P + '/warm', P + '/clean', P + '/proj'

# slot -> options; the first one is the default and the default program is valid
SLOTS = {
 'k': ['1', '2', '3'], 't': ['4', '6'], 'dop': ['+', '*'], 'inl': ['', '@inline '],
 'pf': ['a: u64, b: u8 = 7', 'b: u8 = 7, a: u64', 'a: u64, b: u8 = 8', 'a: u64, b: u8 = 7, c: str = "zz"', 'a: u64, b: u64 = 7'],
 'pd': ['Eq, Ord, Show', 'Eq, Show', 'Ord, Eq, Show'],
 'ef': ['A, B(u64), C { x: u64, s: str }', 'C { x: u64, s: str }, A, B(u64)', 'A, B(u64), C { x: u64, s: str }, D', 'A, B(u8), C { x: u64, s: str }'],
 'rb': ['10', '100', '3'], 'lb': ['x + 1', 'x * 2', 'if x > 2 { x } else { K }', 'x + TABLE[1]', 'x + TABLE[x]', '"no"'], 'lt': ['u64', 'u64', 'u32'],
 'gb': ['<', '[', ''], 'td': ['5', 'K + 5'], 'im': ['', 'fn m(s: Self) -> u64 { s.a }', 'fn m(s: Self) -> u64 { s.a + K }'],
 'lay': ['40', '41', 'K + 40'], 'ml': ['5', '1'], 'fr': ['Er', 'Er2'], 'fx': ['Er { code: x }', 'Er2 { why: "w$x" }'], 'ao': ['+', '*'], 'rq': ['9', '3'],
 'm3': ['1', '2'], 'e1': ['4', '5', '6'], 'e2': ['1', '9'], 'e4': ['x', 'y'], 'vis': ['pub ', 'priv '], 'bad': ['', 'fn oops() -> u64 { true }', 'fn oops( {', 'fn mk(q: u64) -> u64 { q }'],
 'xt': ['', 'test "x" { assert leaf(1) == 2 }', 'test "t2" { assert true }'], 'ren': ['leaf', 'leaf', 'twig'], 'dead': ['', 'priv fn unused() -> u64 { K }'], 'cl': ['', 'let q = "a".clone(); let _ = q;'],
 'sw': ['dbl(five(x))', 'five(dbl(x))'], 'sc': ['K * 10 + K2', 'K2 * 10 + K'], 'sf': ['l: 1, r: 2', 'l: 2, r: 1'], 'sd': ['l: u64, r: u64', 'r: u64, l: u64'],   # two things trade places (#2519)
 'f_leaf': ['lib', 'mid'], 'f_E': ['lib', 'mid'], 'f_K': ['lib', 'mid', 'main'], 'name': ['mid', 'aaa', 'zzz'],
}
ITEMS = {
 'K': '{vis}const K: u64 = {k}', 'TABLE': 'pub const TABLE: [u64; 3] = [{t}, 5, K]', 'DER': 'pub const DER: u64 = leaf(K) {dop} 2',
 'P': '@derive({pd})\npub struct P {{ {pf} }}', 'E': '@derive(Eq, Show)\npub enum E {{ {ef} }}', 'R': 'pub type R = u64 where self <= {rb}',
 'leaf': '{inl}pub fn {ren}(x: {lt}) -> u64 {{ {cl} {lb} }}', 'gen': 'pub fn gen<T: std.Show>(x: T) -> str {{ "{gb}$x" }}',
 'Tr': 'pub trait Tr {{ fn m(s: Self) -> u64 {{ {td} }} fn n(s: Self) -> u64 {{ s.m() * 2 }} }}', 'impl': 'impl Tr for P {{ {im} }}',
 'S': 'pub service S {{ fn get() -> u64; }}\npub layer S.One: S {{ fn get() -> u64 {{ {lay} }} }}',
 'Er': 'pub struct Er {{ code: u64 }}\npub struct Er2 {{ why: str }}', 'may': 'pub fn may(x: u64) -> u64 fails {{ {fr} }} {{ if x > {ml} {{ fail {fx} }}; x }}',
 'sw': 'pub const K2: u64 = 7\n@inline(never)\npub fn dbl(x: u64) -> u64 {{ x * 2 }}\n@inline(never)\npub fn five(x: u64) -> u64 {{ x + 5 }}\npub struct LR {{ {sd} }}\npub fn swp(x: u64) -> u64 {{ let p = LR {{ {sf} }}; ({sw}) * 1000 + ({sc}) * 10 + p.l }}',
 'app': 'pub fn app(x: u64, f: u64 -> u64) -> u64 {{ f(x) {ao} 1 }}', 'cond': 'pub fn cond(x: u64) -> u64 requires x < {rq} {{ x / 2 }}', 'bad': '{bad}', 'dead': '{dead}',
 'mk': 'pub fn mk(a: u64) -> P {{ P {{ a }} }}', 'm2': 'pub fn m2(x: u64) -> u64 {{ app(leaf(x), {{ y => y + K }}) }}',
 'm3': 'pub fn m3(e: E) -> u64 {{ match e {{ .A => 1, .B(n) => n + {m3}, .C {{ x, .. }} => x * 3 }} }}', 'm5': 'pub fn m5(x: u64) -> u64 {{ may(x) ?? 77 }}',
 'm6': 'pub fn m6() -> u64 needs {{ S }} {{ S.get() + m2(1) }}', 'm7': 'pub fn m7(x: u64) -> u64 {{ match R.check(x) {{ .Some(v) => v, .None => 1000 }} }}',
 'main': 'pub fn main() needs {{ std.sys.Stdio }} fails {{ std.sys.IoError }} {{\n    provide {{ S.One }} {{\n        std.sys.Stdio.write_out("${{DER}} ${{m2(2)}} ${{m3(.B(4))}} ${{m3(.C {{ x: 2, s: "" }})}} ${{gen(mk(3))}} ${{m5(4)}} ${{m6()}} ${{m7(50)}} ${{mk(3).n()}} ${{TABLE[2]}} ${{swp(3)}} ${{cond(4)}}\\n")?\n    }}\n}}',
 't1': 'test "t1" {{ assert m2(1) == {e1} }}', 't2': 'test "t2" {{ assert m3(.B(0)) == {e2} }}', 't3': 'test "t3" {{ assert mk(1) < mk(2) && mk(1).n() == 10 }}',
 't4': 'test "t4" {{ let e: E = .C {{ x: 1, s: "{e4}" }}; assert e == .C {{ x: 1, s: "x" }} }}', 't5': 'test "t5" {{ provide {{ S.One }} {{ assert m6() == 44 }} }}', 't7': 'test "t7" {{ assert swp(3) == 16171 }}', 't6': 'test "t6" {{ assert m7(50) == 1000 && cond(4) == 2 }}', 'xt': '{xt}',
}
HOME = {**{i: 'lib' for i in list(ITEMS)[:18]}, **{i: 'mid' for i in ['mk', 'm2', 'm3', 'm5', 'm6', 'm7']}, 'main': 'main', **{i: 'prog_tests' for i in ['t1', 't2', 't3', 't4', 't5', 't6', 't7', 'xt']}}
PADS = ['', '', '\n', '// note\n', '/// Doc.\n', '\n\n\n']
CMDS = [['check', '--all-errors'], ['test'], ['test', '--engine', 'vm'], ['run', 'demo.main'], ['lint'], ['test', '-k', 't3'], ['check', 'main.blood'], ['test', '--release'], ['test', 'prog_tests.blood']]
WEIGHT = [8, 1, 8, 2, 4, 1, 3, 1, 1]   # the native ones take 5 to 10 times longer

def default(): return {'s': {k: v[0] for k, v in SLOTS.items()}, 'order': list(ITEMS), 'pad': {}, 'mode': 'write'}
def render(st):
    s = st['s']; fs = {'lib': [], 'mid': [], 'main': [], 'prog_tests': []}
    for i in st['order']:
        t = ITEMS[i].format(**s)
        if t.strip(): fs[s.get('f_' + i, HOME[i])].append(('' if i in ('t1',) and 0 else st['pad'].get(i, '')) + t)
    names = {'lib': 'lib', 'mid': s['name'], 'main': 'main', 'prog_tests': 'prog_tests'}
    return {names[f] + '.blood': 'namespace demo\n\n' + '\n\n'.join(v) + '\n' for f, v in fs.items()}
def mutate(st, past):
    n = json.loads(json.dumps(st)); r = R.random(); n['mode'] = R.choice(['write'] * 6 + ['old_mtime', 'replace', 'touch_all'])
    if past and r < .22: m = n['mode']; n = json.loads(json.dumps(R.choice(past))); n['mode'] = m; return n
    for _ in range(R.choice([1, 1, 1, 2, 3])):
        q = R.random()
        if q < .75: k = R.choice(['sw', 'sc', 'sf', 'sd'] if '--swaps' in sys.argv and R.random() < .5 else list(SLOTS)); n['s'][k] = R.choice(SLOTS[k]) if R.random() < .6 else SLOTS[k][0]
        elif q < .9: n['pad'][R.choice(list(ITEMS))] = R.choice(PADS)
        else: i = n['order'].pop(R.randrange(len(n['order']))); n['order'].insert(R.randrange(len(n['order']) + 1), i)
    return n
def put(st):
    fs = render(st); os.makedirs(PROJ, exist_ok=True); m = st['mode']
    fs['package.blood'] = 'Package { name: "demo", entry: "demo.main" }\n'
    for f in os.listdir(PROJ):
        if f.endswith('.blood') and f not in fs: os.remove(f'{PROJ}/{f}')
    for f, t in fs.items():
        p = f'{PROJ}/{f}'; same = os.path.exists(p) and open(p).read() == t
        if same and m != 'touch_all': continue
        old = os.stat(p).st_mtime_ns if os.path.exists(p) else time.time_ns() - 10**12
        if m == 'replace': open(p + '.new', 'w').write(t); os.replace(p + '.new', p)
        else: open(p, 'w').write(t)
        if m == 'old_mtime': os.utime(p, ns=(old, old))   # what `cp -p`, tar and rsync -t do
def norm(o):
    o = re.sub(r'\x1b\[[0-9;]*m', '', o); o = re.sub(r'\b(cached|executed)=\d+ ?', '', o); o = re.sub(r'#[0-9a-f]{8,}', '#H', o); o = re.sub(r'\d+(\.\d+)? ?(ms|s)\b', 'T', o)
    o = re.sub(r'(root cause: \d+ files? failed to parse) \([^)]*\)', r'\1', o)   # a warm cache doesn't count the hidden references; only this hint differs
    return '\n'.join(l.rstrip() for l in o.strip().split('\n'))
def blood(cache, cmd):
    env = dict(os.environ, BLOOD_CACHE_DIR=cache, BLOOD_JOBS='2', NO_COLOR='1')
    try: p = subprocess.run([B, *cmd], cwd=PROJ, env=env, capture_output=True, text=True, errors='replace', timeout=90)
    except subprocess.TimeoutExpired: return 'HANG'
    return f'rc={p.returncode}\n{norm(p.stdout)}\n--\n{norm(p.stderr)}'
def rough(cmd):
    """kill this command partway, or run it at the same time as another one; what they print doesn't matter, only what they leave in the cache"""
    env = dict(os.environ, BLOOD_CACHE_DIR=WARM, BLOOD_JOBS='2'); go = lambda c: subprocess.Popen([B, *c], cwd=PROJ, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    if R.random() < .7:
        p = go(cmd); time.sleep(R.choice([.005, .02, .05, .1, .2, .4, .8]) * R.random())
        try: os.killpg(p.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError): pass   # already finished
        p.wait(); return 'killed' if p.returncode < 0 else 'finished first'
    a, b = go(cmd), go(R.choice(CMDS)); a.wait(90); b.wait(90); return 'overlapped'
def clean(cmd):
    shutil.rmtree(CLEAN, ignore_errors=True); o = blood(CLEAN, cmd); shutil.rmtree(CLEAN, ignore_errors=True); return o
MEMO = {}
def clean_memo(st, cmd):
    k = json.dumps([render(st), cmd])
    if k not in MEMO: MEMO[k] = clean(cmd)
    return MEMO[k]
def replay(h):
    """run a history [(state, [cmds])] from an empty cache; true if the last command differs from a clean run"""
    shutil.rmtree(WARM, ignore_errors=True); shutil.rmtree(PROJ, ignore_errors=True)
    for st, cs in h:
        put(st)
        for c in cs: w = blood(WARM, c)
    c = h[-1][1][-1]; x = clean(c); return (w, x) if w != x else None
def shrink(h, until):
    def ok(z): return time.time() < until and bool(z) and bool(z[-1][1]) and replay(z)
    h = [(s, list(c)) for s, c in h]
    for k in (len(h) // 2, len(h) // 4, 3, 2, 1):
        i = 0
        while k and i + k < len(h):
            if ok(h[:i] + h[i + k:]): h = h[:i] + h[i + k:]
            else: i += k
    for i in range(len(h)):
        for c in list(h[i][1])[:-1 if i == len(h) - 1 else None]:
            z = [(s, [y for y in cs if not (j == i and y is c)]) for j, (s, cs) in enumerate(h)]
            if ok(z): h = z
    d = default()
    for key in [('mode',), ('order',), ('pad',)] + [('s', k) for k in SLOTS]:
        z = json.loads(json.dumps(h))
        for s, _ in z:
            if key[0] == 's': s['s'][key[1]] = d['s'][key[1]]
            else: s[key[0]] = d[key[0]]
        if json.dumps(z) != json.dumps(h) and ok(z): h = z
    return h
def save(h, w, x, n):
    d = f'{OUT}/incremental_{seed}_{n}'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); json.dump(h, open(d + '/history.json', 'w'))
    for i, (s, cs) in enumerate(h):
        os.makedirs(f'{d}/step{i + 1}')
        for f, t in render(s).items(): open(f'{d}/step{i + 1}/{f}', 'w').write(t)
        open(f'{d}/step{i + 1}/COMMANDS', 'w').write(f"file write mode: {s['mode']}\n" + '\n'.join('blood ' + ' '.join(c) for c in cs) + '\n')
    open(d + '/incremental.txt', 'w').write(w); open(d + '/clean.txt', 'w').write(x); return d
def main():
    end = time.time() + secs; edits = runs = bad = 0; seen = set(); valid = 0
    if '--one' in sys.argv: h = json.load(open(sys.argv[-1])); r = replay(h); print('DIFFERENT' if r else 'same'); r and print(r[0], '\n======\n', r[1]); return
    shutil.rmtree(P, ignore_errors=True); os.makedirs(P); stale = '--selftest' in sys.argv
    did = collections.Counter()
    while time.time() < end and not (stale and bad):   # the self-test ends when it has noticed the fault
        shutil.rmtree(WARM, ignore_errors=True); shutil.rmtree(PROJ, ignore_errors=True); st = default(); hist = []
        for _ in range(25):
            if time.time() > end: break
            put(st); cs = []; hist.append((st, cs)); edits += 1
            for c in dict.fromkeys(map(tuple, R.choices(CMDS, WEIGHT, k=R.choice([1, 2, 3])))):
                cs.append(c)
                if stale and len(hist) > 1: put(hist[-2][0]); w = blood(WARM, c); put(st)   # self-test: the cache misses the last edit
                else:
                    if '--rough' in sys.argv: did[rough(c)] += 1
                    w = blood(WARM, c)
                x = clean_memo(st, c); runs += 1; valid += x.startswith('rc=0')
                if w != x and not stale: x = clean(c)   # confirm, not from memory
                if w != x: break
            if w != x:
                a, b = w.split('\n'), x.split('\n'); key = (c[0], tuple(re.sub(r'\d+', 'N', l)[:60] for l in sorted(set(a) ^ set(b))[:3]))
                bad += 1
                if key not in seen:
                    seen.add(key); h = hist if stale else shrink(hist, time.time() + 60); r = (w, x) if stale else replay(h) or (w, x); d = save(h, *r, len(seen))
                    print(f'DIFF blood {" ".join(c)} after {len(h)} steps -> {os.path.relpath(d, OUT + "/..")}')
                    for l in [l for l in r[0].split('\n') if l not in r[1].split('\n')][:4]: print('   incremental:', l[:200])
                    for l in [l for l in r[1].split('\n') if l not in r[0].split('\n')][:4]: print('   clean      :', l[:200])
                    sys.stdout.flush()
                break
            st = mutate(st, [s for s, _ in hist])
    shutil.rmtree(P, ignore_errors=True)
    print(f'incremental seed {seed}: {edits} edits, {runs} commands compared, {valid} exited 0, {bad} differences', dict(did) or '')
if __name__ == '__main__': main()
