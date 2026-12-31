"""Cached result == clean result when something outside the .blood code changes: C files, headers, libraries, package settings.

Each scenario is a list of steps {file: new text, or None to delete}. After each step every command runs in the
long-lived cache and in an empty one.   usage: external.py WORK [part of a name,...]   SHOW=1 prints every clean result
"""
import os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
W, FILT = sys.argv[1], (sys.argv + [''])[2]; B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood'))
sys.argv = ['x', W, '0', '0']; sys.path.insert(0, os.path.dirname(__file__)); from incremental import norm
def pkg(link, name='demo', extra=''): return 'Package {\n    name: "%s"\n    entry: "%s.main"\n    ffi: Ffi { symbols: ["ans*"], common: Link { %s } }\n%s}\n' % (name, name, link, extra)
MAIN = '''namespace demo

extern service C { fn ans() -> i32 = "ans"; }

pub fn main() needs { std.sys.Stdio } fails { std.sys.IoError } { provide { C } { std.sys.Stdio.write_out("${C.ans()}\\n")? } }

test "one" { provide { C } { assert C.ans() == 1 } }
'''
C = '#include "v.h"\nint ans(void) { return V; }\n'; ONE = '#define V 1\n'; TWO = '#define V 2\n'
SRC = {'main.blood': MAIN, 'package.blood': pkg('c_sources: ["a.c"], include_dirs: ["inc1", "inc2"]'), 'a.c': C, 'inc2/v.h': ONE, 'inc1/keep.h': ''}
HAS = '#if __has_include("opt.h")\n#include "opt.h"\n#else\n#define V 1\n#endif\nint ans(void) { return V; }\n'
P = lambda n, e='': 'Package { name: "%s"%s }\n' % (n, e)
DEP = {'workspace.blood': 'Workspace { members: ["app", "d1", "d2"] }\n', 'app/package.blood': 'Package { name: "demo", entry: "demo.main", deps: [Dep { name: "dep", source: .Path { path: "../d1" } }] }\n',
       'app/main.blood': 'namespace demo\n\npub fn main() needs { std.sys.Stdio } fails { std.sys.IoError } { std.sys.Stdio.write_out("${dep.v()}\\n")? }\n\ntest "one" { assert dep.v() == 1 }\n',
       'd1/package.blood': P('dep'), 'd1/lib.blood': 'namespace dep\n\npub fn v() -> u64 { 1 }\n', 'd2/package.blood': P('other'), 'd2/lib.blood': 'namespace other\n\npub fn v() -> u64 { 2 }\n'}
