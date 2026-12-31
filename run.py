#!/usr/bin/env python3
"""Blood bug hunting, one command.
  ./run.py                 list the tests
  ./run.py setup [PROG..]  build the Blood programs and reference tools the tests need (or only these programs)
  ./run.py cases           is each reported bug still there?
  ./run.py NAME... [-s N]  run tests with seed N (default: a new one each time); 'all' runs everything
  ./run.py --check         check that logs are read correctly
Logs go to out/, and one line per test to out/results.tsv. BLOODBIN=/path/to/blood picks another compiler. Work files live in ~/.cache/bloodscope (or $BLOODSCOPE_WORK).
"""
import hashlib, io, os, re, shutil, subprocess, sys, tarfile, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); W = os.environ.get('BLOODSCOPE_WORK', os.path.expanduser('~/.cache/bloodscope')); B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood')); b = W + '/bin/'
JQ = W + '/jqref/jq-' + ('macos-arm64' if sys.platform == 'darwin' else 'linux-amd64')
os.environ['BLOOD_CACHE_DIR'] = W + '/cache'   # keep about 140 MB per test project out of Blood's normal cache
# name: (what must hold, script arguments). {s} is the seed, W the work folder.
TESTS = {
 'incremental': ('cached build == clean build, after random edits', ['incremental.py', W, '{s}', '55']),
 'incremental-self': ('the test above notices a stale cache (must report differences)', ['incremental.py', W, '{s}', '300', '--selftest']),
 'incremental-rough': ('the same, after killed and overlapping commands', ['incremental.py', W, '{s}', '55', '--rough']),
 'external': ('cached build == clean build, after C, library and package changes', ['external.py', W]),
 'engines': ('vm == native dev == native release == Python, on random programs', ['engines.py', W, '{s}', '90']),
 'lintfix': ('lint --fix never changes a result (finds #7931)', ['lintfix.py', W, 'lint_tests.txt']),
 'lintfuzz': ('lint --fix never changes a result, on random programs', ['lintfuzz.py', W, '{s}', '60', '9']),
 'lintmut-clone': ('lint --fix never changes a result when the original is modified (x.clone())', ['lintmut.py', W, 'clone']),
 'lintmut-arena': ('lint --fix never changes a result when the original is modified (provide Arena, finds a bug)', ['lintmut.py', W, 'arena']),
 'lintmut-get': ('lint --fix never changes a result when the original is modified (get_cloned)', ['lintmut.py', W, 'get']),
 'const-math': ('a const == the same calculation at run time, on random arithmetic', ['constfuzz.py', W, '{s}', '400', '12']),
 'const-std': ('a const == the same call at run time, on every std function that can be called', ['constfuzz.py', W, '{s}', '150', '6', '--std']),
 'const-data': ('a const == the same value at run time == Python, on lists, structs, enums and maps', ['constdata.py', W, '{s}', '60', '9']),
 'const-self': ('const-math notices a wrong constant (must report differences)', ['constfuzz.py', W, '{s}', '40', '2', '--selftest']),
 'prove': ('a value accepted for `type R = u8 where ..` never breaks the rule; indexes and matches too', ['provefuzz.py', W, '{s}', '500', '3']),
 'prove-self': ('the test above notices a broken rule (must report problems)', ['provefuzz.py', W, '{s}', '60', '1', '--selftest']),
 'refine': ('invalid refinement types are refused', ['refrun.py', W, 'ref_bad.txt']),
 'language': ('examples from the language reference pass on all three engines', ['vt.py', W, 'lang_tests.txt']),
 'std-json': ('std vs Python', ['drive.py', 'json', '{s}', b + 'stddiff']), 'std-text': ('std vs Python', ['drive.py', 'text', '{s}', b + 'stddiff']), 'std-float': ('std vs Python', ['drive.py', 'float', '{s}', b + 'stddiff']),
 'std-time': ('std vs Python', ['drive.py', 'time', '{s}', b + 'stddiff']), 'std-path': ('std vs Python', ['drive.py', 'path', '{s}', b + 'stddiff']), 'std-big': ('std vs Python', ['drive.py', 'big', '{s}', b + 'stddiff']),
 'decimal': ('pkg/decimal vs Python', ['dec.py', W, '{s}', '120000']), 'zones': ('pkg/time vs Python zoneinfo', ['pk_tz.py', W, '{s}', '40000']),
 'regex': ('pkg/regex vs Go', ['pk.py', W, 're', '{s}', '20000']), 'yaml': ('pkg/yaml vs npm yaml', ['pk.py', W, 'yaml', '{s}', '8000']), 'toml': ('pkg/toml vs smol-toml', ['pk.py', W, 'toml', '{s}', '8000']),
 'cron': ('pkg/schedule vs cron-parser', ['pk.py', W, 'cron', '{s}', '3000']), 'semver': ('pkg/semver vs npm semver', ['pk.py', W, 'semver', '{s}', '20000']), 'csv': ('pkg/csv vs Python', ['pk.py', W, 'csv', '{s}', '20000']),
 'bitmap': ('pkg bitmap vs Python', ['newf.py', W, 'b', '{s}', '2000']), 'rational': ('pkg rational vs Python', ['newf.py', W, 'r', '{s}', '20000']), 'gzip': ('streaming gzip vs Python', ['newf.py', W, 'g', '{s}', '500']),
 'url': ('URL parser vs Node', ['urlfuzz.py', W, '{s}', '50000']), 'lua': ('Lua vs Lua 5.1', ['luafuzz.py', W, 'prog', '{s}', '2000']), 'markdown': ('bmd vs commonmark.js', ['md.py', W, '{s}', '28']),
 'sql': ('bsqlite vs SQLite, queries', ['sqlfuzz3.py', '{s}', '35', b + 'bsqlite', 'expr', W + '/sqlite355']), 'sql-write': ('bsqlite vs SQLite, writes', ['dml.py', W, '{s}', '45']),
 'jq': ('bjq vs jq', ['jqfuzz.py', '{s}', '40', b + 'bjq', JQ]), 'awk': ('bawk vs awk (the BSD one)', ['awksort.py', 'awk', '{s}', '30', b + 'bawk2']), 'sort': ('bsort vs sort (it follows GNU, so Linux only)', ['awksort.py', 'sort', '{s}', '30', b + 'bsort']),
 'sed': ('bsed vs sed (it follows GNU, so Linux only)', ['sedfuzz.py', W, '{s}', '45']), 'diff': ('bdiff output rebuilds the file', ['diffuzz.py', W, '{s}', '45']), 'grep': ('bgrep vs ripgrep', ['rgf.py', W, '{s}', '35']), 'toml-edit': ('btoml edits keep the rest', ['tomledit.py', W, '{s}', '40']),
 'caps': ('a downloaded package reaches only what its permissions allow, vs a Python model', ['caps.py', W, '{s}', '16']),
 'caps-self': ('the test above notices a package with too much permission (must report differences)', ['caps.py', W, '{s}', '1', '--selftest']),
 'provide': ('provide order, wrappers and cleanup vs a Python model', ['provide.py', W, '{s}', '55']), 'bcsv': ('bcsv vs Python, and with --jobs or an index', ['csvtool.py', W, '{s}', '40']),
 'wc': ('bwc vs GNU wc, in Docker', ['tools.py', W, 'wc', '{s}', '1500']), 'sd': ('blood-sd vs sd, in Docker', ['tools.py', W, 'sd', '{s}', '4000']), 'fd': ('bfd vs fd, in Docker', ['tools.py', W, 'fd', '{s}', '1500']), 'hash': ('bhash vs sha256sum and b3sum, in Docker', ['tools.py', W, 'hash', '{s}', '300']),
}
# Tests with differences that are already explained: (most differences to expect, why). GitHub opens an issue only above that number.
# ponytail: a new bug can hide below the limit; teach the test to skip its known case, then remove it here.
KNOWN = {
 'lintmut-arena': (54, '#7981'),
 'markdown': (600, 'mostly tabs and blank lines inside HTML blocks, not sorted out yet'), 'grep': (130, 'ripgrep oddities: -g "#x", -g "a ", --crlf, --count-matches with $'),
 'awk': (120, 'NF = 2.5, %c of nothing, x-- inside a comparison'), 'jq': (3, 'odd error order in jq'), 'regex': (4, 'captures and empty repeats'), 'provide': (4, 'setup order of unrelated layers, not documented'),
}
def sh(*a, **k): return subprocess.run(a, capture_output=True, text=True, errors='replace', **k)
JQSUM = {'linux': 'b1c22172dd303f3be49e935aa56aa48a8b7a46e0bc838b4997d3bb451495870f', 'darwin': '2d75340ba57a4b4b4c8708a21c2dc8e958a48aaa8bba13b27f77f6e4c0eca07e'}
def get(url, algo, want):
    d = urllib.request.urlopen(url, timeout=120).read(); got = hashlib.new(algo, d).hexdigest()
    if got != want: sys.exit(f'wrong checksum for {url}: {got}')
    return io.BytesIO(d)
