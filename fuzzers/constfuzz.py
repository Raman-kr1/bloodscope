"""A calculation gives the same answer at compile time and at run time, to the bit (NaN only has to be NaN).
Each random expression is evaluated three ways: C = const, L = the same literals in a function (the backend may fold it), R = values hidden behind black_box.
constfuzz.py WORK seed expressions [programs] [--selftest | --std [part of a name]]
--std calls every public std function whose arguments can be made up, instead of random arithmetic."""
import os, random, re, struct, subprocess, sys, collections
from concurrent.futures import ThreadPoolExecutor
W, seed, N = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); K = int(([a for a in sys.argv if a[0] != '-'][:5] + ['3'])[4]); B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood'))
PLANT = '--selftest' in sys.argv; STD = '--std' in sys.argv; ONLY = sys.argv[sys.argv.index('--std') + 1] if STD and sys.argv[-1] != '--std' else ''
INT = {'u8': (8, 0), 'u16': (16, 0), 'u32': (32, 0), 'u64': (64, 0), 'i8': (8, 1), 'i16': (16, 1), 'i32': (32, 1), 'i64': (64, 1)}; FL = ['f64', 'f32']; ALL = list(INT) + FL * 4 + ['bool']
F1 = 'abs sqrt floor ceil trunc round round_ties_even fract sin cos tan asin acos atan exp exp2 expm1 ln log2 log10 log1p sinh cosh tanh cbrt erf erfc signum'.split(); F2 = 'min max minimum maximum copysign atan2 hypot pow rem_euclid'.split()
D64 = [0.0, -0.0, 1.0, -1.0, 0.5, 1.5, 2.5, -2.5, 0.1, 3.14159, 1e-310, 5e-324, 2.2250738585072014e-308, 1.7976931348623157e308, 1e22, 9007199254740993.0, 4294967296.5, -0.49999999999999994, 1e-7, 100.25, 709.8, -745.2, 0.7071067811865476, float('inf'), float('-inf'), float('nan'), 16777217.0, 65504.0, 65520.0, 6e-8, 3.4028235677973366e38, 1.401298464324817e-45]
class G:
    def __init__(s, r): s.r = r
    def val(s, t):
        r = s.r
        if t == 'bool': return r.choice(['true', 'false'])
        if t in INT:
            b, sg = INT[t]; lo, hi = (-(1 << b - 1), (1 << b - 1) - 1) if sg else (0, (1 << b) - 1); v = r.choice([0, 1, 2, 3, 7, 10, hi, hi - 1, lo, lo + 1, hi // 2 + 1, r.randint(lo, hi), r.randint(lo, hi), 1 << r.randrange(b - 1)])
            return f'{v}{t}' if v >= 0 else f'{t}.MIN' if v == lo else f'(-{-v}{t})'
        k = r.random()
        if t == 'f64': v = struct.unpack('<Q', struct.pack('<d', r.choice(D64) if k < .5 else r.uniform(-10, 10) if k < .8 else r.uniform(-1, 1) * 10.0 ** r.randint(-300, 300)))[0] if k < .95 else r.getrandbits(64)
        else:
            x = r.choice(D64) if k < .5 else r.uniform(-10, 10) if k < .8 else r.uniform(-1, 1) * 10.0 ** r.randint(-44, 37)
            try: v = struct.unpack('<I', struct.pack('<f', x))[0] if k < .95 else r.getrandbits(32)
            except OverflowError: v = 0x7f800000
        return f'{t}.from_bits({v}{"u64" if t == "f64" else "u32"})'
    def ex(s, t, d, A):
        r = s.r; C = r.choice; e = lambda u=t: s.ex(u, d - 1, A)
        if d <= 0 or r.random() < .1: A.append((t, s.val(t))); return f'@{len(A) - 1}@'
        if t == 'bool':
            u = C(ALL); k = r.random()
            if u == 'bool' or k < .2: return f'({e("bool")} {C(["&&", "||", "==", "!="])} {e("bool")})'
            if u in FL and k < .4: return f'{e(u)}.{C(["is_nan", "is_finite", "is_infinite"])}()'
            return f'({e(u)} {C(["<", "<=", ">", ">=", "==", "!="])} {e(u)})'
        k = r.random()
        if k < .06: return f'(if {e("bool")} {{ {e()} }} else {{ {e()} }})'
        if t in FL:
            o = 'f32' if t == 'f64' else 'f64'
            if k < .36: return f'({e()} {C("+-*/")} {e()})'
            if k < .62: return f'{e()}.{C(F1)}()'
            if k < .74: o = C(F2); return f'{e()}.{o}({s.ex(t, 0, A) if o == "copysign" else e()})'   # sqrt(-1) is NaN with a minus on x86 and without one on ARM, so only copy the sign of a written value
            if k < .79: return f'{e()}.fma({e()}, {e()})'
            if k < .81: return f'{e()}.lerp({e()}, {e()})'
            if k < .84: return f'(-({e()}))'   # -5i8.abs() is (-5i8).abs(), but -x.abs() is -(x.abs()): #1740
            if k < .90: return f'{e(o)}.to_{t}()'
            if k < .92: return f'{e()}.to_f16().to_{t}()'
            if k < .94: return f'{e()}.sin_cos().{C("01")}'
            return f'{e(C(list(INT)))}.to_{t}()'
        b, sg = INT[t]
        if k < .30: return f'{e()}.{C(["wrapping_add", "wrapping_sub", "wrapping_mul", "saturating_add", "saturating_sub", "saturating_mul"])}({e()})'
        if k < .42: return f'({e()}.checked_{C(["add", "sub", "mul", "div", "rem"])}({e()}) ?? {e()})'
        if k < .52: return f'({e()} {C("&|^")} {e()})'
        if k < .60: return f'({e()} {C(["<<", ">>"])} ({e()} & {b - 1}{t}))'
        if k < .66: return f'{e()}.{C(["rotate_left", "rotate_right"])}(({e()} & {b - 1}{t}))'
        if k < .74: return f'{e()}.{C(["wrapping_neg", "reverse_bits"] + (["abs", "div_floor(7" + t + ")#", "rem_floor(7" + t + ")#"] if sg else ["leading_zeros", "trailing_zeros", "popcount", "swap_bytes", "mul_hi(" + e() + ")#"]))}()'.replace('#()', '')
        if k < .80: return f'({e()} {C("+-*/%")} {e()})'
        if k < .84: return f'{e()}.{C(["min", "max"])}({e()})'
        if k < .92: return f'{e(C(FL))}.to_{t}()'
        u = C([x for x in INT if x != t]); return f'{e(u)}.to_{t}()'
STRS = ['', 'a', 'abc', 'Hello, World', ' x  y ', 'é😀', 'a,b,,c', '12', '-7', '0x1F', '3.25e2', 'aGVsbG8=', 'deadBEEF', 'true', 'a string that is longer than twenty-three bytes', 'ÀÉ straße', '../a/./b/', '2024-02-29T10:11:12Z', 'k=v&x=%20', 'aaa', '\\t\\n', '1.2.3', 'NaN', '184467440737095516160']
SHOW2 = list(dict.fromkeys(ALL + ['f16', 'str']))
class Std:
    """signatures of the public functions of the std that belongs to this compiler"""
    def __init__(s):
        s.fns = []; src = os.environ.get('BLOOD_STD', max(__import__('glob').glob(W + '/src-v*/std'), key=os.path.getmtime))
        for root, _, fs in os.walk(src):
            for f in fs:
                if f.endswith('.blood') and not f.endswith('_tests.blood') and not re.search(r'/(sys|os|rt|test|sync|ffi)(/|$)', root + '/' + f[:-6]):
                    text = open(root + '/' + f).read(); NS = [(m.start(), m[1]) for m in re.finditer(r'^namespace ([\w.#]+)', text, re.M)]
                    for m in re.finditer(r'^( *)pub fn ([\w.]+)\(([^()]*(?:\([^()]*\)[^()]*)*)\)( -> [^={\n]+)?([^\n]*)', text, re.M):
                        if m[1] or 'needs' in (m[4] or '') + m[5].split('{')[0] or 'needs' in m[5]: continue
                        ps = [q.strip() for q in re.split(r',(?![^<\[(]*[>\])])', m[3]) if q.strip()]; ret = (m[4] or '').replace(' -> ', '').strip(); fl = 'fails' in ret + m[5].split(' {')[0]; ret = re.split(r' (?:fails|requires|from|ensures)\b', ret)[0].strip()
                        q = [re.match(r'(mut |move )?(\w+): (?:view )?([^=]+)', x) for x in ps]
                        if any(x is None for x in q) or 'black_box' in m[2] or 'trim_heap' in m[2] or re.search(r'\.cap(acity)?$', m[2]): continue   # trim_heap asks the system, so its answer can change; a capacity is only promised to be large enough
                        q = [(x[1] or '', x[3].strip()) for x in q]; n = m[2]; ns = [x for at, x in NS if at < m.start()]; n = n if n.startswith('std.') or not ns else f'{ns[-1]}.{n}'
                        if not n.startswith('std.') or '#' in n or re.match(r'std\.(rt|perf|sys|ffi|os|sync)\.', n): continue
                        if ONLY in n and all(s.can(u) for _, u in q) and '?' not in s.sh(ret or 'str', 'r'): s.fns.append((n, q, ret, fl))
    def can(s, u): return u in INT or u in FL + ['bool', 'str', 'f16', '[u8]', 'Vec<u8>', 'std.Vec<u8>', 'Vec<str>', 'Vec<u64>', '[u64]', '[f32]', '[f64]', '[u32]', 'BigInt', 'std.bytes.Bytes'] or bool(re.fullmatch(r'simd<\w+, \d+>|\[\w+; \d+\]', u)) and '; 0' not in u
    def val(s, g, u):
        r = g.r; many = lambda v, n: '[' + ', '.join(g.val(v) for _ in range(n)) + ']'
        if u in INT and r.random() < .6: return f'{r.randrange(0, 20)}{u}'
        if u == 'f16': return f'f16.from_bits({r.choice([0, 0x8000, 0x3c00, 0x7bff, 1, 0x7c00, r.getrandbits(15)])}u16)'
        if u == 'str': return '"' + r.choice(STRS) + '"'
        if u in ('[u8]', 'Vec<u8>', 'std.Vec<u8>', 'std.bytes.Bytes'):
            b = r.choice(STRS).encode().decode('unicode_escape').encode('latin-1', 'replace') if r.random() < .6 else bytes(r.getrandbits(8) for _ in range(r.choice([0, 1, 4, 16, 33, 64]))); l = '[' + ', '.join(f'{x}u8' for x in b) + ']'; return f'std.bytes.Bytes.from_vec({l})' if 'Bytes' in u else l
        if u == 'Vec<str>': return '[' + ', '.join('"' + r.choice(STRS) + '"' for _ in range(r.randrange(4))) + ']'
        if u == 'BigInt': return f'(std.bigint.BigInt.parse("{r.choice([0, 1, -1, 255, 2**64, -2**64, r.getrandbits(200), -r.getrandbits(130)])}") ?? std.bigint.BigInt.zero())'
        m = re.fullmatch(r'(?:Vec<|\[)(\w+)[>\]]', u)
        if m: return many(m[1], r.choice([0, 1, 3, 8, 17]))
        m = re.fullmatch(r'simd<(\w+), (\d+)>', u)
        if m: return f'std.simd.{m[1]}x{m[2]}.from_array({s.val(g, f"[{m[1]}; {m[2]}]")})'
        m = re.fullmatch(r'\[(\w+); (\d+)\]', u)
        if m: return '[' + ', '.join(s.val(g, m[1]) if m[1] == 'f16' else g.val(m[1]) for _ in range(int(m[2]))) + ']'
        return g.val(u)
    def ex(s, g, A):
        n, q, ret, fl = g.r.choice(s.fns); pre = ''; args = []; show = []
        for c, u in q:
            j = len(A);
            if c == 'mut ' and re.fullmatch(r'\[\w+\]', u): z = g.r.choice([1, 4, 16, 40, 64]); u = f'[{u[1:-1]}; {z}]'
            u = 'std.bigint.BigInt' if u == 'BigInt' else u; A.append((u, s.val(g, u.replace('std.bigint.', '')), c))
            if c == 'mut ': pre += f'let m{j}: {u} = @{j}@; '; args.append(f'mut m{j}'); show.append(f'${{{s.sh(u, f"m{j}")}}}')
            else: args.append(('move ' if c else '') + f'@{j}@')
        e = f'{n}({", ".join(args)})'
        if fl: e = f'(try {{ {e}? }}).ok()'; ret = f'Option<{ret}>'
        if ret in ('', 'Option<>'): return f'{{ {pre}let _ = {e}; "{" ".join(show)}" }}'
        return f'{{ {pre}let r = {e}; "${{{s.sh(ret, "r")}}} {" ".join(show)}" }}'
    def sh(s, u, v):
        m = re.fullmatch(r'simd<(\w+), (\d+)>', u)
        if m: u, v = f'[{m[1]}]', f'std.simd.{m[1]}x{m[2]}.to_array({v})'
        m = re.fullmatch(r'(?:std\.)?Vec<(\w+)>|\[(\w+)(?:; \d+)?\]', u)
        if m and (m[1] or m[2]) in SHOW2: return f'a_{m[1] or m[2]}({v})'
        if u.endswith('bytes.Bytes'): return f'a_u8({v}.view_of())'
        m = re.fullmatch(r'(?:std\.)?Option<(.*)>', u)
        if m: return f'(match {v} {{ .Some(q) => j2("some", {s.sh(m[1], "q")}), .None => "none" }})'
        m = re.fullmatch(r'\((.*)\)', u)
        if m and '(' not in m[1]:
            z = [s.sh(x.strip(), f'{v}.{j}') for j, x in enumerate(re.split(r',(?![^<\[(]*[>\])])', m[1]))]
            while len(z) > 1: z[:2] = [f'j2({z[0]}, {z[1]})']
            return z[0]
        return f's_{u}({v})' if u in SHOW2 else '?'
SHOW = {'str': 'std.text.fmt_quoted(x).replace(" ", "\\\\s")', 'f64': 'if x.is_nan() { "nan" } else { "${x.to_bits()}" }', 'f32': 'if x.is_nan() { "nan" } else { "${x.to_bits()}" }'}
SHOW['f16'] = SHOW['f32'].replace('x.is_nan', 'x.to_f32().is_nan')
HEAD = 'namespace cf\n\n' + ''.join(f'fn s_{t}(x: {t}) -> str {{ {SHOW.get(t, chr(34) + "$x" + chr(34))} }}\n' for t in (SHOW2 if STD else dict.fromkeys(ALL))) + ''.join(f'fn a_{t}(x: [{t}]) -> str {{\n    let s = "["\n    for i in 0..x.len() {{ s.push(s_{t}(x[i])); s.push(",") }}\n    s\n}}\n' for t in SHOW2 if STD) + ('fn j2(a: str, b: str) -> str { "$a,$b" }\n' if STD else '') + '@inline(never)\nfn bb(b: bool) -> bool { u64.black_box(if b { 1u64 } else { 0u64 }) == 1u64 }\n'
def go(d, *a, t=120):
    try: p = subprocess.run([B, *a], cwd=d, capture_output=True, text=True, errors='replace', timeout=t, env=dict(os.environ, NO_COLOR='1', BLOOD_JOBS='3')); return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired: return 'HANG', '', ''
def one(i):
    s = seed * 1000 + i; g = G(random.Random(s)); d = f'{W}/tmp/cf{s}'; os.makedirs(d, exist_ok=True); open(d + '/package.blood', 'w').write('Package { name: "cf", entry: "cf.main" }\n'); E = {}; out = []; why = collections.Counter(); trap = {}; static = set()
    if STD:
        S = Std()
        for k in range(N): A = []; E[k] = ('str', S.ex(g, A), A)
    else:
     for k in range(N): t = g.r.choice(ALL); A = []; x = g.ex(t, g.r.choice([1, 1, 2, 3]), A); E[k] = (t, x, A)
    lit = lambda x, A: re.sub(r'@(\d+)@', lambda m: A[int(m[1])][1], x)
    def lines(k):
        t, x, A = E[k]; ps = ', '.join(('move ' if z[2:] and z[2] else '') + f'a{j}: {z[0]}' for j, z in enumerate(A)); bb = ', '.join(f'bb({z[1]})' if z[0] == 'bool' else f'{z[0]}.black_box({z[1]})' if z[0] in INT or z[0] in FL else z[1] for z in A)
        plant = ('true' if t == 'bool' else '1.5' if t in FL else '77') if PLANT and k == 7 else lit(x, A)   # self-test: one wrong constant
        return [f'const C{k}: {t} = {plant}', f'@inline(never) fn l{k}() -> {t} {{ {lit(x, A)} }}', f'@inline(never) fn r{k}({ps}) -> {t} {{ {re.sub(r"@([0-9]+)@", r"a@", x) if 0 else re.sub(r"@([0-9]+)@", lambda m: "a" + m[1], x)} }}', f'fn p{k}() -> str {{ "{k} ${{s_{t}(C{k})}} ${{s_{t}(l{k}())}} ${{s_{t}(r{k}({bb}))}}\\n" }}']
    def write():
        at = {}; L = HEAD.split('\n')[:-1]
        for k in E:
            for l in lines(k): L.append(l); at[len(L)] = k
        L += ['', 'pub fn main() needs { std.sys.Stdio } fails { std.sys.IoError } {'] + [f'    std.sys.Stdio.write_out(p{k}())?' for k in E] + ['}', '']; open(d + '/main.blood', 'w').write('\n'.join(L)); return at
    def prune(o, at):   # drop what the compiler refuses (type limits, or a const that overflows)
        bad = {at[int(n)]: m for m, n in re.findall(r'^(?:error: )?\[\w+\] (.*?) at main\.blood:(\d+):', o, re.M) if int(n) in at}
        for k, m in bad.items():   # refused because it "always" fails: then it must fail at run time too
            w = 'requires_violation' if 'contract_violation_static' in m else 'division_by_zero' if 'by zero' in m else 'integer_overflow' if 'overflow' in m else ''
            if w: trap[k] = (w, E[k]); static.add(k)
        for m, k in re.findall(r'invalid_const_expression: (.*?) \(cf:cf\.C(\d+)\)', o):
            if re.fullmatch(r'\w+', m): trap[int(k)] = (m, E[int(k)])
            bad[int(k)] = 'const stops: ' + m
        for k, m in bad.items(): why[(m if STD else re.sub(r'`[^`]*`', '`..`', m)).split(' (cf.')[0][:110]] += 1; del E[k]
        return bad
    for _ in range(12):
        at = write(); rc, o, er = go(d, 'check', '--all-errors')
        if rc == 0 or not prune(o + er, at): break
    if rc: return s, len(E), [('STILL REFUSED', '', (o + er)[:1500])], why
    for m in ['--dev', '--release']:
        for _ in range(25):
            at = write(); rc, o, er = go(d, 'run', *([m] if m == '--release' else []), 'cf.main'); R = {int(l.split()[0]): [x for x in l.split(' ') if x][1:] for l in o.split('\n') if l.strip()}   # only at plain spaces: a value can hold U+00A0
            if rc == 0 or not R and rc != 'HANG' and prune(o + er, at): 
                if rc == 0: break
                continue
            k = next((k for k in E if k not in R), None)
            if k is None: break
            c = er.strip().split('\n'); out.append((f'{m} fine as a const, traps at run time', lit(*E[k][1:]), (c[0] if c else str(rc))[:200])); del E[k]   # the first program that didn't print is the one that trapped
        for k, v in R.items():
            if k in E and len(set(v)) > 1: out.append((f'{m} {E[k][0]} const={v[0]} literal={v[1]} runtime={v[2]}', lit(*E[k][1:]), ''))
    if trap:   # a const that stops with an error must stop with the same error at run time
        n0 = len(E); E.clear(); E.update({k: v[1] for k, v in trap.items()}); write(); src = open(d + '/main.blood').read(); src = re.sub(r'^const C.*\n', '', src[:src.index('\npub fn main')], flags=re.M).replace(' ${s_', ' ${s_')
        src = re.sub(r'\$\{s_\w+\(C\d+\)\} ', '', src); T = ''.join(f'test "l{k}" {{ assert "${{l{k}()}}" != "?" }}\ntest "r{k}" {{ assert p{k}() != "?" }}\n' for k in E); T = re.sub(r'test "l(%s)" .*\n' % '|'.join(map(str, static or ['x'])), '', T); T = re.sub(r'test "l(\d+)"', r'test "lit\1"', T).replace('test "r', 'test "run')
        src = re.sub(r'@inline\(never\) fn l(%s)\(\).*\n' % '|'.join(map(str, static or ['x'])), '', src); src = re.sub(r'(fn p\d+\(\) -> str \{ "\d+) \$\{s_\w+\(l\d+\(\)\)\}', r'\1', src); open(d + '/main.blood', 'w').write(src + '\npub fn main() -> u8 { 0 }\n' + T)
        for m in [['--engine', 'vm'], ['--dev'], ['--release']]:
            rc, o, er = go(d, 'test', '--all-reaching', *m); o += er
            for w, k in re.findall(r'test "(lit|run)(\d+)"', T):
                g_ = re.search(r'^cf\.%s%s .*\n((?:  .*\n?)*)' % (w, k), o, re.M); c = re.search(r'(?:fail|gap) cases=\d+.*?: (.*)', g_[1]) if g_ else None; c = c[1] if c else 'refused' if re.search(r'^refused cf\.%s%s\b' % (w, k), o, re.M) else 'no error'
                why['trap checks'] += 1; why['  of those, refused by the compiler'] += int(k) in static
                if c == 'no error' and int(k) in static and re.search(r'[/%] 0[iu]\d+\b', lit(*trap[int(k)][1][1:])): why['a written / 0 in a part that does not run'] += 1; continue   # refused on purpose
                if trap[int(k)][0].replace('requires_violation', 'blame: caller') not in c and trap[int(k)][0] not in c: out.append((f'{m[-1]} {"compiler refuses it for" if int(k) in static else "const stops with"} {trap[int(k)][0]}, {"same literals" if w == "lit" else "run time"}: {c}', lit(*trap[int(k)][1][1:]), ''))
        return s, n0, out, why
    return s, len(E), out, why
if __name__ == '__main__':
    tot = 0; Y = collections.Counter(); seen = collections.Counter()
    with ThreadPoolExecutor(3) as ex:
        for s, n, out, why in ex.map(one, range(K)):
            tot += n; Y += why
            for a, x, e in sorted(out, key=lambda z: len(z[1])):
                c = re.sub(r'\d+', '#', a); seen[c] += 1
                if seen[c] <= 6: print(a, '|', x[:300], '|', e)
    print(f'{tot} expressions compared, {sum(seen.values())} differences'); print('refused:', Y.most_common(40 if STD else 7))