READ = '''namespace demo

pub fn rd() -> str needs { std.sys.Fs } fails { std.sys.IoError, std.Malformed } { std.sys.Fs.read_text("data.txt")? }

pub fn main() needs { std.sys.Stdio, std.sys.Fs } fails { std.sys.IoError, std.Malformed } { std.sys.Stdio.write_out(rd()?)? }

test "one" { provide { std.sys.SystemFs } { assert rd()? == "1\\n" } }
'''
CASES = {
 'c_source_edit': [SRC, {'a.c': C.replace('V;', 'V + 1;')}, {'a.c': C}],
 'header_edit': [SRC, {'inc2/v.h': TWO}, {'inc2/v.h': ONE}],
 'header_edit_same_time': [SRC, {'inc2/v.h': TWO, '@mtime': 1}, {'inc2/v.h': ONE, '@mtime': 1}],
 'source_edit_same_time': [{**SRC, 'a.c': 'int ans(void) { return 1; }\n'}, {'a.c': 'int ans(void) { return 2; }\n', '@mtime': 1}],
 'header_shadowed_by_new': [SRC, {'inc1/v.h': TWO}, {'inc1/v.h': None}],
 'header_shadow_beside_source': [SRC, {'v.h': TWO}, {'v.h': None}],
 'has_include_appears': [{**SRC, 'a.c': HAS}, {'opt.h': TWO}, {'opt.h': None}],
 'has_include_macro': [{**SRC, 'a.c': '#define O "opt.h"\n' + HAS.replace('__has_include("opt.h")', '__has_include(O)')}, {'opt.h': TWO}],
 'nested_header': [{**SRC, 'inc2/v.h': '#include "w.h"\n', 'inc2/w.h': ONE}, {'inc2/w.h': TWO}, {'inc1/w.h': ONE}],
 'c_flags': [{**SRC, 'a.c': 'int ans(void) { return V; }\n', 'package.blood': pkg('c_sources: ["a.c"], c_flags: ["-DV=1"]')}, {'package.blood': pkg('c_sources: ["a.c"], c_flags: ["-DV=2"]')}],
 'include_order': [{**SRC, 'inc1/v.h': ONE, 'inc2/v.h': TWO}, {'package.blood': pkg('c_sources: ["a.c"], include_dirs: ["inc2", "inc1"]')}],
 'swap_c_source': [{**SRC, 'b.c': 'int ans(void) { return 2; }\n'}, {'package.blood': pkg('c_sources: ["b.c"], include_dirs: ["inc1", "inc2"]')}],
 'static_lib_edit': [{'main.blood': MAIN, 'package.blood': pkg('lib_dirs: ["l1", "l2"], libs: ["ans"]'), 'l1/keep': '', '@lib l2/libans.a': 1}, {'@lib l2/libans.a': 2}, {'@lib l2/libans.a': 1}],
 'static_lib_same_time': [{'main.blood': MAIN, 'package.blood': pkg('lib_dirs: ["l1", "l2"], libs: ["ans"]'), 'l1/keep': '', '@lib l2/libans.a': 1}, {'@lib l2/libans.a': 2, '@mtime': 1}],
 'static_lib_shadowed': [{'main.blood': MAIN, 'package.blood': pkg('lib_dirs: ["l1", "l2"], libs: ["ans"]'), 'l1/keep': '', '@lib l2/libans.a': 1}, {'@lib l1/libans.a': 2}, {'l1/libans.a': None}],
 'dylib_beats_static': [{'main.blood': MAIN, 'package.blood': pkg('lib_dirs: ["l2"], libs: ["ans"]'), '@lib l2/libans.a': 1}, {'@dylib l2/libans.dylib': 2}],
 'dylib_edit': [{'main.blood': MAIN, 'package.blood': pkg('lib_dirs: ["l2"], libs: ["ans"]'), '@dylib l2/libans.dylib': 1}, {'@dylib l2/libans.dylib': 2}],
 'dep_edit': [DEP, {'d1/lib.blood': DEP['d1/lib.blood'].replace('1', '2')}, {'d1/lib.blood': DEP['d1/lib.blood']}],
 'dep_moves': [DEP, {'d2/package.blood': P('dep'), 'd2/lib.blood': DEP['d1/lib.blood'].replace('1', '2'), 'd1/package.blood': P('other'), 'd1/lib.blood': DEP['d2/lib.blood'], 'app/package.blood': DEP['app/package.blood'].replace('../d1', '../d2')}],
 'dep_removed': [DEP, {'app/package.blood': 'Package { name: "demo", entry: "demo.main" }\n'}, {'app/package.blood': DEP['app/package.blood']}],
 'dep_priv': [DEP, {'d1/lib.blood': 'namespace dep\n\npriv fn v() -> u64 { 1 }\n'}],
 'member_removed': [DEP, {'workspace.blood': 'Workspace { members: ["app", "d2"] }\n'}, {'workspace.blood': DEP['workspace.blood']}],
 'caps_narrowed': [{'package.blood': 'Package { name: "demo", entry: "demo.main" }\n', 'main.blood': READ, 'data.txt': '1\n'}, {'package.blood': 'Package { name: "demo", entry: "demo.main", caps: [.Stdio] }\n'}, {'package.blood': 'Package { name: "demo", entry: "demo.main", caps: [.Stdio, .Fs] }\n'}],
 'dep_caps': [{**DEP, 'd1/lib.blood': 'namespace dep\n\npub fn v() -> u64 { 1 }\n\npub fn w() needs { std.sys.Fs } fails { std.sys.IoError, std.Malformed } { let _ = std.sys.Fs.read_text("x")? }\n'}, {'d1/package.blood': P('dep', ', caps: []')}, {'d1/package.blood': P('dep')}],
 'ffi_symbols': [SRC, {'package.blood': SRC['package.blood'].replace('ans*', 'zzz*')}, {'package.blood': SRC['package.blood']}],
 'data_file': [{'package.blood': 'Package { name: "demo", entry: "demo.main" }\n', 'main.blood': READ, 'data.txt': '1\n'}, {'data.txt': '2\n'}, {'data.txt': '2\n', '@mtime': 1}, {'data.txt': '1\n'}, {'data.txt': None}],
 'entry_change': [{'package.blood': 'Package { name: "demo", entry: "demo.main" }\n', 'main.blood': 'namespace demo\n\npub fn main() -> u8 { 1 }\n\npub fn alt() -> u8 { 2 }\n'}, {'package.blood': 'Package { name: "demo", entry: "demo.alt" }\n'}],
 'src_dir_change': [{'package.blood': 'Package { name: "demo", entry: "demo.main", src: "s1" }\n', 's1/main.blood': 'namespace demo\n\npub fn main() -> u8 { 1 }\n', 's2/main.blood': 'namespace demo\n\npub fn main() -> u8 { 2 }\n'}, {'package.blood': 'Package { name: "demo", entry: "demo.main", src: "s2" }\n'}],
}
CMDS = [['check'], ['test'], ['run', 'demo.main'], ['build', 'demo.main', '-o', '@out', '--dev']]
MAC = sys.platform == 'darwin'
def lib(p, v, dyn):
    c = p + '.c'; open(c, 'w').write(f'int ans(void) {{ return {v}; }}\n')
    if dyn: subprocess.run(['clang', *(['-dynamiclib', '-install_name', os.path.abspath(p)] if MAC else ['-shared', '-fPIC', '-Wl,-soname,' + os.path.abspath(p)]), '-o', p, c], check=True)
    else:
        subprocess.run(['clang', '-c', '-o', p + '.o', c], check=True)
        if os.path.exists(p): os.remove(p)
        subprocess.run(['ar', 'rcs', p, p + '.o'], check=True, env=dict(os.environ, ZERO_AR_DATE='1')); os.remove(p + '.o')
    os.remove(c)
