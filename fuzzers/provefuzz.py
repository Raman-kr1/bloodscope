"""When the compiler accepts a value for `type R = u8 where ..` with no run-time check, it has proved the rule: no input may break it.
Also: a match on R accepted without `_` must cover every value of R. Then the accepted functions run on all engines, array indexes included, and must match Python.
provefuzz.py WORK seed functions [batches] [--selftest]"""
import collections, os, random, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W, seed, N = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); K = int((sys.argv + ['3'])[4]); B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood')); HI = {'u8': 255, 'u16': 65535, 'u32': 2**32 - 1, 'u64': 2**64 - 1}
class Trap(Exception): pass
class Break(Exception): pass
def ck(v, m):
    if 0 <= v <= m: return v
    raise Trap('integer_overflow')
def dv(a, b, r):
    if b == 0: raise Trap('division_by_zero')
    return a % b if r else a // b
def sh(a, b, w, m, left):
    if b >= w: raise Trap('shift')
    return (a << b) & m if left else a >> b
def ix(xs, i):
    if i >= len(xs): raise Trap('bounds_check')
    return xs[i]
def lp(n, c, e, z, step):   # loop (n = start) { if c(n) { e(n) } else if n < step { z } else { continue(n - step) } }
    while not c(n):
        if n < step: return z()
        n -= step
    return e(n)
