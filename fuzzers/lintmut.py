"""lint --fix must not change a result when the cloned value is modified in the same expression.
Every place x every kind of expression x every way to modify the original; prints each program's result before and after the fix.
lintmut.py WORK [clone|arena|both|get] [--known]     --known adds f(mut x.clone()), which is #7931"""
import os, re, subprocess, sys, shutil
W = sys.argv[1]; MODE = next((a for a in sys.argv[2:] if a[0] != '-'), 'clone'); B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood')); D = W + '/tmp/lintmut_' + MODE
HEAD = '''namespace lm

@derive(Copy, Eq, Ord, Show) pub struct G { s: u64, k: u64 }
@derive(Eq, Show) pub struct H { g: G, name: str }
@derive(Eq, Show) pub struct P { s: str, v: Vec<u64> }
fn inc(mut x: u64) -> u64 { x += 5; x }
fn bump(mut g: G) -> u64 { g.s += 5; g.k += 1; g.s }
fn hset(mut h: H) -> u64 { h.g.s += 5; h.name = "changed"; h.g.s }
fn tset(mut t: (u64, u64)) -> u64 { t.0 += 5; t.0 }
fn aset(mut a: [u64; 3]) -> u64 { a[1] = 9; 9 }
fn vset(mut v: Vec<u64>) -> u64 { v[0] = 9; v.push(8); 9 }
fn gsset(mut v: Vec<G>) -> u64 { v[0] = G { s: 9, k: 9 }; 9 }
fn sset(mut s: str) -> u64 { s.push("!"); 9 }
fn pset(mut p: P) -> u64 { p.s = "changed"; p.v.push(9); 9 }
fn rd(a: u64, b: u64) -> u64 { a * 100 + b }
fn rdr(b: u64, a: u64) -> u64 { a * 100 + b }
fn rd3(a: u64, b: u64, c: u64) -> u64 { a * 10000 + b * 100 + c }
fn rdg(a: G, b: u64) -> u64 { a.s * 1000 + a.k * 100 + b }
fn rdt(a: (u64, u64), b: u64) -> u64 { a.0 * 100 + b }
fn rda(a: [u64; 3], b: u64) -> u64 { a[1] * 100 + b }
fn rds(a: str, b: u64) -> u64 { a.len() * 100 + b }
fn rdv(a: Vec<u64>, b: u64) -> u64 { a[0] * 100 + a.len() * 10 + b }
fn rdsl(a: [u64], b: u64) -> u64 { a[0] * 100 + a.len() * 10 + b }
fn rdp(a: P, b: u64) -> u64 { a.s.len() * 100 + a.v.len() * 10 + b }
fn rdh(a: H, b: u64) -> u64 { a.g.s * 100 + a.name.len() * 10 + b }
fn rdo<T: Show>(a: Option<T>, b: u64) -> str { "$a $b" }
fn gen<T: Show>(a: T, b: u64) -> str { "$a $b" }
fn mvg<T: Show>(move a: T, b: u64) -> str { "$a $b" }
fn idm<T>(move x: T) -> T { x }
fn app<T>(a: T, f: T -> str) -> str { f(a) }
fn call(b: u64, f: || -> u64) -> u64 { b * 100 + f() }
pub fn G.peek(g: G, b: u64) -> u64 { g.s * 100 + b }
pub struct B { names: Vec<str>, n: u64 }
fn vsset(mut v: Vec<str>) -> u64 { v[0] = "changed"; 9 }
fn mset(mut m: Map<u64, str>) -> u64 { let _ = m.insert(1, "changed"); 9 }
fn bset(mut b: B) -> u64 { b.names[0] = "changed"; 9 }
pub fn P.peek(p: P, b: u64) -> u64 { p.s.len() * 100 + p.v.len() * 10 + b }
pub fn H.peek(p: H, b: u64) -> u64 { p.g.s * 100 + p.name.len() * 10 + b }
'''
DECL = {'n': 'let n: u64 = 3', 'g': 'let g: G = G { s: 3, k: 4 }', 'h': 'let h: H = H { g: G { s: 3, k: 4 }, name: "hh" }', 't': 'let t: (u64, u64) = (3, 4)', 'a': 'let a: [u64; 3] = [2, 3, 4]',
 'v': 'let v: Vec<u64> = [3, 4, 5]', 'gs': 'let gs: Vec<G> = [G { s: 3, k: 4 }, G { s: 5, k: 6 }]', 's': 'let s: str = "abc"', 'p': 'let p: P = P { s: "abc", v: [3, 4] }'}
