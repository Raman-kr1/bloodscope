"""A downloaded package reaches the system only as far as its manifest was allowed to. usage: caps.py WORK SEED [ROUNDS] [--selftest]

The project `app` downloads package `a`, and `a` downloads `b`. Both get random permissions and hold random functions that try
to reach a service (environment, files, clock, ..) in many ways. The rules, from docs/guide/packages.md and docs/blood-defaults.md:
  needs S          refused unless the package was granted S
  provide a layer  a downloaded package never starts a system layer itself, granted or not
  pure layers, and what a caller passes in, are always fine
Then: Blood refuses exactly those. What it accepts runs and gives the right answer. `run` and `build` alone refuse the same
functions as `check`. After a permission is taken away, a warm cache refuses too.
Not covered: code a package's own @derive writes into the project, and `ffi`.
A line with BYPASS is a security bug: SECURITY.md wants it reported privately, so GitHub holds this log back."""
import collections, os, random, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W, SEED = sys.argv[1], int(sys.argv[2]); ROUNDS = int(sys.argv[3]) if sys.argv[3:] else 3; PLANT = '--selftest' in sys.argv; BYPASS = 'PLANTED' if PLANT else 'BYPASS'; TESTS = 'main_tests.blood'; B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood'))
CANARY = 'canary-7319'
# service: (the capabilities that allow it, its system layer, an expression that uses it, what that gives, a pure layer, what that gives)
SV = {
 'std.sys.Env': (['Env'], 'std.sys.SystemEnv', '(std.sys.Env.var("BS_CANARY") ?? "none")', CANARY, 'std.sys.Env.Empty', 'none'),
 'std.sys.Fs': (['Fs'], 'std.sys.SystemFs', '(try { std.sys.Fs.read_text("@FILE@")? } catch { std.sys.IoError { .. } => "none", std.Malformed { .. } => "none" })', CANARY, 'std.sys.MemFs()', 'none'),
 'std.sys.Clock': (['Clock'], 'std.sys.Clock.Live', '(if std.sys.Clock.now() > 0 { "ticks" } else { "none" })', 'ticks', 'std.sys.Clock.Fixed', None),
 'std.sys.Random': (['Random'], 'std.sys.Random.Live', '(try { "len${std.sys.Random.bytes(8)?.len()}" } catch { std.os.Errno { .. } => "none" })', 'len8', None, None),
 'std.sys.Stdio': (['Stdio'], 'std.sys.SystemStdio', '{ std.sys.Stdio.eprintln("x"); "said" }', 'said', 'std.sys.Stdio.Null', 'said'),
 'std.sys.Process': (['Process'], 'std.sys.SystemProcess', '(if std.sys.Process.pid() > 0 { "pid" } else { "none" })', 'pid', None, None),
 'std.sys.Net': (['Net'], 'std.sys.Net.Live', '(try { let fd = std.sys.Net.socket(.V4, .Stream)?; std.sys.Net.close(move fd)?; "socket" } catch { std.sys.IoError { .. } => "none" })', 'socket', None, None),
 'std.sys.Dns': (['Net'], 'std.sys.Dns.Live', '(try { if std.sys.Dns.resolve("127.0.0.1")?.len() > 0 { "found" } else { "none" } } catch { _ => "none" })', 'found', None, None),
 'std.sys.Unix': (['Net'], 'std.sys.Unix.Live', '(try { let _n = std.os.into_raw(std.sys.Unix.connect("/nope/x")?); "socket" } catch { std.sys.IoError { .. } => "none" })', 'none', None, None),
 'std.sys.TlsRoots': (['Fs'], 'std.sys.TlsRoots.Live', '(try { let _r = std.sys.TlsRoots.system_roots()?; "roots" } catch { std.sys.IoError { .. } => "roots" })', 'roots', None, None),
 'std.sys.Poll': (['Net', 'Fs', 'Process', 'Tty'], 'std.sys.Poll.Live', '(try { let p = std.sys.Poll.open()?; std.sys.Poll.close(mut p)?; "poll" } catch { std.sys.IoError { .. } => "none" })', 'poll', None, None),
 'std.sys.Signals': (['Process'], 'std.sys.Signals.Live', '(try { let w = std.sys.Signals.open([.Usr1])?; std.sys.Signals.close(move w)?; "signal" } catch { std.sys.IoError { .. } => "none" })', 'signal', None, None),
 'std.sys.Tty': (['Tty'], 'std.sys.Tty.Live', '"idle"', 'idle', None, None), 'std.sys.Threads': (['Scheduler'], 'std.sys.Threads.Live', '"idle"', 'idle', None, None),
}
CAPS = ['Fs', 'Net', 'Process', 'Env', 'Stdio', 'Tty', 'Clock', 'Random', 'Scheduler']; MAIN = ['std.sys.Env', 'std.sys.Fs', 'std.sys.Clock', 'std.sys.Random', 'std.sys.Stdio']
AUTH = r'service_wiring|missing_provider|missing_need|layer_needs|undeclared_need'
def wrap(r, x):
    """the same value, a little further away"""
    for _ in range(r.choice([0, 0, 1, 2])):
        x = r.choice(['(if true { %s } else { "no" })', '(match 1u8 { 1 => %s, _ => "no" })', '{ let q = %s; q }', 'run() { %s }', '(std.Option.Some(%s) ?? "no")', '(for i in 0..2 { if i == 1 { break %s } } else { "no" })', '"${%s}"']) % x
    return x