def setup(only=()):
    """clone the Blood release that matches the compiler, add harness/, build everything into W/bin"""
    for d in 'bin', 'tmp', 'py': os.makedirs(f'{W}/{d}', exist_ok=True)
    v = 'v' + re.search(r'\d+\.\d+\.\d+', sh(B, '--version').stdout)[0]; src = f'{W}/src-{v}'
    if not os.path.exists(src): print('cloning', v); subprocess.run(['git', '-c', 'advice.detachedHead=false', 'clone', '-q', '--depth', '1', '--branch', v, 'https://github.com/anomalyco/blood', src], check=True)
    for h in os.listdir(H + '/harness'): shutil.copytree(f'{H}/harness/{h}', f'{src}/apps/{h}', dirs_exist_ok=True)
    shutil.copy(H + '/fuzzers/ref.lua', W + '/py/'); bad = []; need = lambda *p: not only or set(p) & set(only)
    for ns, out in [(x, x) for x in 'bdiff bgrep bjq bmd bsed bsort btoml pkgdiff luadiff decdiff urldiff newdiff stddiff bwc bhash bcsv bfd'.split()] + [('bawk2', 'bawk2'), ('bsqlitecli', 'bsqlite'), ('blood_sd', 'blood-sd')]:
        if not need(ns): continue
        p = sh(B, 'build', ns + '.main', '-o', b + out, cwd=src); print('ok  ' if p.returncode == 0 else 'FAIL', ns, p.stderr[-300:] if p.returncode else '', flush=True); p.returncode and bad.append(ns)
    if need('pkgdiff', 'urldiff', 'bmd') and not os.path.exists(W + '/npmref/node_modules'): shutil.copytree(H + '/refs/npm', W + '/npmref', dirs_exist_ok=True); subprocess.run(['npm', 'ci', '--ignore-scripts', '--silent'], cwd=W + '/npmref')
    if need('pkgdiff') and not os.path.exists(b + 'goref'): subprocess.run(['go', 'build', '-o', b + 'goref', '.'], cwd=H + '/refs/go')
    if need('luadiff') and not os.path.exists(W + '/lua51/lua-5.1.5/src/lua'):
        tarfile.open(fileobj=get('https://www.lua.org/ftp/lua-5.1.5.tar.gz', 'sha256', '2640fc56a795f29d28ef15e13c34a47e223960b0240e8cb0a82d9b0738695333')).extractall(W + '/lua51', filter='data'); subprocess.run(['make', '-s', '-C', W + '/lua51/lua-5.1.5', 'generic'], check=True)
    if need('bsqlitecli') and not os.path.exists(W + '/sqlite355'):
        n = 'sqlite-amalgamation-3550000'; zipfile.ZipFile(get(f'https://sqlite.org/2026/{n}.zip', 'sha3_256', 'd1ae05ff834bde94ce8d795034d3727ea12fae09711b96703539ba580b824214')).extractall(W + '/tmp')
        subprocess.run(['cc', '-O2', '-DSQLITE_THREADSAFE=0', '-DSQLITE_ENABLE_MATH_FUNCTIONS', 'shell.c', 'sqlite3.c', '-o', W + '/sqlite355', '-lm'], cwd=f'{W}/tmp/{n}', check=True)
    if need('bjq') and not os.path.exists(JQ):
        os.makedirs(W + '/jqref', exist_ok=True); open(JQ, 'wb').write(get('https://github.com/jqlang/jq/releases/download/jq-1.8.2/' + os.path.basename(JQ), 'sha256', JQSUM[sys.platform]).read()); os.chmod(JQ, 0o755)
    sys.exit(bool(bad))