# place: (variable, type, ways to modify it; each is a u64 expression)
PL = {'n': ('n', 'u', ['inc(mut n)', '{ n += 5; n }', '{ n = 9; 1u64 }']), 'g.s': ('g', 'u', ['inc(mut g.s)', 'bump(mut g)', '{ g = G { s: 9, k: 9 }; 1u64 }']), 'h.g.s': ('h', 'u', ['hset(mut h)', 'bump(mut h.g)']), 't.0': ('t', 'u', ['tset(mut t)', '{ t = (9, 9); 1u64 }']),
 'a[1]': ('a', 'u', ['aset(mut a)', '{ a[1] = 9; 1u64 }']), 'v[0]': ('v', 'u', ['vset(mut v)', '{ v[0] = 9; 1u64 }', '{ v.clear(); v.push(7); 1u64 }']), 'gs[0].s': ('gs', 'u', ['gsset(mut gs)', 'bump(mut gs[0])']),
 'g': ('g', 'G', ['bump(mut g)', '{ g.s = 9; 1u64 }', '{ g = G { s: 9, k: 9 }; 1u64 }']), 'h.g': ('h', 'G', ['hset(mut h)', 'bump(mut h.g)']), 'gs[0]': ('gs', 'G', ['gsset(mut gs)', 'bump(mut gs[0])']), 't': ('t', 'T', ['tset(mut t)', '{ t.0 = 9; 1u64 }']), 'a': ('a', 'A', ['aset(mut a)', '{ a[1] = 9; 1u64 }']),
 's': ('s', 'S', ['sset(mut s)', '{ s = "changed"; 1u64 }']), 'p.s': ('p', 'S', ['pset(mut p)', '{ p.s = "changed"; 1u64 }']), 'v': ('v', 'V', ['vset(mut v)', '{ v.push(1); 1u64 }']), 'p.v': ('p', 'V', ['pset(mut p)', '{ p.v.push(1); 1u64 }']), 'p': ('p', 'P', ['pset(mut p)', '{ p.s = "changed"; 1u64 }']), 'h': ('h', 'H', ['hset(mut h)', '{ h.name = "changed"; 1u64 }'])}
ANY = ['gen(X, M)', 'mvg(X, M)', '(X, M)', '"${X} ${M}"', 'rdo(Option.Some(X), M)', 'gen((X, 1u64), M)', 'gen([X], M)', 'gen({ X }, M)', 'gen(if M > 0 { X } else { X }, M)', 'match X { z => { let y = M; "$z $y" } }', 'match (X, M) { (z, y) => "$z $y" }', '{ let z = X; let y = M; "$z $y" }', 'app(X, { z => { let y = M; "$z $y" } })',
 'gen(idm(X), M)', '{ let z = [X, X]; let y = M; "$z $y" }', '"${app(0u64, { _ => gen(X, 0) })} ${M}"', '{ let z = X; let w = z.clone(); let y = M; "$z $w $y" }', '{ defer { let _ = M; }; gen(X, 0) }', 'if X == X && M > 0 { "same" } else { "diff" }', '{ let y = M; gen(X, y) }',
 'if Option.Some(X) is .Some(z) && M > 0 { "$z" } else { "no" }', '{ let o = ""; for z in [X] { let y = M; o = "$o $z $y" }; o }', 'gen(X, call(1, { => M }))', '{ let z = { X }; let y = M; "$z $y" }', '{ let (z, w) = (X, 1u64); let y = M; "$z $w $y" }', 'gen(X, if M > 0 { 1u64 } else { 2u64 })', 'gen(X, match M { q => q })', 'gen(X, rd(1, M))']
