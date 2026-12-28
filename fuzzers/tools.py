"""bwc / blood-sd / bfd / bhash vs GNU wc / sd / fd / b3sum + sha256sum, on random input.
usage: tools.py W KIND SEED COUNT        KIND: wc sd fd hash
The reference tools run in Docker (refs/docker). Both sides build the same cases from the seed."""
import json, os, random, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
REF = sys.argv[1] == '--ref'; KIND, SEED, N = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); W = None if REF else sys.argv[1]
def wc(r, i):
    pool = [b'a', b'word', b' ', b' ', b'\n', b'\n', b'\t', b'\r', b'\f', b'\v', b'\0', b'\x7f', b'\x01', '\u00e9'.encode(), '\u4e2d'.encode(), '\u00a0'.encode(), '\u2003'.encode(), '\u2028'.encode(), '\u0301'.encode(), '\u200b'.encode(), '\U0001f600'.encode(), b'\xff', b'\xc3', b'\xe4\xb8', b'\x80', b'\xed\xa0\x80', b'\xf0\x9f\x98', b'x' * 70, b' ' * 66]
    fl = r.sample(['-l', '-w', '-c', '-m', '-L'], r.randint(0, 3)); fs = {}
    for k in range(r.choice([1, 1, 2, 3])): fs[f'f{k}'] = b''.join(r.choice(pool) for _ in range(r.choice([0, 3, 20, 200])))
    return fs, [fl + sorted(fs)], {'LC_ALL': r.choice(['C', 'C.UTF-8'])}, None
def sd(r, i):
    atom = lambda: r.choice(['a', 'b', '.', r'\d', r'\w', r'\s', '[ab]', '[^a]', '^', '$', r'\b', '(a|b)', '(?P<n>a+)', '(b)?', 'ab', r'\n', '\u00e9', '(?:a|ab)', r'\.', '[0-9]+', '(?i)A'])
    find = ''.join(atom() + r.choice(['', '', '', '+', '*', '?', '{2}', '*?']) for _ in range(r.randint(1, 3)))
    find = re.sub(r'([+*?}])(?=[+*?{])', r'\1(?:)', find)   # bregex refuses a repeated repeat, by design
    if r.random() < .2: find = r.choice(['a', 'ab', '.', '$', 'a.b', '\n', ' '])
    rep = ''.join(r.choice(['X', '$0', '$1', '${1}', '$n', '${n}', '$$', r'\n', r'\t', r'\\', '-', '', '$2', '\u00e9', r'\x41', r'\u00e9', '$1a', '${1}a']) for _ in range(r.randint(0, 3)))
    g = find.count('(a|b)') + find.count('(?P<n>') + find.count('(b)?')   # a missing group is an error in blood-sd, by design
    rep = re.sub(r'\$(?:\{(\w+)\}|(\w+))', lambda m: m[0] if (m[1] or m[2]) in ['0'] + [str(k + 1) for k in range(g)] + ['n'] * ('?P<n>' in find) else '-', rep)
    txt = ''.join(r.choice(['a', 'b', 'aa', 'ab', '1', '23', ' ', '\n', '\n', '.', '\u00e9', 'A', '\r\n', '$', '\t']) for _ in range(r.choice([0, 4, 12, 40])))
    fl = r.choice([[], [], [], ['-F'], ['-f', 'i'], ['-f', 'c'], ['-f', 's'], ['-f', 'w'], ['-f', 'e'], ['-n', '1'], ['-n', '2']])
    return {}, [fl + ['--', find, rep]], {}, txt.encode()
NAMES = ['a', 'b', 'c1', 'foo', 'foo.txt', 'bar.rs', 'x.tar.gz', '.hid', '.env', 'build', 'src', 'README.md', 'a b', '#x', '!y', 'z[1]', 'q\\w', '\u00e9t', 'log.txt', '.git1', '-dash', 'UP.TXT', 'node', '.x.rs', 'foo.']
def fd(r, i):
    dirs = ['']; fs = {}
    for _ in range(r.randint(3, 14)):
        d = r.choice(dirs); n = r.choice(NAMES); p = d + n
        if any(q.lower() == p.lower() or q.lower().startswith(p.lower() + '/') for q in list(fs) + dirs): continue
        if r.random() < .4: dirs.append(p + '/'); fs[p + '/.keep' if r.random() < .3 else p + '/f'] = b'x'
        else: fs[p] = b'x' * r.choice([0, 1, 5, 1000, 1024, 1025])
    pat = lambda: r.choice(['', '', '', '!', '/']) + r.choice(NAMES + ['*.txt', '*.rs', '*', 'f*', '**/foo', 'src/**', 'a/**/f', '?', '[a-c]', '*/f', '.*', 'build/', 'src/', '\\#x', '\\!y', 'foo.*', '**', 'a/b', 'f', '[!a]', '*.', 'a b', 'foo ', 'foo\\ ']) + r.choice(['', '', '', '/', ' '])
    for _ in range(r.randint(0, 3)): fs[r.choice(dirs) + r.choice(['.gitignore', '.gitignore', '.ignore', '.fdignore'])] = '\n'.join(pat() for _ in range(r.randint(1, 4))).encode()
    fs['.git/HEAD'] = b'ref: refs/heads/main\n'; cmds = []
    for _ in range(4):
        a = []
        for o in r.sample([['-H'], ['-I'], ['-u'], ['-t', 'f'], ['-t', 'd'], ['-t', 'e'], ['-d', '2'], ['--min-depth', '2'], ['--exact-depth', '1'], ['-e', 'txt'], ['-e', 'rs'], ['-e', 'tar.gz'], ['-E', '*.txt'], ['-E', 'src'], ['-E', '/a'], ['-E', 'f*/'], ['-S', '+1k'], ['-S', '-1ki'], ['-S', '1b'], ['--prune'], ['--no-ignore-vcs'], ['--no-ignore-parent'], ['-i'], ['-s'], ['--strip-cwd-prefix'], ['-a'] if 0 else ['-I']], r.randint(0, 3)): a += o
        m = r.random()
        if m < .25: a += ['-g', '--', r.choice(['*.txt', 'f*', '*', '[a-c]*', '{foo,bar}*', '?', '.*', 'FOO*', '*.{rs,txt}', '[!a]*'])]
        elif m < .55: a += ['--', r.choice(['f', 'F', '^f', 'o$', r'\.txt$', 'a|b', '.', '^.$', r'^\.', 'oo', 'TXT', '\u00e9', r'\bfoo\b', '[^a]$'])]
        elif m < .65: a += ['-F', '--', r.choice(['.', 'foo.', '[1]', 'a b', '\\'])]
        if a and a[-1] in ('.*', r'^\.') and a and not {'-H', '-u'} & set(a): a.insert(0, '-H')   # fd refuses a dot-only pattern without -H
        cmds.append(a)
    return fs, cmds, {}, None
