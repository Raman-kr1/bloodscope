import sys, random
seed, nf, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
R = random.Random(seed); C = R.choice
T = {'u8': (8, 0), 'u16': (16, 0), 'u32': (32, 0), 'u64': (64, 0), 'i8': (8, 1), 'i16': (16, 1), 'i32': (32, 1), 'i64': (64, 1)}; TN = list(T)
def wrap(v, t):
    b, s = T[t]; v &= (1 << b) - 1
    return v - (1 << b) if s and v >> (b - 1) else v
def lit(v, t): return f"{v}{t}" if v >= 0 else f"(-{-v}{t})"
def rv(t):
    b, s = T[t]; lo, hi = (-(1 << b - 1) + 1, (1 << b - 1) - 1) if s else (0, (1 << b) - 1)
    return C([0, 1, 2, 3, 7, hi, hi - 1, lo, R.randint(lo, hi), R.randint(max(lo, -9), 9)])
tdiv = lambda a, b: abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
# expression => (source, eval(env))
def E(t, d, V):
    if d <= 0 or R.random() < .15:
        vs = [n for n, u in V.items() if u == t]
        if vs and R.random() < .75: n = C(vs); return n, lambda e: e[n]
        v = rv(t); return lit(v, t), lambda e: v
    k = R.randrange(15); b, s = T[t]
    if k < 5:
        o = C('+-*&|^'); l, f = E(t, d - 1, V); r, g = E(t, d - 1, V)
        F = {'+': lambda x, y: x + y, '-': lambda x, y: x - y, '*': lambda x, y: x * y, '&': lambda x, y: x & y, '|': lambda x, y: x | y, '^': lambda x, y: x ^ y}[o]
        return f"({l} {o} {r})", lambda e: wrap(F(f(e), g(e)), t)
    if k == 5:
        o = C(['<<', '>>']); l, f = E(t, d - 1, V); n = R.randint(0, b - 1)
        return f"({l} {o} {n}{t})", lambda e: wrap(f(e) << n if o == '<<' else f(e) >> n, t)
    if k == 6:
        o = C('/%'); l, f = E(t, d - 1, V); c = C([1, 2, 3, 5, 7, 10, 16, 100, 127] + ([-2, -3, -7, -10] if s else [128, 200, 255]))
        def dv(e): x = f(e); q = tdiv(x, c); return wrap(q if o == '/' else x - q * c, t)
        return f"({l} {o} {lit(c, t)})", dv
    if k in (7, 8, 9):
        u = C([x for x in TN if x != t]); l, f = E(u, d - 1, V); return f"({l}).to_{t}()", lambda e: wrap(f(e), t)
    if k in (10, 11):
        c, h = B(d - 1, V); l, f = E(t, d - 1, V); r, g = E(t, d - 1, V)
        return f"(if {c} {{ {l} }} else {{ {r} }})", lambda e: f(e) if h(e) else g(e)
    if k == 12: l, f = E(t, d - 1, V); return f"(~{l})", lambda e: wrap(~f(e), t)
    if k == 13 and s: l, f = E(t, d - 1, V); return f"(-{l})", lambda e: wrap(-f(e), t)
    if k == 14:
        l, f = E(t, d - 1, V); a, p = E(t, d - 1, V); z, q = E(t, d - 1, V); y, w = E(t, d - 1, V)
        return f"(match ({l} & 3{t}) {{ 0 => {a}, 1 | 2 => {z}, _ => {y} }})", lambda e: (lambda v: p(e) if v == 0 else q(e) if v < 3 else w(e))(f(e) & 3)
    return E(t, d - 1, V)
def B(d, V):
    if d > 0 and R.random() < .3:
        l, f = B(d - 1, V); r, g = B(d - 1, V); o = C(['&&', '||']); return f"({l} {o} {r})", (lambda e: f(e) and g(e)) if o == '&&' else (lambda e: f(e) or g(e))
    t = C(TN); o = C(['<', '<=', '==', '!=', '>', '>=']); l, f = E(t, d, V); r, g = E(t, d, V)
    import operator as O
    F = {'<': O.lt, '<=': O.le, '==': O.eq, '!=': O.ne, '>': O.gt, '>=': O.ge}[o]; return f"({l} {o} {r})", lambda e: F(f(e), g(e))