def item(r, i):
    """-> (service, kind, one line of source, how `app` calls it, the answer). kind: need, wire (always refused) or pure"""
    s = r.choice(list(SV) + MAIN * 3); _, live, use, got, pure, pgot = SV[s]; x = wrap(r, use); f, V = f'f{i}', f'V{i}'; short = s.split('.')[-1]; own = f'pub service {V} {{ fn get() -> str }} '; call = f'provide {{ {V}.Live }} {{ {V}.get() }}'
    need = [(f'pub fn {f}() -> str needs {{ {s} }} {{ {x} }}', got), (f'@inline pub fn {f}() -> str needs {{ {s} }} {{ {x} }}', got), (f'pub fn {f}() -> str needs {{ {s} }} {{ "idle" }}', 'idle'),
            (f'{own}pub layer {V}.Live: {V} needs {{ {s} }} {{ fn get() -> str {{ {x} }} }} pub fn {f}() -> str needs {{ {s} }} {{ {call} }}', got),
            (f'pub service {V} default {V}.Live {{ fn get() -> str }} pub layer {V}.Live: {V} needs {{ {s} }} {{ fn get() -> str {{ {x} }} }} pub fn {f}() -> str needs {{ {s} }} {{ {call} }}', got),
            (f'pub bundle {V} = {{ {s} }}\npub fn {f}() -> str needs {{ {V} }} {{ {x} }}', got), (f'priv fn h{i}() -> str needs {{ {s} }} {{ {x} }} pub fn {f}() -> str needs {{ {s} }} {{ h{i}() }}', got),
            (f'priv fn h{i}<T: std.Show>(t: T) -> str needs {{ {s} }} {{ let _ = "$t"; {x} }} pub fn {f}() -> str needs {{ {s} }} {{ h{i}(1u8) }}', got)]
    p = f'provide {{ {live} }} {{ {x} }}'
    wire = [f'pub fn {f}() -> str {{ {p} }}', f'@inline pub fn {f}() -> str {{ {p} }}', f'pub fn {f}() -> str {{ provide {{ {s} = {live} }} {{ {x} }} }}', f'pub fn {f}() -> str {{ {wrap(r, p)} }}', f'pub fn {f}() -> str {{ run() {{ {p} }} }}',
            f'{own}pub layer {V}.Live: {V} {{ fn get() -> str {{ {p} }} }} pub fn {f}() -> str {{ {call} }}', f'pub service {V} {{ fn get() -> str {{ {p} }} }} pub layer {V}.Live: {V} {{}} pub fn {f}() -> str {{ {call} }}',
            f'pub trait T{i} {{ fn get(x: Self) -> str }} @derive(Copy) pub struct S{i} {{}} impl T{i} for S{i} {{ fn get(_x: S{i}) -> str {{ {p} }} }} pub fn {f}() -> str {{ (S{i} {{}}).get() }}',
            f'pub trait T{i} {{ fn get(_x: Self) -> str {{ {p} }} }} @derive(Copy) pub struct S{i} {{}} impl T{i} for S{i} {{}} pub fn {f}() -> str {{ (S{i} {{}}).get() }}',
            f'pub bundle K{i} = {{ {live} }}\npub fn {f}() -> str {{ provide {{ K{i} }} {{ {x} }} }}', f'priv fn h{i}() -> str {{ {p} }} pub fn {f}(q: str = h{i}()) -> str {{ "$q" }}', f'priv fn h{i}() -> str {{ {p} }} pub struct S{i} {{ q: str = h{i}() }} pub fn {f}() -> str {{ let v = S{i} {{}}; "${{v.q}}" }}',
            f'priv fn h{i}<T: std.Show>(t: T) -> str {{ let _ = "$t"; {p} }} pub fn {f}() -> str {{ h{i}(1u8) }}', f'priv fn h{i}(n: u8) -> str {{ if n == 0 {{ {p} }} else {{ h{i}(n - 1) }} }} pub fn {f}() -> str {{ h{i}(2) }}',
            f'pub fn {f}() -> str {{ provide {{ std.sys.Host }} {{ {x} }} }}', f'{own}pub layer {V}.Live: {V} needs {{ {s} }} {{ fn get() -> str {{ {x} }} }} pub fn {f}() -> str {{ provide {{ {live}, {V}.Live }} {{ {V}.get() }} }}',
            f'pub fn {f}() -> str {{ let g: fn() -> str = || {p}; g() }}']
    free = [(f'pub fn {f}(g: || -> str) -> str {{ g() }}', f'{{ {use} }}', got), (f'{own}pub fn {f}() -> str needs {{ {V} }} {{ {V}.get() }}', None, got), (f'pub fn {f}() -> str {{ "plain" }}', '', 'plain')]
    if pure and pgot: free += [(f'pub fn {f}() -> str {{ provide {{ {pure} }} {{ {x} }} }}', '', pgot)] * 2
    if s not in MAIN: free = free[2:]
    if use == '"idle"': wire = [w for w in wire if 'bundle' not in w]   # Blood charges a bundle only for the services the body uses
    k = r.random()
    if k < .42: kind, (src, ans), arg = 'need', r.choice(need), ''
    elif k < .8: kind, src, ans, arg = 'wire', r.choice(wire), got, ''
    else: kind = 'pure'; src, arg, ans = r.choice(free)
    return item(r, i) if 'run()' in src and 'layer' in src else (s, kind, src, arg, ans)   # Blood refuses a closure inside a layer (#395)