BY = {'u': ['rd(X, M)', 'rdr(M, X)', 'rd3(X, M, X)', 'rd3(1, X, M)', 'X + M', 'M + X', 'X * 100 + M', 'X.max(M)', 'X.min(M)', 'if X < M { 1u64 } else { 2u64 }', 'if X == M { 1u64 } else { 2u64 }', 'G { s: X, k: M }', '[X, M]', 'rd(X, 1) + M', 'rd(X + 0, M)', '{ let c: u64 = 0; for _ in 0..X { c += 1; if c > 30 { break }; let _ = M; }; c }', '{ let c: u64 = 0; while X < 30 && c < 9 { c += 1; let _ = M; }; c }',
   'match X { 3 => M, _ => 77u64 }', 'match X { z if M > 0 => z, _ => 99u64 }', 'Option.Some(X) ?? M', '[7, 8, 9, 10][X % 4] * 10 + M', '{ let q: Vec<u64> = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]; q[X] = M; q[3] * 100 + q[8] }', 'std.num.max(X, M)', '{ let c = X; c += M; c }', '{ let c: u64 = 1; c += X * M; c }', 'X.to_str() + M.to_str()', 'X.wrapping_add(M)', 'X.checked_add(M) ?? 0', '"abcdefghijkl".slice(0, X).len() * 100 + M'],
 'G': ['rdg(X, M)', 'X.peek(M)', 'X.s * 100 + M', 'if X == (G { s: M, k: 5 }) { 1u64 } else { 2u64 }', 'if X < (G { s: M, k: 5 }) { 1u64 } else { 2u64 }', 'match X { G { s, k } => { let y = M; s * 1000 + k * 100 + y } }', 'H { g: X, name: M.to_str() }', 'G { k: M, ..X }', '{ let G { s, k } = X; let y = M; s * 1000 + k * 100 + y }'],
 'T': ['rdt(X, M)', 'X.0 * 100 + M', 'match X { (z, w) => { let y = M; z * 1000 + w * 100 + y } }', '{ let (z, w) = X; let y = M; z * 1000 + w * 100 + y }'], 'A': ['rda(X, M)', 'X[1] * 100 + M', 'rdsl(X, M)', '{ let o: u64 = 0; for z in X { let _ = M; o = o * 10 + z }; o }'],
 'S': ['rds(X, M)', 'X.len() * 100 + M', 'X + M.to_str()', '{ let o: u64 = 0; for z in X.bytes() { let _ = M; o += 1 }; o }', 'P { s: X, v: [M] }', 'if X == "abc" && M > 0 { X } else { X }'],
 'V': ['rdv(X, M)', 'rdsl(X, M)', 'X.len() * 100 + M', 'X[0] * 100 + M', '{ let o: u64 = 0; for z in X { let _ = M; o = o * 10 + z }; o }', '{ let o: u64 = 0; for z in X.items() { let _ = M; o = o * 10 + z }; o }', 'P { s: "q", v: X }'],
 'P': ['rdp(X, M)', 'X.peek(M)', 'X.v.len() * 100 + M', 'match X { P { s, v } => { let y = M; s.len() * 1000 + v.len() * 100 + y } }'], 'H': ['rdh(X, M)', 'X.peek(M)', 'X.g.s * 100 + M', 'match X { H { g, name } => { let y = M; g.s * 1000 + name.len() * 100 + y } }']}
