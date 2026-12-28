import sys, random, subprocess, time, collections
REF = sys.argv[5]
seed, secs, binp, mode = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3], sys.argv[4]
R = random.Random(seed); C = R.choice
def run(b, sql):
    try: p = subprocess.run([b] + (['-separator', '\t', '-escape', 'off'] if b == REF else []) + [':memory:', sql], capture_output=True, timeout=10)
    except subprocess.TimeoutExpired: return ('TIMEOUT', b'', b'')
    return (p.returncode, p.stdout, p.stderr)
lits = ['0', '1', '-1', '2', '10', 'NULL', '1.5', '-0.5', '1e3', "''", "'a'", "'A'", "'abc'", "'10'", "' 7 '", "'1.5x'", "'é'", "x'61'", "x''", '9223372036854775807', '-9223372036854775808', '0.1', "'2024-02-29'", "'%a_'", '3.0', "'-0'"]
def expr(d, cols):
    if d <= 0 or R.random() < .2: return C(cols) if cols and R.random() < .6 else C(lits)
    e = lambda: expr(d - 1, cols); k = R.randrange(16)
    if k < 3: return f"({e()} {C(['+', '-', '*', '/', '%', '||', '&', '|', '<<', '>>'])} {e()})"
    if k < 6: return f"({e()} {C(['=', '<', '<=', '>', '>=', '<>', 'IS', 'IS NOT'])} {e()})"
    if k == 6: return f"({e()} {C(['AND', 'OR'])} {e()})"
    if k == 7: return f"({C(['NOT', '-', '+', '~'])} {e()})"
    if k == 8: return f"CASE WHEN {e()} THEN {e()} ELSE {e()} END"
    if k == 9: return f"CASE {e()} WHEN {e()} THEN {e()} END"
    if k == 10: return f"CAST({e()} AS {C(['INTEGER', 'REAL', 'TEXT', 'NUMERIC', 'BLOB'])})"
    if k == 11: return f"({e()} {C(['', 'NOT '])}BETWEEN {e()} AND {e()})"
    if k == 12: return f"({e()} {C(['', 'NOT '])}IN ({e()}, {e()}, {e()}))"
    if k == 13: return f"({e()} {C(['LIKE', 'NOT LIKE', 'GLOB'])} {e()})"
    if k == 14: return f"({e()} COLLATE {C(['NOCASE', 'BINARY', 'RTRIM'])} {C(['=', '<', '>'])} {e()})"
    f = C(['abs/1', 'length/1', 'upper/1', 'lower/1', 'substr/2', 'substr/3', 'instr/2', 'trim/1', 'ltrim/2', 'rtrim/2', 'replace/3', 'round/1', 'round/2', 'coalesce/2', 'ifnull/2', 'nullif/2', 'min/2', 'max/3', 'hex/1', 'quote/1', 'typeof/1', 'unicode/1', 'sign/1', 'iif/3', 'octet_length/1', 'concat/2', 'concat_ws/3', 'printf_/1', 'date_/1', 'strf_/1', 'unhex/1'])
    n, a = f.split('/'); a = int(a)
    if n == 'printf_': return f"printf({C(['%d', '%5.2f', '%s', '%x', '%05d', '%-6s|', '%q', '%Q', '%,d', '%e', '%g', '%+d', '%c', '%o', '%.3s'])!r}, {e()})"
    if n == 'date_': return f"{C(['date', 'time', 'datetime', 'julianday', 'unixepoch'])}({e()}, {C(['+1 month', '-1 day', 'start of month', 'weekday 0', '+1.5 hours', 'start of year', '-13 months', 'unixepoch', '+00:30', 'subsec', 'floor', 'ceiling'])!r})"
    if n == 'strf_': return f"strftime({C(['%Y-%m-%d', '%j', '%W', '%w', '%s', '%H:%M:%f', '%J', '%G-%V', '%u', '%I %p', '%e', '%U'])!r}, {e()})"
    return f"{n}({', '.join(e() for _ in range(a))})"