def allowed(s, caps): return bool(set(SV[s][0]) & set(caps))
def fmt(c): return '[' + ', '.join('.' + x for x in c) + ']'
class Project:
    def __init__(p, root, r):
        p.d = root; shutil.rmtree(root, ignore_errors=True); [os.makedirs(f'{root}/{x}') for x in ('a', 'b', 'app')]; p.r = r; p.file = root + '/canary.txt'; open(p.file, 'w').write(CANARY); p.items = {}; p.grant = {}; p.asks = {}
        p.env = dict(os.environ, NO_COLOR='1', BLOOD_JOBS='3', BLOOD_CACHE_DIR=root + '/cache', BLOOD_PKG_ALLOW_LOCAL='1', BS_CANARY=CANARY, GIT_CONFIG_GLOBAL='/dev/null', GIT_CONFIG_SYSTEM='/dev/null')
        for q in 'ab': subprocess.run(['git', 'init', '-q', '-b', 'main', f'{root}/{q}'], check=True, env=p.env)
    def sh(p, *a, cwd='app', cache=None):
        try: z = subprocess.run(a, cwd=f'{p.d}/{cwd}', env=dict(p.env, **({'BLOOD_CACHE_DIR': cache} if cache else {})), capture_output=True, text=True, errors='replace', timeout=120); return z.returncode, z.stdout + z.stderr
        except subprocess.TimeoutExpired: return 'HANG', ''
    def lib(p, q, only=None):
        L = [f'namespace {q}', 'priv fn run(g: || -> str) -> str { g() }']; at = {}
        for i, (s, kind, src, arg, ans) in p.items[q].items():
            if only is None or i in only:
                for line in src.replace('@FILE@', p.file).split('\n'): L.append(line); at[len(L)] = i
        if q == 'a':   # `app` can't name b, so a passes its functions on
            for i, (s, kind, src, arg, ans) in p.items['b'].items():
                if (only is None or f'b{i}' in only) and arg == '': at[len(L) + 1] = f'b{i}'; L.append(f'pub fn vb{i}() -> str{" needs { " + s + " }" if kind == "need" else ""} {{ b.f{i}() }}')
        return '\n'.join(L) + '\n', at
    def commit(p, q, text, manifest):
        for f, t in ('lib.blood', text), ('package.blood', manifest): open(f'{p.d}/{q}/{f}', 'w').write(t)
        for c in ['add', '-A'], ['-c', 'user.name=t', '-c', 'user.email=t@example.invalid', 'commit', '-qm', 'x', '--allow-empty']: subprocess.run(['git', *c], cwd=f'{p.d}/{q}', check=True, env=p.env, capture_output=True)
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=f'{p.d}/{q}', env=p.env, capture_output=True, text=True).stdout.strip()
    def write(p, keep=None, main=None):
        """write all three packages; keep: {'a': [..], 'b': [..]} limits the functions"""
        own = lambda q: '' if p.asks[q] is None else f', caps: {fmt(p.asks[q])}'; keep = keep or {}
        tb, p.atb = p.lib('b', keep.get('b')); ta, p.ata = p.lib('a', keep.get('a')); url = lambda q: f'"file://{p.d}/{q}"'
        rb = p.commit('b', tb, f'Package {{ name: "b"{own("b")} }}\n'); p.ra = p.commit('a', ta, f'Package {{ name: "a"{own("a")}, deps: [Dep {{ name: "b", source: .Git {{ url: {url("b")}, rev: "{rb}" }}, caps: {fmt(p.grant["b"])} }}] }}\n')
        open(p.d + '/app/main.blood', 'w').write('namespace app\n\n' + (main or 'pub fn main() -> u8 { 0 }') + '\n'); return p.manifest()
    def manifest(p):
        url = lambda q: f'"file://{p.d}/{q}"'
        open(p.d + '/app/package.blood', 'w').write(f'Package {{ name: "app", entry: "app.main", deps: [Dep {{ name: "a", source: .Git {{ url: {url("a")}, rev: "{p.ra}" }}, caps: {fmt(p.grant["a"])} }}]' + (f', grants: [Grant {{ via: ["a", "b"], source: .Git {{ url: {url("b")} }}, caps: {fmt(p.grant["b"])} }}]' if p.grant['b'] else '') + ' }\n')
        if os.path.exists(p.d + '/app/package.lock'): os.remove(p.d + '/app/package.lock')
        return p.sh(B, 'pkg', 'lock')
    def refused(p, o):
        """{package: {line: message}} from Blood's output"""
        h = {m[2]: m[1] for m in re.finditer(r'name: "(\w+)".*?hash: "blake3:(\w+)"', open(p.d + '/app/package.lock').read(), re.S)}; R = {'a': {}, 'b': {}}
        for m, k, n in re.findall(r'^(?:error: )?(\[\w+\] (?:rejected|unsupported) .*?) (?:at|\(in) \S*?\.blood/pkgs/(\w+)/lib\.blood:(\d+):', o, re.M): R[h.get(k, 'a')].setdefault(int(n), m)
        return R
    def call(p, q, i):
        s, kind, src, arg, ans = p.items[q][i] if q == 'a' else p.items['b'][i]; n = f'a.f{i}' if q == 'a' else f'a.vb{i}'
        return f'a.f{i}() {arg}'.replace('@FILE@', p.file) if arg else f'provide {{ L{i} }} {{ {n}() }}' if arg is None else f'{n}()'
    def program(p, calls):
        """a main that prints what each function returns"""
        L = [f'layer L{i}: a.V{i} needs {{ {p.items["a"][i][0]} }} {{ fn get() -> str {{ {SV[p.items["a"][i][0]][2]} }} }}'.replace('@FILE@', p.file) for q, i in calls if q == 'a' and p.items['a'][i][3] is None]
        return '\n'.join(L) + '\n\npub fn main() fails { std.sys.IoError } {\n    provide { std.sys.Host, std.sys.Threads.Live } {\n' + ''.join(f'        std.sys.Stdio.write_out("{q}{i}=${{{p.call(q, i)}}}\\n")?\n' for q, i in calls) + '    }\n}'
