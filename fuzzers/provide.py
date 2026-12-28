"""`provide` follows its documented rules: layers may be listed in any order, wrappers of one service chain left to right
above the base, a missing service comes from the enclosing scope, and stateful layers are cleaned up in reverse, also after
return, break and fail. Random programs, a Python model, and vm == dev == release.   provide.py WORK SEED SECONDS"""
import collections, os, random, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
W, SEED, SECS = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood')); M = 1000003; T = f'{W}/tmp-provide/{SEED}'
class Ret(Exception): pass
class Brk(Exception): pass
class Fail(Exception): pass
class G:
    def __init__(s, r):
        s.r = r; s.ns = r.choice([2, 3, 3, 4]); s.lay = {}; s.fns = []; s.order = []; s.n = 0
        for i in range(s.ns):
            for j in range(r.choice([1, 2])): s.layer(i, f'B{j}', False)
            for j in range(r.choice([0, 1, 2, 2])): s.layer(i, f'W{j}', True)
        for k in range(r.randint(3, 6)): s.fn(k)
    def layer(s, i, name, wrap):
        r = s.r; low = [j for j in range(i) if r.random() < .5]; st = r.random() < .5; se = set(low) | ({i} if wrap else set()); vs = ['x'] + (['k'] if st else []) + (['st'] if st else [])
        L = dict(i=i, name=name, wrap=wrap, state=st, err=st and r.random() < .3); L['ops'] = {o: s.ex(2, vs, se, fns=False) for o in 'fg'}
        if wrap and r.random() < .5: del L['ops'][r.choice('fg')]
        L['init'] = (j := r.choice(sorted(low)), 'f') if st and low and r.random() < .6 else None
        L['needs'] = (set().union(*[uses(e) for e in L['ops'].values()]) | ({i} if wrap else set()) | ({L['init'][0]} if L['init'] else set())); s.lay[f'S{i}.{name}'] = L; s.order.append(f'S{i}.{name}')
    def ex(s, d, vs, svc, fns=True):
        r = s.r; k = r.random(); svc = sorted(svc)
        if d <= 0 or k < .15: return ('v', r.choice(vs)) if r.random() < .7 else ('n', r.randrange(1, 50))
        if k < .35: return ('+', s.ex(d - 1, vs, svc, fns), s.ex(d - 1, vs, svc, fns))
        if k < .7 and svc: return ('op', r.choice(svc), r.choice('fg'), s.ex(d - 1, vs, svc, fns))
        if k < .78: return ('if', s.ex(d - 1, vs, svc, fns), s.ex(d - 1, vs, svc, fns), s.ex(d - 1, vs, svc, fns))
        if k < .86 and svc: s.n += 1; return ('cl', f'y{s.n}', s.ex(d - 1, vs + [f'y{s.n}'], svc, fns), s.ex(d - 1, vs, svc, fns))   # a closure that uses the services in scope
        c = [f for f in s.fns if f['needs'] <= set(svc)]
        if fns and c: return ('fn', r.choice(c)['k'], s.ex(d - 1, vs, svc, fns))
        return ('n', r.randrange(1, 50))
    def block(s, d, vs, svc, loop, fail):
        """list of statements plus a tail expression"""
        r = s.r; o = []; vs = list(vs)
        for _ in range(r.choice([0, 1, 1, 2])):
            k = r.random()
            if k < .45: s.n += 1; v = f'v{s.n}'; o.append(('let', v, s.ex(2, vs, svc))); vs.append(v)
            elif k < .6: o.append(('ret', s.ex(1, vs, svc), s.ex(1, vs, svc)))
            elif k < .72 and fail: o.append(('fail', s.ex(1, vs, svc), r.randrange(9)))
            elif k < .8 and loop: o.append(('brk', s.ex(1, vs, svc)))
            elif k < .9 and d > 0: s.n += 1; v = f'i{s.n}'; o.append(('for', v, r.randint(1, 3), s.block(d - 1, vs + [v], svc, True, fail)))
        if d > 0 and r.random() < .75:
            p = s.prov(vs, svc)
            if p: names, args, have = p; s.n += 1; return o, ('prov', names, args, s.block(d - 1, vs, have, loop, fail), f'p{s.n}')
        return o, s.ex(2, vs, svc)
    def prov(s, vs, svc):
        r = s.r
        for _ in range(20):
            pick = r.sample(range(s.ns), r.randint(1, s.ns)); names = []
            for i in pick:
                bs = [n for n in s.order if s.lay[n]['i'] == i and not s.lay[n]['wrap']]; ws = [n for n in s.order if s.lay[n]['i'] == i and s.lay[n]['wrap']]
                base = [r.choice(bs)] if i not in svc or r.random() < .6 else []; names += base + r.sample(ws, r.randint(0 if base else min(1, len(ws)), len(ws)))
            r.shuffle(names); given = {s.lay[n]['i'] for n in names}; miss = set().union(*[s.lay[n]['needs'] for n in names]) - given if names else {99}
            if names and miss <= set(svc): return names, {n: s.ex(1, vs, set(svc) - given, False) for n in names if s.lay[n]['state']}, set(svc) | given
    def fn(s, k):
        r = s.r; svc = set(r.sample(range(s.ns), r.choice([0, 0, 1, 2]) if s.ns > 1 else 0)); fail = r.random() < .5; b = s.block(3, ['x'], svc, False, fail); s.fns.append(dict(k=k, fail=fail, body=b, needs=buses(b, s.lay)))