P = ["namespace fold", "", "pub fn main() -> u8 { 0 }", "", "struct Pair { x: i64, y: u8 }", ""]
for i in range(nf):
    V = {n: C(TN) for n in 'abc'}; rt = C(TN); args = dict(V); body = []; prog = []
    for j in range(R.randint(1, 3)):
        t = C(TN); n = f"v{j}"; s_, f_ = E(t, 3, V); body.append(f"    let {n}: {t} = {s_}"); prog.append(('let', n, f_)); V[n] = t
        kk = R.randrange(4)
        if kk == 0:
            m = R.randint(1, 9); W = dict(V); W['i'] = 'u64'; s2, f2 = E(t, 2, W); body.append(f"    for i in 0u64..{m}u64 {{ {n} = {s2} }}"); prog.append(('for', n, m, f2))
        elif kk == 1:
            W = dict(V); m = R.randint(2, 5); W['i'] = 'u64'; s2, f2 = E(t, 2, W); c, h = B(1, W)
            body += [f"    let arr{j}: [{t}; 4] = [0{t}; 4]", f"    for i in 0u64..{m * 2}u64 {{", f"        if {c} {{ continue }}", f"        arr{j}[i & 3] = arr{j}[(i + 1) & 3] ^ {s2}", "    }", f"    {n} = arr{j}[0] + arr{j}[1] * 3 - arr{j}[2] ^ arr{j}[3]"]; prog.append(('arr', n, m * 2, h, f2, t))
        elif kk == 2:
            s2, f2 = E('i64', 2, V); s3, f3 = E('u8', 2, V); body += [f"    let p{j} = Pair {{ x: {s2}, y: {s3} }}", f"    p{j}.x += p{j}.y.to_i64()", f"    {n} = {n} ^ " + (f'p{j}.x' if t == 'i64' else f'p{j}.x.to_{t}()')]; prog.append(('pair', n, f2, f3, t))
    r, g = E(rt, 3, V)
    def run(e):
        e = dict(e)
        for st in prog:
            if st[0] == 'let': e[st[1]] = st[2](e)
            elif st[0] == 'for':
                for q in range(st[2]): e['i'] = q; e[st[1]] = st[3](e)
            elif st[0] == 'arr':
                A = [0] * 4
                for q in range(st[2]):
                    e['i'] = q
                    if st[3](e): continue
                    A[q & 3] = A[(q + 1) & 3] ^ st[4](e)
                e[st[1]] = wrap(wrap(A[0] + A[1] * 3 - A[2], st[5]) ^ A[3], st[5])
            else: e[st[1]] = e[st[1]] ^ wrap(wrap(st[2](e) + st[3](e), 'i64'), st[4])
        return g(e)
    P += ["@overflow(wrap)", f"fn f{i}({', '.join(f'{n}: {t}' for n, t in args.items())}) -> {rt} {{"] + body + [f"    {r}", "}"]
    cs = [{n: rv(t) for n, t in args.items()} for _ in range(8)]
    P += [f'test "check {i}" {{'] + [f"    assert f{i}({', '.join(lit(c[n], args[n]) for n in 'abc')}) == {lit(run(c), rt) if run(c) != -(1 << T[rt][0] - 1) or not T[rt][1] else f'(-{(1 << T[rt][0] - 1) - 1}{rt} - 1{rt})'}" for c in cs[:3]]
    P += [f"    let xs: Vec<({args['a']}, {args['b']}, {args['c']}, {rt})> = []"] + [f"    xs.push(({', '.join(lit(c[n], args[n]) for n in 'abc')}, {lit(run(c), rt) if run(c) != -(1 << T[rt][0] - 1) or not T[rt][1] else f'(-{(1 << T[rt][0] - 1) - 1}{rt} - 1{rt})'}))" for c in cs] + [f"    for k in 0..xs.len() {{ assert f{i}(xs[k].0, xs[k].1, xs[k].2) == xs[k].3 }}", "}", ""]
open(out, 'w').write('\n'.join(P) + '\n')
