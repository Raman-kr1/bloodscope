import sys, random, subprocess, struct, json, posixpath, datetime, re, math
from fractions import Fraction
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP, getcontext
getcontext().prec = 1200
group, seed, binp = sys.argv[1], int(sys.argv[2]), sys.argv[3]
R = random.Random(seed); cases = []
h = lambda s: (s if isinstance(s, bytes) else s.encode()).hex()
def add(op, exp, a='', b='', c='', note=''): cases.append((op, str(a), str(b), str(c), exp, note))
bits = lambda f: struct.unpack('<Q', struct.pack('<d', f))[0]
unb = lambda b: struct.unpack('<d', struct.pack('<Q', b))[0]
def lst(v): return f"{len(v)}:" + ",".join(h(x) for x in v)
def rs(alpha, n): return ''.join(R.choice(alpha) for _ in range(R.randint(0, n)))
def rf():
    k = R.randrange(4)
    if k == 0:
        while True:
            b = R.getrandbits(64)
            if (b >> 52) & 0x7ff != 0x7ff: return b
    if k == 1: return bits(R.randint(-10**R.randint(1, 18), 10**R.randint(1, 18)) / 2**R.randint(0, 12))
    if k == 2: return bits(round(R.uniform(-1000, 1000), R.randint(0, 6)))
    return bits(R.choice([-1, 1]) * R.random() * 10.0**R.randint(-320, 300))
if group == 'float':
    for _ in range(40000):
        b = rf(); f = unb(b); add('sf', ('f', b), b)
        d = R.randint(0, 18); D = Decimal(f); q = Decimal(1).scaleb(-d)
        add('fe', '%.*f' % (d, f), b, d)
        e = format(abs(D).quantize(q, rounding=ROUND_HALF_UP), 'f'); add('fa', ('-' if b >> 63 else '') + e, b, d)
    for _ in range(40000):
        k = R.randrange(3)
        if k == 0: s = repr(unb(rf()))
        elif k == 1: s = rs('0123456789', 25) + R.choice(['', '.']) + rs('0123456789', 25) + R.choice(['', '', 'e%d' % R.randint(-340, 320), 'E+%d' % R.randint(0, 30)])
        else: s = rs('0123456789.eE+-', 12)
        if re.fullmatch(r'[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?', s): add('pf', str(bits(float(s))), h(s), note=s)
        else: add('pf', 'ERR', h(s), note=s)
if group == 'text':
    for _ in range(25000):
        al = R.choice(['ab', 'abc ', 'aé日😀 ', 'a\r\n', 'ab\t\n \r'])
        s = rs(al, R.choice([6, 30, 200])); n = rs(al, R.choice([1, 2, 4, 9])); t = rs(al, 5); B = s.encode(); N = n.encode()
        add('split', lst(s.split(n) if n else [s]), h(s), h(n))
        add('repl', h(s.replace(n, t) if n else s), h(s), h(n), h(t))
        i = B.find(N); add('find', str(i) if i >= 0 else 'NF', h(s), h(n))
        i = B.rfind(N); add('rfind', str(i) if i >= 0 else 'NF', h(s), h(n))
        add('count', str(s.count(n) if n else 0), h(s), h(n))
        L = s.split('\n'); L = L[:-1] if L[-1] == '' else L
        add('lines', lst([x[:-1] if x.endswith('\r') else x for x in L]), h(s))
        add('words', lst([x for x in re.split('[ \t\n\r\f]+', s) if x]), h(s))
        add('trim', h(s.strip(' \t\n\r\f')), h(s))
        raw = bytes(R.choice([R.randrange(256), 0xe2, 0x82, 0xf0, 0x9f, 0xed, 0xa0, 65]) for _ in range(R.randint(0, 40)))
        add('lossy', h(raw.decode('utf-8', 'replace')), raw.hex())
    for _ in range(6000):
        x, y = rs('abc', 9), rs('abc', 9); cap = R.randint(0, 9)
        D = [[0] * (len(y) + 1) for _ in range(len(x) + 1)]
        for i in range(len(x) + 1):
            for j in range(len(y) + 1):
                if not i or not j: D[i][j] = i + j; continue
                D[i][j] = min(D[i-1][j] + 1, D[i][j-1] + 1, D[i-1][j-1] + (x[i-1] != y[j-1]))
                if i > 1 and j > 1 and x[i-1] == y[j-2] and x[i-2] == y[j-1]: D[i][j] = min(D[i][j], D[i-2][j-2] + 1)
        v = D[-1][-1]; add('dl', str(v) if v <= cap else 'none', h(x), h(y), cap)