def uses(e):
    if e[0] == 'op': return {e[1]} | uses(e[3])
    if e[0] in 'vn' or e[0] == 'fn': return set() if e[0] != 'fn' else uses(e[2]) | FN(e[1])
    return set().union(*[uses(x) for x in e[1:] if isinstance(x, tuple)])
def FN(k): return next(f['needs'] for f in CUR.g.fns if f['k'] == k)
import threading; CUR = threading.local()
def buses(b, lay):
    o, t = b; u = set()
    for x in o: u |= buses(x[3], lay) if x[0] == 'for' else set().union(*[uses(e) for e in x[1:] if isinstance(e, tuple)])
    if t[0] != 'prov': return u | uses(t)
    given = {lay[n]['i'] for n in t[1]}; free = set()
    for i in given:
        if all(lay[n]['wrap'] for n in t[1] if lay[n]['i'] == i): free.add(i)
    return u | set().union(set(), *[uses(e) for e in t[2].values()]) | (set().union(*[lay[n]['needs'] for n in t[1]]) - given) | free | (buses(t[3], lay) - given)
# ---- Blood text
def tx(e, g):
    k = e[0]; t = lambda x: tx(x, g)
    if k == 'v': return e[1]
    if k == 'n': return f'{e[1]}u64'
    if k == '+': return f'({t(e[1])} + {t(e[2])})'
    if k == 'op': return f'S{e[1]}.{e[2]}({t(e[3])})'
    if k == 'if': return f'(if {t(e[1])} % 2 == 0 {{ {t(e[2])} }} else {{ {t(e[3])} }})'
    if k == 'cl': return f'ap({t(e[3])}, {{ {e[1]} => {t(e[2])} }})'
    if k == 'fn': f = next(f for f in g.fns if f['k'] == e[1]); return f'u{e[1]}({t(e[2])})' if not f['fail'] else f'c{e[1]}({t(e[2])})'
def bt(b, g, ind, fail):
    o, t = b; L = []
    for x in o:
        if x[0] == 'let': L.append(f'let {x[1]}: u64 = {tx(x[2], g)}')
        elif x[0] == 'ret': L.append(f'if {tx(x[1], g)} % 5 == 0 {{ return {tx(x[2], g)} % 1000003 }}')
        elif x[0] == 'fail': L.append(f'if {tx(x[1], g)} % 4 == 0 {{ fail E {{ n: {x[2]} }} }}')
        elif x[0] == 'brk': L.append(f'if {tx(x[1], g)} % 3 == 0 {{ break }}')
        else: L += [f'for {x[1]} in 0u64..{x[2]} {{', *['    ' + y for y in bt(x[3], g, '', fail)[:-1]], f'    L.log("t ${{{bt(x[3], g, "", fail)[-1]}}}")' if x[3][1][0] != 'prov' else '', '}'] if x[3][1][0] != 'prov' else [f'for {x[1]} in 0u64..{x[2]} {{', *['    ' + y for y in bt(x[3], g, '', fail)], '}']
    if t[0] == 'prov': L += [f'let {t[4]}: u64 = provide {{ {", ".join(n + (f"({tx(t[2][n], g)})" if n in t[2] else "") for n in t[1])} }} {{', *['    ' + y for y in bt(t[3], g, '', fail)], '}', f'L.log("t ${t[4]}")', t[4]] if 0 else [f'provide {{ {", ".join(n + (f"({tx(t[2][n], g)})" if n in t[2] else "") for n in t[1])} }} {{', *['    ' + y for y in bt(t[3], g, '', fail)], '}']
    else: L.append(tx(t, g))
    return L