def put(d, step):
    keep = step.get('@mtime')
    for f, v in step.items():
        if f == '@mtime': continue
        kind, name = f.split(' ', 1) if f[0] == '@' else ('', f); name = name if MAC else name.replace('.dylib', '.so'); p = f'{d}/{name}'; os.makedirs(os.path.dirname(p), exist_ok=True)
        old = os.stat(p).st_mtime_ns if keep and os.path.exists(p) else None
        if kind == '@link':
            if os.path.lexists(p): os.remove(p)
            os.symlink(v, p)
        elif kind: lib(p, v, kind == '@dylib')
        elif v is None: os.path.lexists(p) and os.remove(p)
        else: open(p, 'w').write(v)
        if old: os.utime(p, ns=(old, old))
def run(cache, d, cmd, out):
    env = dict(os.environ, BLOOD_CACHE_DIR=cache, BLOOD_JOBS='2', NO_COLOR='1'); a = [out if x == '@out' else x for x in cmd]
    try: p = subprocess.run([B, *a], cwd=d, env=env, capture_output=True, text=True, errors='replace', timeout=90)
    except subprocess.TimeoutExpired: return 'HANG'
    s = f'rc={p.returncode}\n{norm(p.stdout)}\n--\n{norm(p.stderr)}'.replace(out, 'OUT')
    if '@out' in cmd: s = f'rc={p.returncode}'; q = os.path.exists(out) and subprocess.run([out], cwd=d, capture_output=True, text=True); s += f' runs: {q.returncode} {q.stdout}' if q else ' no binary'; q and os.remove(out)
    return s
def same(w, x):
    """a warm cache calls a removed dependency `undeclared_dep`, a clean one `unbound_name`; the exit code and the place still have to match"""
    U = r'rejected (?:undeclared_dep|unbound_name: \S+ is not bound; workspace member).* at (\S+:\d+:\d+)'; m = [(s.split('\n')[0], re.findall(U, s)[:1]) for s in (w, x)]
    return w == x or m[0] == m[1] and bool(m[0][1])
def case(n):
    r = f'{W}/tmp/ext_{n}'; shutil.rmtree(r, ignore_errors=True); d = r + '/proj'; os.makedirs(d); res = []; log = []
    for i, step in enumerate(CASES[n]):
        put(d, step); cwd = d + '/app' if 'workspace.blood' in CASES[n][0] else d
        for c in CMDS:
            w = run(r + '/warm', cwd, c, r + '/bin_out'); shutil.rmtree(r + '/clean', ignore_errors=True); x = run(r + '/clean', cwd, c, r + '/bin_out')
            if i == 0 and c == ['check'] and not x.startswith('rc=0'): print(f'INVALID {n}: the starting program is refused, so this tests nothing\n{x[:600]}', flush=True)
            log.append(x.split('\n')[0] + ' ' + (x.split('\n')[1][:40] if '\n' in x else '')); res.append(same(w, x))
            if not res[-1]: print(f'DIFF {n} step {i + 1}: blood {" ".join(c)}\n  cached: {w[:500]!r}\n  clean : {x[:500]!r}', flush=True)
    shutil.rmtree(r); return n, res, log
if __name__ == '__main__':
    names = [n for n in CASES if any(f in n for f in FILT.split(','))]; t = time.time()
    with ThreadPoolExecutor(3) as ex: out = list(ex.map(case, names))
    if os.environ.get('SHOW'): [print(n, *log, sep='\n    ') for n, _, log in out]
    print(f'external: {len(names)} scenarios, {sum(len(r) for _, r, _ in out)} comparisons, {sum(r.count(False) for _, r, _ in out)} differences, {time.time() - t:.0f}s')