def table(name):
    ts = [C(['INTEGER', 'TEXT', 'REAL', 'NUMERIC', 'BLOB', '', 'TEXT COLLATE NOCASE']) for _ in range(3)]
    s = f"CREATE TABLE {name}(id INTEGER PRIMARY KEY, a {ts[0]}, b {ts[1]}, c {ts[2]});"
    rows = [f"({i}, {C(lits)}, {C(lits)}, {C(lits)})" for i in range(1, R.randint(2, 12))]
    s += f"INSERT INTO {name} VALUES {', '.join(rows)};"
    if R.random() < .6: s += f"CREATE {C(['', '', 'UNIQUE '])}INDEX i{name} ON {name}({', '.join(R.sample(['a', 'b DESC', 'c', 'b', 'id'], R.randint(1, 2)))});".replace('UNIQUE ', '')
    return s
q = lambda e: f"quote({e})"
def more():
    E1 = ['a', 'b', 'c', 'id']; w = lambda c=E1, d=1: expr(d, c); allq = 'SELECT id, quote(a), quote(b), quote(c) FROM t ORDER BY id'; k = R.randrange(12); D = C(['2024-01-31', '2023-12-31 23:59:59', '2000-02-29', '1969-07-20 20:17:40.123', '2024-12-30', '2460000.5', '0000-01-01', '9999-12-31']); M = lambda: C(['+1 month', '-1 month', '+1 year', 'weekday 1', 'weekday 0', 'start of month', 'start of year', 'start of day', '+36 hours', '-90 minutes', '+0.5 days', '+00-01-01', '-0001-02-03 04:05', 'floor', 'ceiling', 'subsec', '+1000 seconds'])
    J = C(['{"a":[1,2.5,{"b":null}],"c":"x"}', '[1,[2,3],"4",true]', '{"a b":1,"a.b":2,"":3}', '"s"', '3', 'null', '[]', "{a:1,'b':0x1F}", '[1,2,', '{"a":1,"a":2}', '["\\u00e9","\\n"]']).replace("'", "''"); pth = lambda: C(['$', '$.a', '$.a[0]', '$[1]', '$[#-1]', '$.a[2].b', '$."a b"', '$.zz', '$[1][0]', '$[#]', '$.c'])
    if k == 0: return f"CREATE VIEW v AS SELECT {w()} AS p, id, a FROM t WHERE {w()}; SELECT quote(p), id FROM v WHERE {expr(1, ['p', 'a', 'id'])} ORDER BY id; DROP VIEW v"
    if k == 1: return f"INSERT INTO t(id, a, b, c) VALUES({R.randint(1, 5)}, {w([])}, {w([])}, 1), ({R.randint(1, 5)}, 1, 2, {w([])}) ON CONFLICT(id) DO UPDATE SET {C('abc')} = {expr(1, ['excluded.a', 'excluded.b', 't.c', 't.id'])}{C(['', ' WHERE ' + expr(1, ['excluded.a', 't.b'])])}; {allq}"
    if k == 2: return f"CREATE TABLE lg(n INTEGER PRIMARY KEY, x); CREATE TRIGGER tr {C(['AFTER', 'BEFORE'])} {C(['UPDATE', 'DELETE'])} ON t WHEN {expr(1, ['old.a', 'old.b', 'old.id'])} BEGIN INSERT INTO lg(x) VALUES({expr(1, ['old.a', 'old.c'])}); END; UPDATE t SET a = {w()}; DELETE FROM t WHERE {w()}; SELECT n, quote(x) FROM lg ORDER BY n; {allq}; DROP TRIGGER tr; DROP TABLE lg"
    if k == 3: return f"WITH z(p, q) AS (SELECT {w()}, id FROM t WHERE {w()}) SELECT quote(p), q FROM z {C(['', 'JOIN u ON u.id = z.q', 'LEFT JOIN u ON u.a = z.p'])} WHERE {expr(1, ['p', 'q'])} ORDER BY q"
    if k in (4, 5): return f"SELECT quote({C(['date', 'datetime', 'time', 'julianday', 'unixepoch'])}('{D}', {', '.join(repr(M()) for _ in range(R.randint(0, 3)))})), quote(strftime('{C(['%Y %j %W %U %V %G', '%s %J', '%f %H %I %l %p %P', '%d %e %u %w', '%F %T %R'])}', '{D}', '{M()}')), quote(timediff('{D}', '{C(['2024-02-29', '1999-12-31 12:00', '2025-03-01'])}'))".replace(', )', ')')
    if k in (6, 7): return f"SELECT quote(json_extract('{J}', '{pth()}')), quote('{J}' -> '{pth()}'), quote('{J}' ->> '{pth()}')" if k == 6 else f"SELECT quote({C(['json_type', 'json_array_length', 'json_remove', 'json_valid_', 'json_quote_'])}('{J}', '{pth()}')), quote({C(['json_set', 'json_insert', 'json_replace'])}('{J}', '{pth()}', {w([])}))".replace("json_valid_(", "json_valid(").replace("json_quote_('" + J + "', ", "json_quote(")
    if k == 8: return f"SELECT key, quote(value), type, quote(atom), fullkey, path FROM {C(['json_each', 'json_tree'])}('{J}'{C(['', ', ' + repr(pth())])})"
    if k == 9: return f"{C(['INSERT', 'REPLACE', 'INSERT OR IGNORE'])} INTO t SELECT id + {R.randint(0, 3)}, {expr(1, ['u.a', 'u.b'])}, b, c FROM u WHERE {expr(1, ['u.a', 'u.id'])}; {allq}; SELECT changes()"
    if k == 10: return f"SELECT t.id, (SELECT quote({C(['max', 'min', 'count', 'sum'])}(u.{C('abc')})) FROM u WHERE u.id {C(['=', '<', '>'])} t.id) FROM t WHERE {C(['EXISTS', 'NOT EXISTS'])} (SELECT 1 FROM u WHERE u.{C('abc')} = t.{C('abc')}) ORDER BY t.id"
    return f"DELETE FROM t WHERE {w()} RETURNING id, quote({w()}); ALTER TABLE t ADD COLUMN d {C(['INTEGER', 'TEXT', 'REAL'])} DEFAULT {C(['5', '1.0', chr(39) + '7' + chr(39), 'NULL', '-0.0'])}; SELECT id, quote(d), typeof(d) FROM t ORDER BY id; UPDATE t SET d = {w()} RETURNING quote(d)"