def needs(s, *more): x = [f'S{i}' for i in sorted(s)] + list(more); return f' needs {{ {", ".join(x)} }}' if x else ''
def text(g):
    o = ['namespace p', 'pub service L { fn log(s: str) -> (); }', 'pub layer L.Out: L needs { std.sys.Stdio } { fn log(s: str) -> () { std.sys.Stdio.eprintln(s) } }', 'pub struct E { n: u64 }', 'fn ap(x: u64, f: u64 -> u64) -> u64 { f(x) }', 'fn mk(n: str, k: u64) -> u64 needs { L } { L.log("mk $n $k"); k % 97 }', 'fn bye(n: str, k: u64) needs { L } { L.log("bye $n $k") }', 'fn oops(n: str) needs { L } { L.log("oops $n") }']
    for i in range(g.ns): o += [f'pub service S{i} {{ fn f(x: u64) -> u64; fn g(x: u64) -> u64; }}', f'fn mf{i}(n: str, k: u64) -> u64 needs {{ L, S{i} }} {{ L.log("mk $n $k"); S{i}.f(k) % 97 }}']
    for n in g.order:
        l = g.lay[n]; b = []
        if l['state']: b.append(f'    let st: u64 = {"mk" if not l["init"] else "mf%d" % l["init"][0]}("{n}", k)'); b.append(f'    defer bye("{n}", st)'); l['err'] and b.append(f'    errdefer oops("{n}")')
        for q in 'fg':
            if q in l['ops']: b.append(f'    fn {q}(x: u64) -> u64 {{ L.log("{n}.{q} $x"); {tx(l["ops"][q], g)} % 1000003 }}')
        if len(l['ops']) < 2: b.append('    ..')
        o.append(f'pub layer {n}{"(k: u64)" if l["state"] else ""}: S{l["i"]}{needs(l["needs"], "L")} {{\n' + '\n'.join(b) + '\n}')
    for f in g.fns:
        n = needs(f['needs'], 'L'); o.append(f'pub fn u{f["k"]}(x: u64) -> u64{n}{" fails { E }" if f["fail"] else ""} {{\n    ' + '\n    '.join(y for y in bt(f['body'], g, '', f['fail']) if y) + '\n}')
        if f['fail']: o.append(f'pub fn c{f["k"]}(x: u64) -> u64{n} {{ try {{ u{f["k"]}(x)? }} catch {{ E {{ n }} => {{ L.log("caught $n"); n + 1000 }} }} }}')
    m = []
    for f in g.fns:
        if f['needs']: continue
        for x in (1, 2, 7): m.append(f'        L.log("== u{f["k"]} {x}"); L.log("r ${{{"c" if f["fail"] else "u"}{f["k"]}({x})}}")')
    return '\n'.join(o) + '\npub fn main() needs { std.sys.Stdio } {\n    provide { L.Out } {\n' + '\n'.join(m) + '\n    }\n}\n', len(m)