KNOWN = {'u': ['inc(mut X)'], 'G': ['bump(mut X)']}
WRAP = {'clone': '%s.clone()', 'arena': 'provide { std.mem.Arena } { %s }', 'both': 'provide { std.mem.Arena } { %s.clone() }', 'get': '%s'}
DECL.update({'vs': 'let vs: Vec<str> = ["abc", "de"]', 'm': 'let m: Map<u64, str> = Map.new(); let _ = m.insert(1, "abc")', 'vv': 'let vv: Vec<Vec<u64>> = [[3, 4], [5]]', 'b': 'let b: B = B { names: ["abc", "de"], n: 1 }'})
OPT = {'vs.get_cloned(0)': ('vs', 'O', ['vsset(mut vs)', '{ vs[0] = "changed"; 1u64 }', '{ vs.clear(); 1u64 }', '{ vs = ["zzzz"]; 1u64 }', '{ vs[0].push("!"); 1u64 }', '{ for x in mut vs { x.push("!") }; 1u64 }', '{ let _ = vs.pop(); let _ = vs.pop(); 1u64 }', '{ vs.swap(0, 1); 1u64 }']),
 'm.get_cloned(1)': ('m', 'O', ['mset(mut m)', '{ let _ = m.insert(1, "changed"); 1u64 }', '{ m.clear(); 1u64 }', '{ m[1] = "zz"; 1u64 }', '{ let _ = m.remove(1); 1u64 }']), 'vv.get_cloned(0)': ('vv', 'O', ['{ vv[0].push(9); 1u64 }', '{ vv[0][0] = 9; 1u64 }', '{ vv.clear(); 1u64 }']),
 'b.names.get_cloned(0)': ('b', 'O', ['bset(mut b)', '{ b.names[0] = "changed"; 1u64 }', '{ b = B { names: [], n: 2 }; 1u64 }', '{ b.n += 1; b.n }'])}
OPTS = ['match X { .Some(z) => { let y = M; "$z $y" }, .None => "none" }', 'if X is .Some(z) { let y = M; "$z $y" } else { "none" }', '{ let o = X; let y = M; match o { .Some(z) => "$z $y", .None => "none" } }', '{ let o = X; let y = M; if o is .Some(z) { "$z $y" } else { "none" } }', 'match X { .Some(z) => "$z ${M} $z", .None => "none" }', 'match X { .Some(z) => "${z.len()} ${M} ${z.len()}", .None => "none" }',
 '{ let k: u64 = 0; let o = ""; while k < 2 { k += 1; match X { .Some(z) => { let _ = M; o = "$o $z" }, .None => { o = "$o none" } } }; o }', '{ let o = ""; for _ in 0..2 { if X is .Some(z) { o = "$o $z"; let _ = M; o = "$o $z" } }; o }', '{ let o = X; let q = ""; for _ in 0..2 { if o is .Some(z) { q = "$q $z" }; let _ = M; }; q }',
 'match X { .Some(z) => app(0u64, { _ => { let y = M; "$z $y" } }), .None => "none" }', 'match X { .Some(z) if z.len() > 0 => { let y = M; "$z $y" }, _ => "other" }', 'match (X, M) { (.Some(z), y) => "$z $y", _ => "none" }', '{ let y = match X { .Some(z) => z.len() + M + z.len(), .None => 0u64 }; "$y" }', '{ let .Some(z) = X else { return "none" }; let y = M; "$z $y" }', '{ let z = X ?? "d"; let y = M; "$z $y" }',
 '{ let o = X; { defer { let _ = M; }; let _ = o is .Some(_); }; match o { .Some(z) => "$z", .None => "none" } }', 'match X { .Some(z) => match X { .Some(w) => { let y = M; "$z $w $y" }, .None => "?" }, .None => "none" }', '{ let o = X; let o2 = X; let y = M; match o { .Some(z) => match o2 { .Some(w) => "$z $w $y", .None => "?" }, .None => "none" } }']