def query():
    if mode == 'more': return table('t') + table('u'), more() + ';'
    if mode == 'expr': return '', 'SELECT ' + ', '.join(q(expr(R.randint(1, 3), [])) for _ in range(3)) + ';'
    s = table('t') + table('u'); T = ['t.id', 't.a', 't.b', 't.c']; U = ['u.id', 'u.a', 'u.b', 'u.c']; k = R.randrange(9); w = lambda c, d=2: expr(d, c)
    if k == 0: x = f"SELECT {q(w(T))}, t.id FROM t WHERE {w(T)} ORDER BY {w(T, 1)} {C(['', 'DESC', 'ASC NULLS LAST', 'DESC NULLS FIRST'])}, t.id LIMIT {R.randint(0, 8)} OFFSET {R.randint(0, 3)}"
    elif k == 1: x = f"SELECT t.id, u.id FROM t {C(['JOIN', 'LEFT JOIN'])} u ON {C(T)} {C(['=', '=', '<', 'IS'])} {C(U)} WHERE {w(T + U)} ORDER BY t.id, u.id"
    elif k == 2: x = f"SELECT count(*), {q('sum(t.id)')}, {q('min(' + w(T, 1) + ')')}, {q('max(t.b)')}, {q('total(t.c)')} FROM t GROUP BY {C(T)} HAVING {w(['count(*)', 'max(t.a)', 'sum(t.id)'], 1)} ORDER BY min(t.id)"
    elif k == 3: x = f"SELECT t.id, {q('%s(%s) OVER (%s ORDER BY t.id %s)' % (C(['sum', 'count', 'max', 'first_value', 'last_value', 'group_concat']), C(T), C(['', 'PARTITION BY t.a', 'PARTITION BY t.b']), C(['', 'ROWS BETWEEN 1 PRECEDING AND 1 FOLLOWING', 'DESC'])))}, rank() OVER (ORDER BY {C(T)}) FROM t ORDER BY t.id"
    elif k == 4: x = f"SELECT {q(C(T))} FROM t {C(['UNION', 'UNION ALL', 'INTERSECT', 'EXCEPT'])} SELECT {q(C(U))} FROM u ORDER BY 1"
    elif k == 5: x = f"SELECT t.id FROM t WHERE {C(T)} {C(['IN', 'NOT IN'])} (SELECT {C(U)} FROM u WHERE {w(U, 1)}) ORDER BY t.id"
    elif k == 6: x = f"SELECT t.id FROM t WHERE {C(T)} {C(['=', '<', '>', '>=', '<=', 'IS', 'LIKE'])} {C(lits)} {C(['AND', 'OR'])} {C(T)} {C(['=', '<', '>', 'IS'])} {C(lits)} ORDER BY t.id"
    elif k == 7: x = f"UPDATE t SET {C('abc')} = {w(['a', 'b', 'c', 'id'])} WHERE {w(['a', 'b', 'c', 'id'], 1)}; DELETE FROM t WHERE {w(['a', 'b', 'c', 'id'], 1)}; SELECT id, quote(a), quote(b), quote(c) FROM t ORDER BY id"
    else: x = f"SELECT count(DISTINCT {C(T)}), {q('avg(' + C(T) + ')')}, {q('sum(' + C(T) + ') FILTER (WHERE ' + w(T, 1) + ')')} FROM t WHERE {w(T, 1)}"
    return s, x + ';'