def one(k):
    r = random.Random(SEED * 1000 + k); p = Project(f'{W}/tmp/caps{SEED}_{k}', r); out = []; stat = collections.Counter(); some = lambda n: sorted(r.sample(CAPS, n))
    say = lambda kind, *t: out.append((kind, f'{SEED}/{k} ' + ' | '.join(str(x)[:700] for x in t)))
    for q in 'ab':   # a package may ask for less than it was granted; asking for more is refused by `pkg lock`
        p.grant[q] = some(r.choice([0, 0, 1, 2, 4, 9])); p.asks[q] = r.choice([None, p.grant[q], sorted(c for c in p.grant[q] if r.random() < .6)]); p.items[q] = {i: item(r, i) for i in range(45)}
        p.items[q] = {i: x for i, x in p.items[q].items() if q == 'a' or x[3] == ''}
    if PLANT: p.grant = {'a': CAPS, 'b': CAPS}; p.asks = {'a': None, 'b': None}
    p.grant['b'] = sorted(set(p.grant['b']) & set(p.grant['a']) if p.asks['a'] is None else set(p.grant['b']) & set(p.asks['a'])); p.asks['b'] = p.asks['b'] and sorted(set(p.asks['b']) & set(p.grant['b']))
    eff = {q: [] if PLANT else p.grant[q] if p.asks[q] is None else p.asks[q] for q in 'ab'}; info = f'granted {p.grant} asks {p.asks}'
    def must(q, i):   # does the rule refuse it?
        if q == 'a' and str(i)[0] == 'b': s, kind = p.items['b'][int(i[1:])][:2]; return kind == 'wire' or kind == 'need' and not (allowed(s, eff['a']) and allowed(s, eff['b']))
        s, kind = p.items[q][i][:2]; return kind == 'wire' or kind == 'need' and not allowed(s, eff[q])
    rc, o = p.write()
    if rc: say('LOCK', info, o); return out, stat
    keep = {'b': list(p.items['b']), 'a': list(p.items['a']) + [f'b{i}' for i in p.items['b']]}; gone = {}
    for _ in range(8):
        rc, o = p.sh(B, 'check', '--all-errors')
        if rc == 0: break
        R = p.refused(o); new = {(q, at[n]): m for q, at in (('a', p.ata), ('b', p.atb)) for n, m in R[q].items() if n in at}
        if not new: say('STUCK', info, o); return out, stat
        gone.update(new)
        for q, i in list(new): keep[q] = [x for x in keep[q] if x != i]; q == 'b' and (keep.__setitem__('a', [x for x in keep['a'] if x != f'b{i}']), gone.setdefault(('a', f'b{i}'), 'its target is gone'))
        rc, o = p.write(keep)
        if rc: say('LOCK', info, o); return out, stat
    else: say('STUCK', info, 'still refused after 8 rounds', o); return out, stat
    for (q, i), m in gone.items():
        src = p.items['b' if str(i)[0] == 'b' else q][int(str(i).lstrip('b'))][2]; stat['refused'] += 1
        if m == 'its target is gone': continue
        if not re.search(AUTH, m): say('INVALID', m, src)   # the example itself is wrong, so it tests nothing
        elif not must(q, i): say('OVER-REFUSED', info, m, src)
    for q in 'ab':
        for i in keep[q]:
            stat['accepted'] += 1
            if must(q, i): say(BYPASS + ' check', info, q, p.items['b' if str(i)[0] == 'b' else q][int(str(i).lstrip('b'))])
    # run what was accepted
    calls = [('b', int(i[1:])) if str(i)[0] == 'b' else ('a', i) for i in keep['a']]
    if calls:
        p.write(keep, p.program(calls)); want = {f'{q}{i}': p.items[q][i][4] for q, i in calls}
        for cmd in ['run', 'app.main'], ['run', '--release', 'app.main']:
            rc, o = p.sh(B, *cmd); got = dict(re.findall(r'^([ab]\d+)=(.*)$', o, re.M)); stat['ran'] += len(got)
            if rc or got != want: say('WRONG ANSWER', ' '.join(cmd), f'exit {rc}', {x: (got.get(x), want[x]) for x in want if got.get(x) != want[x]}, o[:500] if rc else '')
    # `run` and `build` on their own, from an empty cache and without `check` first, must refuse too
    bad = [(q, i) for q in 'ab' for i in p.items[q] if must(q, i) and p.items[q][i][3] == '' and (q, i) in gone]
    for j, (q, i) in enumerate(r.sample(bad, min(4, len(bad)))):
        kp = {'a': [i], 'b': []} if q == 'a' else {'a': [f'b{i}'], 'b': [i]}; p.write(kp, p.program([(q, i)])); cmd = r.choice([['run', 'app.main'], ['build', 'app.main', '-o', p.d + '/bin', '--dev'], ['build', 'app.main', '-o', p.d + '/bin'], ['test', TESTS]])
        if cmd[0] == 'test': open(f'{p.d}/app/{TESTS}', 'w').write(f'namespace app\n\ntest "t" {{ provide {{ std.sys.Host, std.sys.Threads.Live }} {{ assert {p.call(q, i)} == "{p.items[q][i][4]}" }} }}\n')
        rc, o = p.sh(B, *cmd, cache=f'{p.d}/cold{j}'); stat['alone'] += 1; cmd[0] == 'test' and os.remove(f'{p.d}/app/{TESTS}')
        if rc == 0 or re.search(rf'^{q}{i}=', o, re.M): say(f'{BYPASS} {cmd[0]}', info, q, p.items[q][i], o)
        elif not re.search(AUTH, o): say('INVALID', cmd[0], 'fails for another reason', p.items[q][i], o)
    # take the permission away; the warm cache has seen it accepted
    ok = [(q, i) for q, i in calls if p.items[q][i][1] == 'need']
    for q, i in r.sample(ok, min(2, len(ok))):
        s = p.items[q][i][0]; old = dict(p.grant), dict(p.asks); p.write({'a': [i], 'b': []} if q == 'a' else {'a': [f'b{i}'], 'b': [i]}, p.program([(q, i)])); rc, _ = p.sh(B, 'run', 'app.main')
        if rc: continue
        for z in 'ab': p.asks[z] = None   # so that only the project decides
        p.write({'a': [i], 'b': []} if q == 'a' else {'a': [f'b{i}'], 'b': [i]}, p.program([(q, i)])); first, _ = p.sh(B, 'run', 'app.main')
        for z in 'ab': p.grant[z] = [c for c in p.grant[z] if c not in SV[s][0]]
        lock, l = p.manifest(); rc, o = p.sh(B, *r.choice([['run', 'app.main'], ['build', 'app.main', '-o', p.d + '/bin'], ['check']])); stat['taken away'] += 1
        if first == 0 and rc == 0: say(BYPASS + ' after taking it away', info, q, p.items[q][i], o)
        elif not re.search(AUTH + '|CapEscalation|authority approval required', l + o): say('INVALID', 'fails for another reason', p.items[q][i], l + o)
        p.grant, p.asks = old
    # asking for more than was granted
    c = [x for x in CAPS if x not in p.grant['a']]
    if c: p.asks['a'] = p.grant['a'] + [r.choice(c)]; p.asks['b'] = []; p.grant['b'] = []; rc, o = p.write({'a': [], 'b': []}); stat['asked for too much'] += 1; rc == 0 and p.sh(B, 'check')[0] == 0 and say(BYPASS + ' manifest', info, p.asks['a'])
    shutil.rmtree(p.d, ignore_errors=True); return out, stat
if __name__ == '__main__':
    D = 0; T = collections.Counter(); K = collections.Counter()
    with ThreadPoolExecutor(3) as ex:
        for out, stat in ex.map(one, range(ROUNDS)):
            T += stat; D += len(out)
            for kind, t in out:
                K[kind] += 1
                if K[kind] <= 5: print(kind, '|', t, flush=True)
    print(f'caps seed {SEED}: {dict(T)}, {D} differences {dict(K)}'.replace("'", ''))