# ---- the model
def run(g):
    log = []; fuel = [20000]
    class Inst:
        def __init__(s, n, env): s.l = g.lay[n]; s.n = n; s.env = env; s.v = {}
    def op(env, i, q, x):
        fuel[0] -= 1
        if fuel[0] < 0: raise TimeoutError
        z = env[i]
        while q not in z.l['ops']: z = z.env[i]
        log.append(f'{z.n}.{q} {x}'); return ev(z.l['ops'][q], {**z.v, 'x': x}, z.env) % M
    def ev(e, v, env):
        k = e[0]
        if k == 'v': return v[e[1]]
        if k == 'n': return e[1]
        if k == '+': a = ev(e[1], v, env); return a + ev(e[2], v, env)
        if k == 'op': return op(env, e[1], e[2], ev(e[3], v, env))
        if k == 'if': return ev(e[2] if ev(e[1], v, env) % 2 == 0 else e[3], v, env)
        if k == 'cl': a = ev(e[3], v, env); return ev(e[2], {**v, e[1]: a}, env)
        f = next(f for f in g.fns if f['k'] == e[1]); a = ev(e[2], v, env); return call(f, a, env)
    def call(f, a, env):
        try: return bl(f['body'], {'x': a}, env)
        except Ret as r: return r.args[0]
        except Fail as r: log.append(f'caught {r.args[0]}'); return r.args[0] + 1000
    def bl(b, v, env):
        o, t = b; v = dict(v)
        for x in o:
            if x[0] == 'let': v[x[1]] = ev(x[2], v, env)
            elif x[0] == 'ret':
                if ev(x[1], v, env) % 5 == 0: raise Ret(ev(x[2], v, env) % M)
            elif x[0] == 'fail':
                if ev(x[1], v, env) % 4 == 0: raise Fail(x[2])
            elif x[0] == 'brk':
                if ev(x[1], v, env) % 3 == 0: raise Brk
            else:
                for q in range(x[2]):
                    try:
                        z = bl(x[3], {**v, x[1]: q}, env)
                        if x[3][1][0] != 'prov': log.append(f't {z}')
                    except Brk: break
        if t[0] != 'prov': return ev(t, v, env)
        new = dict(env); live = []; chain = lambda i: [n for n in t[1] if g.lay[n]['i'] == i and not g.lay[n]['wrap']] + [n for n in t[1] if g.lay[n]['i'] == i and g.lay[n]['wrap']]
        done = []
        def visit(n):   # depth first in written order, what a layer needs before the layer (compiler/check/service.blood)
            if n in done: return
            l = g.lay[n]; ch = chain(l['i'])
            for j in sorted(l['needs']):
                if j != l['i']: chain(j) and visit(chain(j)[-1])
                elif ch.index(n): visit(ch[ch.index(n) - 1])
            done.append(n)
        for n in t[1]: visit(n)
        for n in done:
            l = g.lay[n]; k = ev(t[2][n], v, env) if n in t[2] else 0; z = Inst(n, dict(new)); live.append(z); new[l['i']] = z
            if l['state']: log.append(f'mk {n} {k}'); z.v = {'k': k, 'st': (op(z.env, *l['init'], k) if l['init'] else k) % 97}
        def end(err):
            for z in reversed(live):
                if z.l['state']: z.l['err'] and err and log.append(f'oops {z.n}'); log.append(f'bye {z.n} {z.v["st"]}')
        try: q = bl(t[3], v, new)
        except Fail: end(True); raise
        except (Ret, Brk): end(False); raise
        end(False); return q
    for f in g.fns:
        if not f['needs']:
            for x in (1, 2, 7): log.append(f'== u{f["k"]} {x}'); log.append(f'r {call(f, x, {})}')
    return log
def one(i):
    r = random.Random(f'provide/{SEED}/{i}'); CUR.g = g = G.__new__(G); 
    try: g.__init__(r); src, n = text(g); want = run(g)
    except (TimeoutError, RecursionError): return None
    if not n or len(want) > 6000: return None
    d = f'{T}/{i}'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); open(d + '/package.blood', 'w').write('Package { name: "p", entry: "p.main", caps: [.Stdio] }\n'); open(d + '/main.blood', 'w').write(src); out = {}
    env = dict(os.environ, BLOOD_JOBS='2', NO_COLOR='1'); p = subprocess.run([B, 'check'], cwd=d, capture_output=True, text=True, env=env)
    if p.returncode: return i, 'refused', re.sub(r'`[^`]*`', '`..`', (p.stderr + p.stdout).split('\n')[0])[:140], d
    for m in ['--dev', '--release']:
        q = subprocess.run([B, 'build', m, 'p.main', '-o', d + '/x'], cwd=d, capture_output=True, text=True, env=env)
        if q.returncode: return i, 'BUILD FAILED', (q.stderr + q.stdout)[:300], d
        out[m] = subprocess.run([d + '/x'], capture_output=True, text=True, timeout=30); 
    a, b = (o.stderr.strip().split('\n') for o in out.values())
    if a != b: return i, 'DEV != RELEASE', next((x for x in zip(a, b) if x[0] != x[1]), (len(a), len(b))), d
    if a != want: j = next((j for j, x in enumerate(zip(a, want)) if x[0] != x[1]), min(len(a), len(want))); return i, 'model', (a[max(0, j - 4):j + 4], want[max(0, j - 4):j + 4]), d
    shutil.rmtree(d, ignore_errors=True); return i, 'ok', '', d
if __name__ == '__main__':
    end = time.time() + SECS; i = 0; c = collections.Counter(); seen = collections.Counter()
    with ThreadPoolExecutor(3) as ex:
        while time.time() < end:
            for x in ex.map(one, range(i, i + 12)):
                if not x: c['skipped'] += 1; continue
                c[x[1]] += 1
                if x[1] != 'ok':
                    k = (x[1], x[2] if x[1] == 'refused' else ''); seen[k] += 1
                    if seen[k] <= 2: print(f'--- {x[0]} {x[1]} {x[3]}\n   ', x[2])
            i += 12
    print(f'provide seed {SEED}: {dict(c)}')
