"""bcsv vs Python's csv, and bcsv vs itself: with and without an index, 1 job vs several, file vs stdin.
usage: csvtool.py W SEED SECONDS"""
import csv, io, json, math, os, random, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
W, SEED, SECS = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]); B = W + '/bin/bcsv'
def run(a, d, inp=None):
    p = subprocess.run([B, *a], cwd=d, input=inp, capture_output=True, timeout=30, stdin=None if inp is not None else subprocess.DEVNULL); return p.returncode, p.stdout, p.stderr[-200:]
def cell(r):
    k = r.random()
    if k < .45: return r.choice(['0', '1', '-1', '2.5', '1e3', '-0', '10', '007', '9007199254740993', '18446744073709551615', '1e-7', '.5', '5.', '+3', 'nan', 'inf', ' 4', '0x10', '1_0', '-9223372036854775808', '3.0', '1E2'])
    if k < .8: return r.choice(['a', 'bc', '', '', 'A b', '\u00e9', '\u4e2d', 'x,y', 'q"q', 'l\nm', '"', '\t', '\r\n', ',', '#c', '\\', '\\n', '\x01', '\u2028', ' ', "'"])
    return ''.join(r.choice('ab01 ,"\n') for _ in range(r.randint(0, 6)))
def doc(r, delim, big):
    w = r.randint(1, 5); names = [r.choice(['id', 'n', 'a', 'b c', 'x,y', 'q"', '\u00e9', 'long name', 'v1', '#h', 'l\nm']) + str(i) for i in range(w)]
    n = r.choice([0, 1, 2, 5, 12]) if not big else r.choice([300, 3000, 40000]); base = [[cell(r) for _ in range(w)] for _ in range(min(n, 60))]
    rows = [names] + ([r.choice(base) for _ in range(n)] if big else base); o = io.StringIO(); c = csv.writer(o, delimiter=delim, lineterminator=r.choice(['\n', '\r\n']), quoting=r.choice([csv.QUOTE_MINIMAL, csv.QUOTE_ALL])); c.writerows(rows); t = o.getvalue()
    if r.random() < .3: t = t.rstrip('\r\n') if not t.endswith('"\n') or 1 else t
    return rows, t
def num(s):
    try: v = float(s) if s and s.strip() == s and '_' not in s and s.lower().lstrip('+-') not in ('nan', 'inf', 'infinity') else None
    except ValueError: v = None
    return v