def law(r):   # (blood text, python text)
    t = r.choice(['u8', 'u8', 'u8', 'u16', 'u32', 'u64']); m = HI[t]; a, b = sorted(r.choice([0, 1, 2, 3, 5, 9, 10, 31, 63, 100, 127, 128, 200, 254, 255, m, m - 1, m // 2]) for _ in range(2)); k = r.choice([0, 1, 2, 3, 4, 5, 6, 9, 0, 1, 5, 6, 5, 6, r.randrange(11)])
    s = [f'self <= {b}', f'self >= {a}', f'self < {max(b, 1)}', f'self > {min(a, m - 1)}', f'self != {a}', f'self >= {a} && self <= {b}', f'self > {a} && self < {min(b + 2, m)}' if a < b else 'self == ' + str(a), (f'self < {a + 1}' if a < m else f'self <= {a}') + f' || self > {b - 1 if b else 0}', f'self % {r.choice([2, 3, 10])} == 0', f'!(self > {b})', f'self & {r.choice([1, 7, 240])} == 0'][k]
    return t, s, re.sub(r'!(?!=)', ' not ', s.replace('&&', 'and').replace('||', 'or')).replace('self', 'x')
class G:
    def __init__(s, r, L): s.r = r; s.L = L
    def lit(s, t): r = s.r; return min(HI[t], max(0, r.choice([0, 1, 2, 3, 5, 9, 10, 31, 63, 100, 127, 128, 200, 254, 255, HI[t], HI[t] - 1, HI[t] // 2, *s.near, *s.near]) + r.choice([0, 0, 0, 1, -1])))
    def e(s, t, d, V):
        r = s.r; m = HI[t]; w = m.bit_length(); vs = [v for v, u in V.items() if u == t]
        if d <= 0 or r.random() < .25:
            if vs and r.random() < .75: v = r.choice(vs); return v, v
            v = s.lit(t); return f'{v}{t}', str(v)
        k = r.random(); a, pa = s.e(t, d - 1, V); b, pb = s.e(t, d - 1, V)
        if k < .4: o = r.choice('+-*+-'); return f'({a} {o} {b})', f'ck({pa} {o} {pb}, {m})'
        if k < .5: o = r.choice('/%'); c = s.lit(t) or 3; return (f'({a} {o} {c}{t})', f'dv({pa}, {c}, {o == "%"})') if r.random() < .8 else (f'({a} {o} {b})', f'dv({pa}, {pb}, {o == "%"})')
        if k < .6: o = r.choice('&|^'); return f'({a} {o} {b})', f'({pa} {o} {pb})'
        if k < .68: o = r.choice(['<<', '>>']); c = r.randrange(w); return f'({a} {o} {c}{t})', f'sh({pa}, {c}, {w}, {m}, {o == "<<"})'
        if k < .74: return f'{a}.wrapping_{(o := r.choice(["add", "sub", "mul"]))}({b})', f'(({pa} {dict(add="+", sub="-", mul="*")[o]} {pb}) & {m})'
        if k < .78: return f'{a}.saturating_add({b})', f'min({pa} + {pb}, {m})'
        if k < .88: c, pc = s.c(1, V); return f'(if {c} {{ {a} }} else {{ {b} }})', f'({pa} if {pc} else {pb})'
        if k > .95 and d > 1:   # match with a guard, or a loop that carries a value
            s.n += 1; v = f'm{s.n}'; U = {**V, v: t}; c, pc = s.c(1, U); x, px = (v, v) if r.random() < .5 else s.e(t, 1, U)
            if r.random() < .5: l = s.lit(t); return f'(match {a} {{ {l} => {b}, {v} if {c} => {x}, _ => {b} }})', f'(lambda {v}: {pb} if {v} == {l} else {px} if {pc} else {pb})({pa})'
            q = r.randrange(1, 5); return f'(loop ({v}: {t} = {a} % 50) {{ if {c} {{ {x} }} else if {v} < {q} {{ {b} }} else {{ continue({v} - {q}) }} }})', f'lp({pa} % 50, lambda {v}: {pc}, lambda {v}: {px}, lambda: {pb}, {q})'
        u = r.choice([x for x in HI if x != t]); a, pa = s.e(u, d - 1, V); return f'{a}.to_{t}()', f'({pa} & {m})'
    def c(s, d, V):
        r = s.r; bs = [v for v, u in V.items() if u == 'bool']
        if bs and r.random() < .2: v = r.choice(bs); return v, v
        if d > 0 and r.random() < .5:
            k = r.random(); a, pa = s.c(d - 1, V)
            if k < .25: return f'!({a})', f'(not ({pa}))'
            b, pb = s.c(d - 1, V); return (f'({a} && {b})', f'({pa} and {pb})') if k < .7 else (f'({a} || {b})', f'({pa} or {pb})')
        t = r.choice([u for u in V.values() if u != 'bool']); a, pa = s.e(t, r.choice([0, 0, 0, 1]), V); o = r.choice(['<', '<=', '>', '>=', '==', '!=', '<', '<=', '>', '>=']); l = s.lit(t); b, pb = (f'{l}{t}', str(l)) if r.random() < .8 else s.e(t, r.choice([0, 1]), V)
        return (f'{a} {o} {b}', f'({pa} {o} {pb})') if r.random() < .85 else (f'{b} {o} {a}', f'({pb} {o} {pa})')
    def st(s, V, d, ind, ret, loop=False):   # statements: blood lines, python lines
        r = s.r; o = []; p = []; V = dict(V)
        for _ in range(r.choice([0, 1, 1, 2, 3])):
            k = r.random(); t = r.choice(s.ts); vs = [v for v in V if v[0] == 'v' and V[v] != 'bool']
            if k < .3: s.n += 1; v = f'v{s.n}'; a, pa = s.e(t, 2, V); o.append(f'let {v}: {t} = {a}'); p.append(ind + f'{v} = {pa}'); V[v] = t
            elif k < .36: s.n += 1; v = f'v{s.n}'; a, pa = s.c(2, V); o.append(f'let {v} = {a}'); p.append(ind + f'{v} = {pa}'); V[v] = 'bool'
            elif k < .6 and vs: v = r.choice(vs); a, pa = s.e(V[v], 1, V); q = r.choice(['=', '+=', '-=', '=']); o.append(f'{v} {q} {a}'); p.append(ind + f'{v} = ' + (pa if q == '=' else f'ck({v} {q[0]} {pa}, {HI[V[v]]})'))
            elif k < .82 and d > 0:
                a, pa = s.c(2, V); o1, p1 = s.st(V, d - 1, ind + ' ', ret, loop); o2, p2 = s.st(V, d - 1, ind + ' ', ret, loop); o.append(f'if {a} {{ {"; ".join(o1)} }} else {{ {"; ".join(o2)} }}'); p += [ind + f'if {pa}:', ind + ' pass', *p1, ind + 'else:', ind + ' pass', *p2]
            elif k < .9 and d > 0: s.n += 1; i = f'i{s.n}'; n = r.randrange(1, 5); o1, p1 = s.st({**V, i: 'u64'}, d - 1, ind + ' ', ret, True); o.append(f'for {i} in 0..{n} {{ {"; ".join(o1)} }}'); p += [ind + f'for {i} in range({n}):', ind + ' pass', *p1]
            elif loop and k < .95: a, pa = s.c(1, V); q = r.choice(['break', 'continue']); o.append(f'if {a} {{ {q} }}'); p += [ind + f'if {pa}: {q}']
            else: a, pa = s.c(2, V); v, pv = ret(V); o.append(f'if {a} {{ return {v} }}'); p += [ind + f'if {pa}: return {pv}']
        s.V = V; return o, p
    def fn(s, k):
        r = s.r; s.n = 0; R = r.choice(s.L); name, t, text, py = R; ok = eval('lambda x: ' + py); s.near = [int(x) for x in re.findall(r'\d+', text)]; s.ts = [t, t, t, r.choice(list(HI))]; pars = {}; kind = r.choice(['ret', 'ret', 'ret', 'idx', 'match']); dom = {}
        for v in 'ab':
            if r.random() < .3: q = r.choice([x for x in s.L]); pars[v] = q[0]; dom[v] = q
            else: pars[v] = r.choice(s.ts); dom[v] = None
        V = {v: dom[v][1] if dom[v] else u for v, u in pars.items()}; good = next((x for x in [*s.near, 0, 1, 2, 12, 30, HI[t]] if ok(x)), None)
        if good is None: return None
        n = r.choice([1, 4, 10, 32, 100]); T = t if kind != 'idx' else 'u64'
        if kind == 'idx': s.near = [n, n - 1]; s.ts = ['u64', 'u64', t]
        def ret(V):
            if kind == 'match': return str(x := r.randrange(9)) + 'u8', str(x)
            a, pa = s.e(T, r.choice([0, 1, 1, 2]), V); return (f'xs[{a}]', f'ix(xs, {pa})') if kind == 'idx' else (a, pa) if r.random() < .15 else (f'{good}{t}', str(good))
        o, p = s.st(V, 2, ' ', ret); V = s.V
        if kind == 'match':   # exhaustive over the rule's values?
            top = [x for x in range(41) if ok(x)]; r.shuffle(top); top = top[:r.choice([len(top), len(top), max(1, len(top) - 1)])]
            if not top or len(top) > 14 or any(ok(x) for x in [41, 100, 128, 255, HI[t]] if x <= HI[t]) and r.random() < .8: return None
            pars['a'] = name; dom['a'] = R; o, p = [], []; body = 'match a { ' + ', '.join(f'{x} => {j}u8' for j, x in enumerate(top)) + ' }'; p.append(f' return {dict((x, j) for j, x in enumerate(top))}[a]')
        elif kind != 'idx' and r.random() < .8 and [v for v, u in V.items() if u == t and v[0] != 'i'] or kind == 'idx' and r.random() < .5 and [v for v, u in V.items() if u == 'u64' and v[0] != 'i']:   # near misses: a guard close to the rule, something in between, then the value
            v = r.choice([v for v, u in V.items() if u == T and v[0] != 'i']); lo, hi = (0, n - 1) if kind == 'idx' else next(((min(z), max(z)) for z in [[x for x in {*s.near, *(x + 1 for x in s.near), *(x - 1 for x in s.near), 0, m_} if 0 <= x <= m_ and ok(x)] for m_ in [HI[t]]] if z), (0, 0)); r.random()   # (not used; keeps old seeds the same)
            off = r.choice([0, 0, 0, 0, 0, 1, -1]); q = []; pq = []
            if hi < HI[T] or r.random() < .1: q.append(r.choice([f'{v} <= {hi + off}', f'{v} < {hi + 1 + off}', f'!({v} > {hi + off})', f'{hi + off} >= {v}'] if 0 <= hi + off < HI[T] else [f'{v} <= {hi}']))
            if lo > 0 or r.random() < .1: q.append(r.choice([f'{v} >= {max(0, lo + off)}', f'{v} > {max(0, lo - 1 + off)}', f'!({v} < {max(0, lo + off)})', f'{max(0, lo + off)} <= {v}']))
            if r.random() < .3: q.insert(r.randrange(len(q) + 1), None)
            q = q or [f'{v} >= 0']; x_ = [s.c(1, V) if y is None else (y, re.sub(r'!(?!=)', ' not ', y)) for y in q]; j = r.choice([' && '] * 5 + [' || ']); c, pc = j.join(x[0] for x in x_), '(' + j.replace('&&', 'and').replace('||', 'or').join(x[1] for x in x_) + ')'
            V0 = dict(V); o1, p1 = s.st(V, 1, '  ', ret) if r.random() < .6 else ([], []); w = f'{v}{T}' if 0 else v; z = r.random(); y = r.randrange(1, 9)
            e_, pe = (w, w) if z < .6 else s.e(T, 1, s.V if o1 else V) if z < .8 else (f'({w} / {y}{T})', f'dv({w}, {y}, False)') if z < .85 else (f'({w} % {y}{T})', f'dv({w}, {y}, True)') if z < .9 else (f'({w} + {y}{T} - {y}{T})', f'ck(ck({w} + {y}, {HI[T]}) - {y}, {HI[T]})') if z < .95 else (f'({w} & {y}{T})', f'({w} & {y})')
            if kind == 'idx': e_, pe = f'xs[{e_}]', f'ix(xs, {pe})'
            g_ = ('0u8', '0') if kind == 'idx' else (f'{good}{t}', str(good)); form = r.randrange(7); inner = '; '.join(o1 + [e_]); P1 = p1 + [f'  return {pe}']
            if form == 0: body = f'if {c} {{ {inner} }} else {{ {g_[0]} }}'; p += [f' if {pc}:', *P1, f' return {g_[1]}']
            elif form == 1: body = f'if !({c}) {{ {g_[0]} }} else {{ {inner} }}'; p += [f' if not {pc}: return {g_[1]}', ' if True:', *P1]
            elif form == 2: body = f'if !({c}) {{ return {g_[0]} }}; {inner}'; p += [f' if not {pc}: return {g_[1]}', ' if True:', *P1]
            elif form in (4, 5, 6) and v in c:   # the guard is on a fresh name for v
                s.n += 1; n_ = f'm{s.n}'; sub = lambda x: re.sub(r'\b' + v + r'\b', lambda _: n_, x); c1, pc1, e1, pe1 = map(sub, (c, pc, e_, pe)); q = r.randrange(1, 5)
                if form == 4: body = f'match {v} {{ {n_} if {c1} => {{ {"; ".join(o1 + [e1])} }}, _ => {g_[0]} }}'; p += [f' {n_} = {v}', f' if {pc1}:', *p1, f'  return {pe1}', f' return {g_[1]}']
                elif form == 5: body = f'loop ({n_}: {T} = {v} % 50) {{ if {c1} {{ {"; ".join(o1 + [e1])} }} else if {n_} < {q} {{ {g_[0]} }} else {{ continue({n_} - {q}) }} }}'; p += [f' {n_} = {v} % 50', ' while True:', f'  if {pc1}:', *[' ' + x for x in p1], f'   return {pe1}', f'  if {n_} < {q}: return {g_[1]}', f'  {n_} -= {q}']
                else: body = f'let op_: Option<{T}> = .Some({v}); if op_ is .Some({n_}) && ({c1}) {{ {"; ".join(o1 + [e1])} }} else {{ {g_[0]} }}'; p += [f' {n_} = {v}', f' if {pc1}:', *p1, f'  return {pe1}', f' return {g_[1]}']
            else: body = f'let ok_ = {c}; if ok_ {{ {inner} }} else {{ {g_[0]} }}'; p += [f' ok_ = {pc}', ' if ok_:', *P1, f' return {g_[1]}']
        else: c, pc = s.c(2, V); a, pa = ret(V); b, pb = ret(V) if r.random() < .3 else ((f'{good}{t}', str(good)) if kind == 'ret' else ('0u8', '0')); body = f'if {c} {{ {a} }} else {{ {b} }}'; p.append(f' return {pa} if {pc} else {pb}')
        sig = ', '.join(f'{v}: {u}' for v, u in pars.items()) + (f', xs: [u8; {n}]' if kind == 'idx' else ''); out = name if kind == 'ret' else 'u8'
        return dict(k=k, kind=kind, src=f'fn f{k}({sig}) -> {out} {{ {"; ".join(o + [body])} }}', py=f'def f(a, b, xs):\n' + '\n'.join(p), dom=[dom['a'], dom['b']], ty=[dom[v][1] if dom[v] else pars[v] for v in 'ab'], n=n, law=R, near=[int(x) for x in re.findall(r'\d+', body + ' '.join(o))])
def go(d, *a): p = subprocess.run([B, *a], cwd=d, capture_output=True, text=True, errors='replace', env=dict(os.environ, BLOOD_JOBS='3', NO_COLOR='1')); return p.returncode, p.stdout + p.stderr
def one(i):
    s = seed * 1000 + i; r = random.Random(s); L = [(f'R{j}', *law(r)) for j in range(24)]; g = G(r, L); F = {}
    while len(F) < N: f = g.fn(len(F)); f and F.__setitem__(f['k'], f)
    d = f'{W}/tmp/pv{s}'; os.makedirs(d, exist_ok=True); open(d + '/package.blood', 'w').write('Package { name: "pv", entry: "pv.main" }\n'); head = 'namespace pv\n\n' + ''.join(f'type {n} = {t} where {x}\n' for n, t, x, _ in L); why = collections.Counter(); out = []; form = lambda f: next((x for x in ['let op_', 'loop (', 'match ', 'for ', 'return'] if x in f['src']), 'plain') if f['kind'] == 'ret' else f['kind']; made = collections.Counter(map(form, F.values()))
    def write(extra='\npub fn main() -> u8 { 0 }\n'): open(d + '/main.blood', 'w').write(head + '\n'.join(f['src'] for f in F.values()) + extra); return {len(L) + 3 + j: k for j, k in enumerate(F)}
    for _ in range(9):
        at = write(); rc, o = go(d, 'check', '--all-errors')
        if rc == 0: break
        bad = {at[int(n)]: m for m, n in re.findall(r'^(?:error: )?\[\w+\] (.*?) at main\.blood:(\d+):', o, re.M) if int(n) in at}
        if not bad: return s, 0, 0, [('STUCK', o[:900])], why
        for k, m in bad.items(): why[F[k]['kind'] + ': ' + re.sub(r'`[^`]*`', '`..`', m).split(' (pv.')[0][:80]] += 1; del F[k]
    else: return s, 0, 0, [('STUCK', 'still refused after 9 rounds, so nothing here is accepted yet: ' + o[:600])], why
    ran = 0; T = []; exp = {}
    for k, f in F.items():
        env = dict(lp=lp, ck=ck, dv=dv, sh=sh, ix=ix, Trap=Trap); exec(f['py'], env); fn = env['f']; xs = [(j * 7 + 3) % 256 for j in range(f['n'])]; ok = eval('lambda x: (' + f['law'][3] + ')' + ' and x % 7 != 3' * ('--selftest' in sys.argv)); P = []
        for j in 0, 1:
            m = HI[f['ty'][j]]; S = set(range(256)) if j == 0 and m == 255 else {0, 1, 2, 7, 12, 50, 128, 254, 255, 256, m, m - 1, m // 2} | {x + y for x in f['near'] for y in (-1, 0, 1)} | {r.randrange(m + 1) for _ in range(6)}
            S = {x for x in S if 0 <= x <= m}; D = f['dom'][j]
            if D: q = eval('lambda x: ' + D[3]); S = {x for x in S if q(x)}
            P.append(sorted(S)[:260] if len(S) <= 260 else r.sample(sorted(S), 260))
        good = []; traps = []; broken = []
        for a in P[0]:
            for b in P[1][:26]:
                ran += 1
                try: v = fn(a, b, xs)
                except Trap as e: traps.append((a, b, str(e))); continue
                except KeyError: out.append(('NOT EXHAUSTIVE', f'{f["law"][2]} a={a} | {f["src"]}')); break
                if f['kind'] == 'ret' and not ok(v): broken.append((a, b, 'assertion_failed')); continue   # accepted, so it must stop at run time (a bad constant does, #2647)
                good.append((a, b, v))
            else: continue
            break
        cv = lambda x, j: f'{f["dom"][j][0]}({f["ty"][j]}.black_box({x}))' if f['dom'][j] else f'{f["ty"][j]}.black_box({x})'
        xa = ', [' + ', '.join(f'{x}u8' for x in xs) + ']' if f['kind'] == 'idx' else ''; ty = f['law'][1] if f['kind'] == 'ret' else 'u8'
        if good: T.append(f'test "g{k}" {{ ' + '; '.join(f'let r{j}: {ty} = f{k}({cv(a, 0)}, {cv(b, 1)}{xa}); assert {ty}.black_box(r{j}) == {v}' for j, (a, b, v) in enumerate(r.sample(good, min(6, len(good))))) + ' }')
        for j, (a, b, e) in enumerate(r.sample(broken, min(3, len(broken))) + r.sample(traps, min(2, len(traps)))): T.append(f'test "t{k}x{j}" {{ let r: {ty} = f{k}({cv(a, 0)}, {cv(b, 1)}{xa}); assert {ty}.black_box(r) >= 0 }}'); exp[f't{k}x{j}'] = e; why['accepted, but some input breaks the rule'] += e == 'assertion_failed' and j == 0
    write('\npub fn main() -> u8 { 0 }\n' + '\n'.join(T) + '\n')
    for m in [['--engine', 'vm'], ['--dev'], ['--release']]:
        rc, o = go(d, 'test', '--all-reaching', *m)
        for h, body in re.findall(r'^pv\.(\w+) .*\n((?:  .*\n?)*)', o, re.M):
            e = exp.get(h); fl = re.search(r'fail cases=\d+: (.*)', body)
            if fl and not (e and e in fl[1]): out.append((m[-1] + ' ' + h, f'expected {e or "a value"}, got {fl[1][:120]} | {F[int(re.search(chr(92) + "d+", h)[0])]["src"]}'))
        y = re.search(r'picked=(\d+).*? passed=(\d+) failed=(\d+).*refused=(\d+)', o); 
        if not y or int(y[4]) or int(y[3]) != len(exp) or int(y[1]) != len(T): out.append((m[-1], f'{y[0] if y else o[:900]}, expected {len(exp)} to stop with an error out of {len(T)}: ' + '\n'.join(l[:300] for l in o.split('\n') if l.startswith('refused') or l.startswith('['))[:900]))
    return s, len(F), ran, out, why, collections.Counter(map(form, F.values()))
if __name__ == '__main__':
    A = R = D = 0; Y = collections.Counter(); KS = collections.Counter()
    with ThreadPoolExecutor(3) as ex:
        for s, a, n, out, why, *ks in ex.map(one, range(K)):
            A += a; R += n; Y += why; D += len(out); KS += ks[0] if ks else collections.Counter()
            for e, t in sorted(out, key=lambda z: len(z[1]))[:8]: print(s, e, '|', t[:900])
    print(f'{A} accepted functions {dict(KS)}, {R} inputs, {D} problems'); print('refused:', Y.most_common(12))
