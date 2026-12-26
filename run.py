#!/usr/bin/env python3
"""Blood bug hunting, one command.
  ./run.py                 list the tests
  ./run.py setup           build the Blood programs and reference tools the tests need
  ./run.py cases           is each reported bug still there?
  ./run.py NAME... [-s N]  run tests with seed N (default: a new one each time); 'all' runs everything
Logs go to out/. BLOODBIN=/path/to/blood picks another compiler. Work files live in ~/.cache/bloodscope (or $BLOODSCOPE_WORK).
"""
import os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); W = os.environ.get('BLOODSCOPE_WORK', os.path.expanduser('~/.cache/bloodscope')); B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood')); b = W + '/bin/'
os.environ['BLOOD_CACHE_DIR'] = W + '/cache'   # keep about 140 MB per test project out of Blood's normal cache
# name: (what must hold, script arguments). {s} is the seed, W the work folder.
TESTS = {
 'incremental': ('cached build == clean build, after random edits', ['incremental.py', W, '{s}', '55']),
 'incremental-self': ('the test above notices a stale cache (must report differences)', ['incremental.py', W, '{s}', '30', '--selftest']),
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
 'language': ('examples from the language reference pass', ['vt.py', W, 'lang_tests.txt', 'vm']),
 'std-json': ('std vs Python', ['drive.py', 'json', '{s}', b + 'stddiff']), 'std-text': ('std vs Python', ['drive.py', 'text', '{s}', b + 'stddiff']), 'std-float': ('std vs Python', ['drive.py', 'float', '{s}', b + 'stddiff']),
 'std-time': ('std vs Python', ['drive.py', 'time', '{s}', b + 'stddiff']), 'std-path': ('std vs Python', ['drive.py', 'path', '{s}', b + 'stddiff']), 'std-big': ('std vs Python', ['drive.py', 'big', '{s}', b + 'stddiff']),
 'decimal': ('pkg/decimal vs Python', ['dec.py', W, '{s}', '120000']), 'zones': ('pkg/time vs Python zoneinfo', ['pk_tz.py', W, '{s}', '40000']),
 'regex': ('pkg/regex vs Go', ['pk.py', W, 're', '{s}', '20000']), 'yaml': ('pkg/yaml vs npm yaml', ['pk.py', W, 'yaml', '{s}', '8000']), 'toml': ('pkg/toml vs smol-toml', ['pk.py', W, 'toml', '{s}', '8000']),
 'cron': ('pkg/schedule vs cron-parser', ['pk.py', W, 'cron', '{s}', '3000']), 'semver': ('pkg/semver vs npm semver', ['pk.py', W, 'semver', '{s}', '20000']), 'csv': ('pkg/csv vs Python', ['pk.py', W, 'csv', '{s}', '20000']),
 'bitmap': ('pkg bitmap vs Python', ['newf.py', W, 'b', '{s}', '2000']), 'rational': ('pkg rational vs Python', ['newf.py', W, 'r', '{s}', '20000']), 'gzip': ('streaming gzip vs Python', ['newf.py', W, 'g', '{s}', '500']),
 'url': ('URL parser vs Node', ['urlfuzz.py', W, '{s}', '50000']), 'lua': ('Lua vs Lua 5.1', ['luafuzz.py', W, 'prog', '{s}', '2000']), 'markdown': ('bmd vs commonmark.js', ['md.py', W, '{s}', '28']),
 'sql': ('bsqlite vs SQLite, queries', ['sqlfuzz3.py', '{s}', '35', b + 'bsqlite', 'expr', W + '/sqlite355']), 'sql-write': ('bsqlite vs SQLite, writes', ['dml.py', W, '{s}', '45']),
 'jq': ('bjq vs jq', ['jqfuzz.py', '{s}', '40', b + 'bjq', W + '/jqref/jq-macos-arm64']), 'awk': ('bawk vs macOS awk', ['awksort.py', 'awk', '{s}', '30', b + 'bawk2']), 'sort': ('bsort vs macOS sort', ['awksort.py', 'sort', '{s}', '30', b + 'bsort']),
 'sed': ('bsed vs macOS sed', ['sedfuzz.py', W, '{s}', '45']), 'diff': ('bdiff output rebuilds the file', ['diffuzz.py', W, '{s}', '45']), 'grep': ('bgrep vs ripgrep', ['rgf.py', W, '{s}', '35']), 'toml-edit': ('btoml edits keep the rest', ['tomledit.py', W, '{s}', '40']),
}
def sh(*a, **k): return subprocess.run(a, capture_output=True, text=True, errors='replace', **k)
def setup():
    """clone the Blood release that matches the compiler, add harness/, build everything into W/bin"""
    for d in 'bin', 'tmp', 'py': os.makedirs(f'{W}/{d}', exist_ok=True)
    v = 'v' + re.search(r'\d+\.\d+\.\d+', sh(B, '--version').stdout)[0]; src = f'{W}/src-{v}'
    if not os.path.exists(src): print('cloning', v); subprocess.run(['git', '-c', 'advice.detachedHead=false', 'clone', '-q', '--depth', '1', '--branch', v, 'https://github.com/anomalyco/blood', src], check=True)
    for h in os.listdir(H + '/harness'): shutil.copytree(f'{H}/harness/{h}', f'{src}/apps/{h}', dirs_exist_ok=True)
    shutil.copy(H + '/fuzzers/ref.lua', W + '/py/'); bad = []
    for ns, out in [(x, x) for x in 'bdiff bgrep bjq bmd bsed bsort btoml pkgdiff luadiff decdiff urldiff newdiff stddiff'.split()] + [('bawk2', 'bawk2'), ('bsqlitecli', 'bsqlite')]:
        p = sh(B, 'build', ns + '.main', '-o', b + out, cwd=src); print('ok  ' if p.returncode == 0 else 'FAIL', ns, p.stderr[-300:] if p.returncode else ''); p.returncode and bad.append(ns)
    if not os.path.exists(W + '/npmref/node_modules'): shutil.copytree(H + '/refs/npm', W + '/npmref', dirs_exist_ok=True); subprocess.run(['npm', 'ci', '--ignore-scripts', '--silent'], cwd=W + '/npmref')
    if not os.path.exists(b + 'goref'): subprocess.run(['go', 'build', '-o', b + 'goref', '.'], cwd=H + '/refs/go')
    for f, why in (W + '/lua51/lua-5.1.5/src/lua', 'lua: Lua 5.1.5 from lua.org'), (W + '/sqlite355', 'sql, sql-write: sqlite3 3.55'), (W + '/jqref/jq-macos-arm64', 'jq: jq 1.8'):
        if not os.path.exists(f): print('missing', f, '- needed by', why)
    sys.exit(bool(bad))