def go(*a): p = subprocess.run([B, *a], cwd=D, capture_output=True, text=True, errors='replace', env=dict(os.environ, NO_COLOR='1')); return p.returncode, p.stdout, p.stderr
def sub(e, pl, m): return re.sub(r'\bX\b', lambda _: WRAP[MODE] % pl, re.sub(r'\bM\b', m, e))
def main():
    shutil.rmtree(D, ignore_errors=True); os.makedirs(D); open(D + '/package.blood', 'w').write('Package { name: "lm", entry: "lm.main" }\n'); FS = {}; tpl = {}
    for pl, (var, ty, ms) in (OPT if MODE == 'get' else PL).items():
        show = '' if var in 'mb' else '$' + var
        for e in OPTS if ty == 'O' else ANY + BY[ty] + (KNOWN.get(ty, []) if '--known' in sys.argv else []):
            for m in ms: k = len(FS); tpl[k] = e; FS[k] = f'fn f{k}() -> str {{ {DECL[var]}; let r = {sub(e, pl, m)}; "$r | {show}" }}'
    total = len(FS); why = {}
    def write(): open(D + '/main.blood', 'w').write(HEAD + '\n'.join(FS.values()) + '\n\npub fn main() needs { std.sys.Stdio } fails { std.sys.IoError } {\n' + ''.join(f'    std.sys.Stdio.write_out("{k} ${{f{k}()}}\\n")?\n' for k in FS) + '}\n')
    for _ in range(40):
        write(); rc, o, er = go('check', '--all-errors'); er += o; at = {HEAD.count('\n') + 1 + i: k for i, k in enumerate(FS)}
        bad = {at[int(l)]: msg for msg, l in re.findall(r'^\[\w+\] (.*) at main\.blood:(\d+):', er, re.M) if int(l) in at}
        if not bad: break
        for k in [k for k in bad if 'syntax_error' in bad[k]]: print('bad template:', tpl[k], '|', bad[k][:120]); bad.update({j: bad[k] for j in FS if tpl[j] == tpl[k]})
        for k, msg in bad.items(): why[re.sub(r'`[^`]*`', '`..`', msg)[:70]] = why.get(re.sub(r'`[^`]*`', '`..`', msg)[:70], 0) + 1; del FS[k]
    if rc: sys.exit('still refused:\n' + er[:1500])
    blocked = {}
    while True:   # one invalid rewrite stops lint --fix for the whole package: set those programs aside
        src = open(D + '/main.blood').read(); l = go('lint', '--fix'); at = {HEAD.count('\n') + 1 + i: k for i, k in enumerate(FS)}
        bad = {at[int(n)]: m for m, n in re.findall(r'^\[\w+\] rejected (.*) at main\.blood:(\d+):', l[1] + l[2], re.M) if int(n) in at} if open(D + '/main.blood').read() == src else {}
        if not bad: break
        for k in bad: blocked[k] = (FS.pop(k), bad[k]); 
        write()
    print(len(blocked), 'programs where the rewrite does not compile, so lint --fix writes nothing'); seen = set()
    for k, (f, m) in blocked.items():
        if tpl[k] not in seen: seen.add(tpl[k]); print('   ', f[:210], '\n      ', m[:200])
    new = open(D + '/main.blood').read(); open(D + '/main.blood', 'w').write(src); before = go('run', 'lm.main'); open(D + '/main.blood', 'w').write(new); after = go('run', 'lm.main'); sn, nn = src.split('\n'), new.split('\n')
    A = dict(x.split(' ', 1) for x in before[1].split('\n') if x); Z = dict(x.split(' ', 1) for x in after[1].split('\n') if x)
    print(f'{total} programs, {len(FS)} compile, {sum(x != y for x, y in zip(sn, nn))} edited, before rc={before[0]} {len(A)} results, after rc={after[0]} {len(Z)} results'); print('refused:', sorted(why.items(), key=lambda x: -x[1])[:8])
    if not A or not Z: print(before[2][:800], '\n', after[2][:1500], '\n', (l[1] + l[2])[-600:])
    bad = [k for k in A if Z and A[k] != Z.get(k)]; print(len(bad), 'results changed')
    for k in bad: i = HEAD.count('\n') + list(FS).index(int(k)); print('  ', sn[i][:230], '\n     ->', nn[i][nn[i].index('let r'):][:200], '\n     before', A[k], '\n     after ', Z.get(k))
if __name__ == '__main__': main()