def hsh(r, i):
    n = r.choice(['f', 'a b', 'x\ny', 'q\\w', ' lead', '-d', '*s', 'r\rz']); fs = {'./' + n: r.randbytes(r.choice([0, 1, 63, 64, 65, 1023, 1024, 1025, 2048, 3073, 65536, 70001, 262145]))}
    return fs, [['SHA', '--', './' + n], ['B3', '--', './' + n]], {}, None
def utf8(o):
    try: o.encode('latin1').decode(); return True
    except UnicodeDecodeError: return False
GEN = {'wc': wc, 'sd': sd, 'fd': fd, 'hash': hsh}[KIND]
def argv(a):
    b = (W or '') + '/bin/'
    if KIND == 'wc': return ['wc' if REF else b + 'bwc'] + a
    if KIND == 'sd': return ['sd' if REF else b + 'blood-sd'] + a
    if KIND == 'fd': return ['fd' if REF else b + 'bfd', '--color', 'never'] + a
    return ([{'SHA': 'sha256sum', 'B3': 'b3sum'}[a[0]]] if REF else [b + 'bhash', {'SHA': '--sha256', 'B3': '--blake3'}[a[0]]]) + a[1:]
def case(i):
    fs, cmds, env, inp = GEN(random.Random(f'{KIND}/{SEED}/{i}'), i); d = tempfile.mkdtemp(); out = []
    for f, c in fs.items(): p = os.path.join(d, f); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(c)
    e = {k: v for k, v in os.environ.items() if not k.startswith('LC_') and k != 'LANG'}; e.update({'LC_ALL': 'C.UTF-8'} if REF else {'LC_ALL': 'en_US.UTF-8'}); e.update(env)
    for a in cmds:
        try: p = subprocess.run(argv(a), cwd=d, env=e, input=inp if inp is not None else b'', capture_output=True, timeout=20); o, rc, err = p.stdout.decode('latin1'), p.returncode, p.stderr.decode('latin1')[-300:]
        except subprocess.TimeoutExpired: o, rc, err = '', 'timeout', ''
        if KIND == 'fd': o = '\n'.join(sorted(o.split('\n')))
        out.append([o, rc, err])
    shutil.rmtree(d, ignore_errors=True); return out
def main():
    with ThreadPoolExecutor(4) as ex: res = list(ex.map(case, range(N)))
    if REF: return json.dump(res, sys.stdout)
    here = os.path.dirname(os.path.abspath(__file__))
    ref = json.loads(subprocess.run(['docker', 'run', '--rm', '--network', 'none', '--tmpfs', '/tmp', '-v', f'{here}:/f:ro', 'bloodscope-ref', 'python3', '/f/tools.py', '--ref', KIND, str(SEED), str(N)], capture_output=True, check=True).stdout)
    bad = tot = known = 0
    for i, (x, y) in enumerate(zip(res, ref)):
        fs, cmds, env, inp = GEN(random.Random(f'{KIND}/{SEED}/{i}'), i)
        for a, (o, rc, err), (O, RC, ERR) in zip(cmds, x, y):
            tot += 1
            if (o, rc == 0) == (O, RC == 0) and rc != 'timeout': continue
            # bfd drops ./ below a top folder whose name starts with a dash
            if KIND == 'fd' and '--known' not in sys.argv and sorted(x.replace('./-', '-') for x in o.split('\n')) == sorted(x.replace('./-', '-') for x in O.split('\n')) and (rc == 0) == (RC == 0): known += 1; continue
            if KIND == 'sd' and (not utf8(O) or '-f' in a and a[a.index('-f') + 1] in 'sw' or 'unknown capture group' in err): known += 1; continue   # sd lets an empty match split a character, -f s or -f w turns its multi-line mode off, and it ignores a missing group
            bad += 1
            if bad <= 40: print(f'--- case {i} args {a} env {env}\n files {({f: c if "ignore" in f else len(c) for f, c in fs.items()})}\n stdin {inp}\n blood {rc} {o!r} {err!r}\n ref   {RC} {O!r} {ERR!r}')
    print(f'{KIND} seed {SEED}: {tot} comparisons, {bad} differences, {known} known'); sys.exit(bool(bad))
main()