if group == 'path':
    def norm(p):
        r = posixpath.normpath(p); return r[1:] if r.startswith('//') else r
    for _ in range(120000):
        p = R.choice(['', '/']) + '/'.join(R.choice(['a', 'bb', '.', '..', '', '...', '.x', 'longer-component-name']) for _ in range(R.randint(0, R.choice([4, 9, 45]))))
        q = R.choice(['', '/']) + '/'.join(R.choice(['a', 'bb', '.', '..', '']) for _ in range(R.randint(0, 6)))
        add('norm', h(norm(p)), h(p), note=p)
        if p[:1] == '/' and q[:1] == '/': add('rel', h(posixpath.relpath(norm(p), norm(q))), h(q), h(p), note=(q, p))
        elif p[:1] != '/' and q[:1] != '/':
            a, b = norm(q).split('/'), norm(p).split('/'); u = lambda z: sum(1 for t in z if t == '..')
            if u(a) <= u(b): add('rel', h(posixpath.relpath('/r/s/t/u/v/w/x/y/z/' * 9 + norm(p), '/r/s/t/u/v/w/x/y/z/' * 9 + norm(q))), h(q), h(p), note=(q, p))
if group == 'time':
    W = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']; E = datetime.date(1970, 1, 1); import calendar
    for _ in range(80000):
        n = R.randint(-719162, 2932896); d = E + datetime.timedelta(n); m = R.randint(-3000, 3000); t = d.year * 12 + d.month - 1 + m; y, mo = divmod(t, 12)
        if 1 <= y <= 9999:
            dd = min(d.day, calendar.monthrange(y, mo + 1)[1]); add('civ', f"{d.isoformat()} {W[d.weekday()]} {n} {y:04d}-{mo+1:02d}-{dd:02d}", n, m)
        ns = R.choice([R.randint(-2**63, 2**63 - 1), R.randint(-10**10, 10**10), R.randint(-9 * 10**9, 9 * 10**9) * 10**9]); s, fr = divmod(ns, 10**9)
        b = (datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=s)).isoformat(); z = b + (('.%09d' % fr).rstrip('0') if fr else '') + 'Z'
        add('rfcf', z, ns); add('rfc', str(ns), h(z), note=z)
        o = R.randint(-1439, 1439); b2 = datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=s + o * 60)
        z = b2.isoformat() + (('.%09d' % fr) if fr else '') + ('-' if o < 0 else '+') + '%02d:%02d' % divmod(abs(o), 60); add('rfc', str(ns), h(z), note=z)