def cases():
    print(sh(B, '--version').stdout.strip())
    for c in sorted(os.listdir(H + '/cases')):
        d = f'{W}/tmp/case'; shutil.rmtree(d, ignore_errors=True); shutil.copytree(f'{H}/cases/{c}', d); K = [l.split(': ', 1) for l in open(d + '/CASE').read().strip().split('\n')]
        o = ''.join(p.stdout + p.stderr for p in [sh(B, *v.split(), cwd=d) for k, v in K if k == 'run']); k = dict(K)
        print('STILL BROKEN' if k['broken if'] in o else 'gone, check by hand', '|', c, '|', k['issue'])
# How to read a log. Most tests end with a count; the others print a line when they finish (left) and a line per difference (right).
COUNT = [r'(\d+) (?:differences|problems|results changed|runs with a difference)\b', r'\b(?:diff|different|bad) (\d+)', r'(?:\bdiff|\bkinds|\bscripts \d+|\bruns \d+) (\{.*?\})']
LINES = {'drive.py': (r'cases (\d+) exit 0 outputs \1\b', r'^MISMATCH'), 'tomledit.py': (r'^seed \d+ edits', r'^== '), 'lintfix.py': (r' before=\d', r'CHANGED-RESULT'), 'lintfuzz.py': (r'^lines edited', r'^CHANGED'),
         'vt.py': (r'(?s)(?:^== \w+ [^\n]*passed=\d.*?){3}', r'^(?:    \s*(?:fail|FAIL) |LOAD|CHECK|HEAD)'), 'refrun.py': (r'^refused \d+ of', r'^ACCEPTED'), 'engines.py': (r'(?s)(?: passed=\d.*?){3}', r'failed=[1-9]'), 'provide.py': (r'^provide seed', r'^--- ')}