def case(i):
    r = random.Random(f'csv/{SEED}/{i}'); big = r.random() < .12; delim = r.choice([',', ',', '\t', ';']); rows, t = doc(r, delim, big); raw = t.encode(); bad = []; d = tempfile.mkdtemp()
    if r.random() < .25: b = bytearray(raw); [b.__setitem__(r.randrange(len(b)), r.choice(b'",\na')) for _ in range(r.randint(1, 3)) if b]; raw = bytes(b); valid = False   # damaged input: only compare bcsv with itself
    else: valid = True
    open(d + '/f.csv', 'wb').write(raw); D = ['-d', delim] if delim != ',' else []; w = len(rows[0]); say = lambda what, *x: bad.append((what, delim, raw[:300], *[str(y)[:400] for y in x]))
    rows = list(csv.reader(io.StringIO(t, newline=''), delimiter=delim)) if valid else rows
    if valid and any(len(x) == 0 for x in rows): valid = False   # an empty line: a skipped row or an empty field
    if valid:
        rc, o, e = run([*D, 'dump', 'f.csv'], d); got = [json.loads(l) for l in o.decode().split('\n') if l] if rc == 0 else None
        if got is not None and len(got) == 1 and got[0] and isinstance(got[0][0], list): got = got[0]
        if got != rows and got != rows[1:]: say('dump', rc, got, rows, e)
        rc, o, e = run([*D, 'to-tsv', 'f.csv'], d)
        if rc or list(csv.reader(io.StringIO(o.decode(), newline=''), delimiter='\t')) != rows: say('to-tsv', rc, o, e)
        rc, o, e = run([*D, 'to-json', 'f.csv'], d)
        try: g = [json.loads(l) for l in o.decode().split('\n') if l.strip()]; g = g[0] if len(g) == 1 and isinstance(g[0], list) else g
        except ValueError as x: g = x
        if len(set(rows[0])) == w and (rc or g != [dict(zip(rows[0], x)) for x in rows[1:]]): say('to-json', rc, o, e)
        cols = [r.randint(1, w) for _ in range(r.randint(1, 4))]; rc, o, e = run([*D, 'select', ','.join(map(str, cols)), 'f.csv'], d)
        if rc or list(csv.reader(io.StringIO(o.decode(), newline=''), delimiter=delim)) != [[x[c - 1] for c in cols] for x in rows]: say(f'select {cols}', rc, o, e)
        c = r.randint(1, w); v = r.choice([cell(r)] + [x[c - 1] for x in rows[1:6]]); op = r.choice(['==', '!=', 'contains'])
        rc, o, e = run([*D, 'filter', str(c), op, '--', v, 'f.csv'], d) if v.startswith('-') else run([*D, 'filter', str(c), op, v, 'f.csv'], d)
        exp = [rows[0]] + [x for x in rows[1:] if (v in x[c - 1] if op == 'contains' else (x[c - 1] == v) == (op == '=='))]; g = list(csv.reader(io.StringIO(o.decode(), newline=''), delimiter=delim))
        if rc or g != exp:
            if not (op != 'contains' and num(v) is not None): say(f'filter {c} {op} {v!r}', rc, o, e)   # numbers compare as numbers
        rc, o, e = run([*D, 'stats', str(c), 'f.csv'], d); xs = [num(x[c - 1]) for x in rows[1:]]
    c = r.randint(1, w); s, l = r.choice([0, 1, 5, 255, 256, 257, 299, 5000]), r.choice([0, 1, 3, 256, 1000])
    cmds = [['count'], ['stats', str(c)], ['slice', '--start', str(s), '--len', str(l)], ['slice', '--start', str(s)], ['--strict', 'count'], ['--jobs', '1', 'count']]; plain = [run([*D, *a, 'f.csv'], d) for a in cmds]
    for a, p in zip(cmds, plain):
        q = run([*D, *a, '-'], d, raw)
        if q[:2] != p[:2]: say('stdin differs ' + ' '.join(a), p, q)
        if a[0] in ('count', 'stats'):
            for j in '2', '8':
                q = run([*D, '--jobs', j, *a, 'f.csv'], d)
                if not same(a, p, q): say(f'--jobs {j} differs ' + ' '.join(a), p, q)
    st = r.choice(['1', '2', '7', '256']); ix = run([*D, 'index', '--stride', st, *r.choice([[], ['--jobs', '4']]), 'f.csv'], d)
    if (ix[0] == 0) != (plain[0][0] == 0): say('index exit differs from count', ix, plain[0])
    for a, p in zip(cmds, plain):
        for j in [[], ['--jobs', '4']] if a[0] in ('count', 'stats') else [[]]:
            q = run([*D, *j, *a, 'f.csv'], d)
            if not same(a, p, q): say(f'with index stride {st} {j} ' + ' '.join(a), p, q)
    shutil.rmtree(d, ignore_errors=True); return bad
def same(a, p, q):   # stats adds in another order with --jobs or an index, so its last digits may change
    if a[0] != 'stats' or p[0] or q[0]: return p[:2] == q[:2]
    x, y = (o[1].decode().replace('\n', ',').split(',') for o in (p, q)); return len(x) == len(y) and all(s == t or None not in (num(s), num(t)) and abs(num(s) - num(t)) <= 1e-9 * max(abs(num(s)), abs(num(t))) for s, t in zip(x, y))
end = time.time() + SECS; i = n = 0; seen = {}
with ThreadPoolExecutor(4) as ex:
    while time.time() < end:
        for b in ex.map(case, range(i, i + 64)):
            for x in b: n += 1; seen.setdefault(x[0].split(' [')[0][:28], []).append(x)
        i += 64
for k, v in seen.items(): print(f'=== {k}: {len(v)}'); [print('  ', *x, sep='\n     ') for x in sorted(v, key=lambda x: len(x[2]))[:2]]
print(f'csvtool seed {SEED}: {i} files, {n} differences'); sys.exit(bool(n))