if group == 'big':
    def rb():
        n = R.choice([1, 8, 63, 64, 65, 128, 200, 700, 2500]); k = R.randrange(4)
        v = R.getrandbits(n) if k < 2 else (1 << n) - R.randint(0, 2) if k == 2 else sum(R.choice([0, 2**64 - 1, 1, 2**63]) << (64 * i) for i in range(n // 64 + 1))
        return v * R.choice([1, -1])
    for _ in range(12000):
        x, y = rb(), rb(); add('badd', str(x + y), x, y); add('bsub', str(x - y), x, y); add('bmul', str(x * y), x, y)
        if y: q = abs(x) // abs(y) * (1 if (x < 0) == (y < 0) else -1); add('bdiv', f"{q} {x - q * y}", x, y)
        else: add('bdiv', 'DZ', x, y)
        add('bbit', f"{x & y} {x | y} {x ^ y}", x, y); n = R.choice([0, 1, 63, 64, 65, R.randint(0, 3000)])
        try: f = bits(float(x))
        except OverflowError: f = bits(math.inf if x > 0 else -math.inf)
        add('bsh', f"{x << n} {x >> n} {f}", x, n)
        a = R.randint(-2**63, 2**63 - 1) >> R.randint(0, 62); b = (R.randint(-2**63, 2**63 - 1) >> R.randint(0, 62)) or 3
        if not (a == -2**63 and b == -1): q = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1); add('idiv', f"{q} {a - q * b} {a // b}", a, b)
if group == 'json':
    def rj(d):
        k = R.randrange(9 if d else 6)
        if k == 0: return R.choice(['null', 'true', 'false'])
        if k == 1: return R.choice(['0', '-0', '1.5', '1e5', '-2E-3', '12345678901234567890', '1.0'])
        if k < 5: return '"' + ''.join(R.choice(['a', 'é', '\\n', '\\"', '\\u00e9', '\\ud83d\\ude00', '\\/', '😀', '\\\\', '\\u0001']) for _ in range(R.randint(0, 6))) + '"'
        sp = lambda: R.choice(['', '', ' ', '\n\t'])
        if k in (5, 6): return '[' + sp() + (sp() + ',' + sp()).join(rj(d - 1 if d else 0) if d else '1' for _ in range(R.randint(0, 3))) + sp() + ']'
        return '{' + sp() + (sp() + ',' + sp()).join('"k%d"' % i + sp() + ':' + sp() + rj(d - 1) for i in range(R.randint(0, 3))) + sp() + '}'
    def bad(_): raise ValueError
    for _ in range(80000):
        s = rj(4)
        if R.random() < .5 and s:
            i = R.randrange(len(s)); s = s[:i] + R.choice(['', ',', '}', ']', '0', '"', '\\', '.', 'e', '-', '\x01', 'u']) + s[i + R.randint(0, 1):]
        try: v = json.loads(s, parse_constant=bad); add('json', ('j', s, v), h(s), note=s)
        except ValueError: add('json', 'BAD', h(s), note=s)
if group == 'case':
    import unicodedata
    cps = [c for c in range(1, 0x110000) if not 0xd800 <= c < 0xe000 and unicodedata.category(chr(c)) != 'Cn']
    for c in cps:
        if len(chr(c).lower()) == 1: add('lower', h(chr(c).lower()), h(chr(c)), note='U+%04X' % c)
        if len(chr(c).upper()) == 1: add('upper', h(chr(c).upper()), h(chr(c)), note='U+%04X' % c)
if len(sys.argv) > 4:
    for i in range(0, len(cases), len(cases) // 5):
        c = cases[i]; cases[i] = c[:4] + ('PLANTED', c[5])
inp = '\n'.join('|'.join(c[:4]) for c in cases) + '\n'
p = subprocess.run([binp], input=inp.encode(), capture_output=True, timeout=100)
out = p.stdout.decode().split('\n')[:-1]
print(group, 'cases', len(cases), 'exit', p.returncode, 'outputs', len(out), p.stderr.decode()[:500])
bad = {}
for c, o in zip(cases, out):
    e = c[4]
    if isinstance(e, tuple) and e[0] == 'f':
        f = unb(e[1]); dig = lambda t: Decimal(t).as_tuple().digits; strip = lambda t: ''.join(map(str, dig(t))).strip('0')
        ok = bits(float(o)) == e[1] and strip(o) == strip(repr(f)); e = repr(f)
    elif isinstance(e, tuple):
        try: ok = o != 'BAD' and json.loads(bytes.fromhex(o)) == e[2]
        except ValueError: ok = False
        e = 'accept'
    else: ok = o == e
    if not ok: bad.setdefault((c[0], o if o in ('ERR', 'OVF', 'NF', 'BAD', 'DZ', 'NOOP') else ''), []).append((c, o, e))
for k, v in bad.items():
    print('MISMATCH', k, len(v))
    for c, o, e in sorted(v, key=lambda t: len(t[0][1]) + len(t[0][2]))[:4]: print('   in', c[1:4] if not c[5] else repr(c[5])[:200], '\n     got', o[:200], '\n     exp', str(e)[:200])