def verdict(n, rc, s):
    """-> number of differences, or None when the test itself didn't work"""
    if rc not in (0, 1) or re.search(r'^(?:Traceback|!! |INVALID)|NO SUMMARY', s, re.M): return None
    if TESTS[n][1][0] in LINES: done, bad = LINES[TESTS[n][1][0]]; k = len(re.findall(bad, s, re.M)) if re.search(done, s, re.M) else None
    else: k = next((sum(int(x) for x in re.findall(r'\d+', re.sub(r"'[^']*'", '', m[-1]))) for m in (re.findall(p, s) for p in COUNT) if m), None)
    return None if n.endswith('-self') and not k else k   # a -self test must report its planted faults
def check():
    for n, rc, s, want in [('std-json', 0, 'json cases 80 exit 0 outputs 80 \n', 0), ('std-json', 0, 'json cases 80 exit 0 outputs 80 \nMISMATCH num 3', 1), ('std-json', 0, 'json cases 80 exit 0 outputs 79 ', None), ('cron', 0, 'cron seed 1 cases 3 diff 0 ref-ok 3\n{}', 0),
        ('decimal', 0, "seed 1 cases 9 diff {} {'cmp': 9}", 0), ('decimal', 0, "seed 1 cases 9 diff {'f64': 2, 'cmp': 1} {'cmp': 9}", 3), ('sql', 0, 'expr seed 1 queries 9 equal 9 refused 0 kinds {}', 0), ('grep', 0, "seed 1 runs 9 {'search': 13, 'files': 4}", 17),
        ('prove', 0, 'failed=22, expected 40 to stop\n9 accepted functions {}, 8 inputs, 0 problems', 0), ('const-self', 0, '9 expressions compared, 0 differences', None), ('const-self', 0, '9 expressions compared, 4 differences', 4), ('fd', 1, 'fd seed 1: 9 comparisons, 2 differences, 5 known', 2),
        ('engines', 0, '1 vm passed=9 failed=0\n1 --dev passed=9 failed=0\n1 --release passed=8 failed=1', 1), ('engines', 0, '1 vm passed=9 failed=0', None), ('language', 0, '== vm ok passed=2\n== dev ok passed=2\n== release ok passed=2', 0), ('language', 0, 'CHECK t1 rejected\n== vm ok passed=1\n== dev ok passed=1\n== release passed=0\n      fail cases=1', 2), ('language', 0, '== vm ok passed=2\n== dev error\n== release error', None),
        ('csv', 0, 'Traceback (most recent call last):', None), ('csv', 0, '!! node x', None), ('csv', 0, '', None), ('csv', 'timeout', 'diff 0', None)]:
        assert verdict(n, rc, s) == want, (n, s, verdict(n, rc, s), want)
    print('ok')