def cases():
    print(sh(B, '--version').stdout.strip())
    for c in sorted(os.listdir(H + '/cases')):
        d = f'{W}/tmp/case'; shutil.rmtree(d, ignore_errors=True); shutil.copytree(f'{H}/cases/{c}', d); K = [l.split(': ', 1) for l in open(d + '/CASE').read().strip().split('\n')]
        o = ''.join(p.stdout + p.stderr for p in [sh(B, *v.split(), cwd=d) for k, v in K if k == 'run']); k = dict(K)
        print('STILL BROKEN' if k['broken if'] in o else 'gone, check by hand', '|', c, '|', k['issue'])
def one(n, seed):
    a = [x.replace('{s}', str(seed)) for x in TESTS[n][1]]; t = time.time(); log = f'{H}/out/{n}_{seed}.log'
    with open(log, 'w') as f: p = subprocess.run([sys.executable, f'{H}/fuzzers/{a[0]}', *a[1:]], stdout=f, stderr=subprocess.STDOUT)
    L = [l for l in open(log, errors='replace').read().split('\n') if l.strip()]; print(f'== {n} seed {seed} ({time.time() - t:.0f}s, exit {p.returncode}) -> out/{os.path.basename(log)}'); print(*['   ' + l[:200] for l in L[-4:]], sep='\n', flush=True); return p.returncode
def main():
    a = sys.argv[1:]; seed = int(time.time()) % 100000
    if '-s' in a: i = a.index('-s'); seed = int(a[i + 1]); del a[i:i + 2]
    if not a: print(__doc__); [print(f'  {n:17}{w}') for n, (w, _) in TESTS.items()]; return
    if a == ['setup']: setup()
    if a == ['cases']: return cases()
    if a == ['all']: a = list(TESTS)
    if set(a) - set(TESTS): sys.exit('unknown: ' + ' '.join(set(a) - set(TESTS)))
    os.makedirs(H + '/out', exist_ok=True); os.makedirs(W + '/tmp', exist_ok=True)
    with ThreadPoolExecutor(3) as ex: rc = max(ex.map(lambda n: one(n, seed), a))
    for d in 'tmp', 'cache/v1/ws': shutil.rmtree(f'{W}/{d}', ignore_errors=True)   # ponytail: don't start two run.py at once, the first to finish clears this
    sys.exit(rc)
if __name__ == '__main__': main()