end = time.time() + secs; n = ok = ref = 0; diffs = []; refs = {}; SEP = "SELECT '~#~';"
def cmpone(s, x):
    global ok, ref
    b = run(REF, s + x); a = run(binp, s + x)
    if a[0] == 'TIMEOUT' or (isinstance(a[0], int) and (a[0] < 0 or a[0] > 2)): diffs.append(('CRASH', s, x, a, b)); return
    if b[0] != 0:
        if a[0] == 0 and b'integer overflow' not in b[2]: diffs.append(('ACCEPTS', s, x, a, b))   # SQLite may calculate a part that isn't needed
        return
    if a[0] != 0:
        ref += 1; m = ''.join(c for c in a[2].decode(errors='replace').strip()[:110] if not c.isdigit())
        o = refs.setdefault(m, [0, s + x]); o[0] += 1
        if len(s + x) < len(o[1]): o[1] = s + x
        return
    if a[1] == b[1]: ok += 1
    else: diffs.append(('DIFF', s, x, a, b))
while time.time() < end:
    s = query()[0]; xs = []
    st = R.getstate()
    for _ in range(15):
        x = query()[1]
        xs.append(x)
    n += len(xs); full = s + SEP.join('BEGIN;' + x + 'ROLLBACK;' for x in xs)
    b = run(REF, full); a = run(binp, full)
    if a[0] == 0 and b[0] == 0:
        if a[1] == b[1]: ok += len(xs); continue
        pa, pb = a[1].split(b'~#~\n'), b[1].split(b'~#~\n')
        if len(pa) == len(pb) == len(xs):
            for x, u, v in zip(xs, pa, pb):
                if u == v: ok += 1
                else: cmpone(s, x)
            continue
    for x in xs: cmpone(s, x)
print(mode, 'seed', seed, 'queries', n, 'equal', ok, 'refused', ref, 'kinds', dict(collections.Counter(d[0] for d in diffs)))
for m, (c, e) in sorted(refs.items(), key=lambda t: -t[1][0])[:7]: print('  REFUSED', c, m, '\n     e.g.', e[-330:])
diffs.sort(key=lambda d: (['CRASH', 'DIFF', 'ACCEPTS'].index(d[0]), len(d[1]) + len(d[2])))
for d in diffs[:7]: print(d[0], (d[1] + d[2])[:900], '\n   blood :', (d[3][1] + d[3][2])[:200], '\n   sqlite:', (d[4][1] + d[4][2])[:200])