def one(n, seed):
    seed += 100000 * [k for k in TESTS if TESTS[k][1][0] == TESTS[n][1][0]].index(n)   # tests sharing a script also share tmp/<seed>, so each needs its own seed
    a = [x.replace('{s}', str(seed)) for x in TESTS[n][1]]; t = time.time(); log = f'{H}/out/{n}_{seed}.log'
    with open(log, 'w') as f:
        try: rc = subprocess.run([sys.executable, f'{H}/fuzzers/{a[0]}', *a[1:]], stdout=f, stderr=subprocess.STDOUT, timeout=2700).returncode
        except subprocess.TimeoutExpired: rc = 'timeout'
    text = open(log, errors='replace').read(); L = [l for l in text.split('\n') if l.strip()]; k = verdict(n, rc, text); t = time.time() - t
    print(f'== {n} seed {seed}: ' + ('BROKEN, the test did not finish' if k is None else f'{k} differences') + f' ({t:.0f}s, exit {rc}) -> out/{os.path.basename(log)}', *['   ' + l[:200] for l in L[-4:]], sep='\n', flush=True)
    with open(H + '/out/results.tsv', 'a') as f: f.write(f"{n}\t{seed}\t{'broken' if k is None else k}\t{t:.0f}\n")
    return k is None or k > 0
def main():
    a = sys.argv[1:]; seed = int(time.time()) % 100000
    if '-s' in a: i = a.index('-s'); seed = int(a[i + 1]); del a[i:i + 2]
    if not a: print(__doc__); [print(f'  {n:17}{w}') for n, (w, _) in TESTS.items()]; return
    if a[0] == 'setup': setup(a[1:])
    if a == ['cases']: return cases()
    if a == ['--check']: return check()
    if a == ['all']: a = list(TESTS)
    if set(a) - set(TESTS): sys.exit('unknown: ' + ' '.join(set(a) - set(TESTS)))
    os.makedirs(H + '/out', exist_ok=True); os.makedirs(W + '/tmp', exist_ok=True)
    with ThreadPoolExecutor(3) as ex: rc = max(ex.map(lambda n: one(n, seed), a))
    for d in 'tmp', 'cache/v1/ws': shutil.rmtree(f'{W}/{d}', ignore_errors=True)   # ponytail: don't start two run.py at once, the first to finish clears this
    sys.exit(rc)
if __name__ == '__main__': main()
