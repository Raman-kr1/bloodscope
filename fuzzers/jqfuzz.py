import sys, random, re, subprocess, time, json, collections
seed, secs, bj, jq = int(sys.argv[1]), float(sys.argv[2]), sys.argv[3], sys.argv[4]
GP = 'getpath(["a","b"])'
R = random.Random(seed); C = R.choice
def run(b, f, i):
    try: p = subprocess.run([b, '-c', f], input=i.encode(), capture_output=True, timeout=8); return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired: return 'TIMEOUT', b'', b''
def val(d):
    k = R.randrange(8 if d else 5)
    if k == 0: return C([None, True, False])
    if k in (1, 2): return C([0, 1, -1, 2, 3.5, -0.5, 10, 1e17, 100, 1.1, 1e-5, 1700000000])
    if k in (3, 4): return C(['', 'a', 'b', 'abc', 'a,b', 'é😀', ' x ', '10', '1.50', 'A-b_c', '2024-02-29T10:11:12Z', 'aaa', '\u0001\t"\\', 'YWJj', '[1,2]', 'nan'])
    if k < 7: return [val(d - 1) for _ in range(R.randint(0, 4))]
    return {C(['a', 'b', 'c', 'key', 'value', 'é']): val(d - 1) for _ in range(R.randint(0, 4))}
P0 = ['.', '.[]?', '.a?', '.[0]?', '.[-1]?', '.[1:]?', '.[:-1]?', 'length', 'keys', 'values', 'type', 'add', 'any', 'all', 'flatten', 'floor', 'sqrt', 'tostring', 'tonumber', 'tojson', 'fromjson', 'sort', 'unique', 'group_by(.)', 'min', 'max', 'reverse', 'explode', 'implode', 'ascii_downcase', 'ascii_upcase', 'to_entries', 'from_entries', 'with_entries(.)', 'transpose', 'first', 'last', 'paths', '[paths]', 'leaf_paths', 'tostream', '[tostream]', 'fromstream(tostream)', 'not', 'ascii', '@base64', '@base64d', '@uri', '@urid', '@csv', '@tsv', '@html', '@sh', '@json', '@text', 'abs', 'toarray', 'trim', 'ltrim', 'rtrim', 'isvalid(.a)', 'infinite', 'nan|isnan', 'recurse', '..', 'env|type', 'utf8bytelength', 'todate', 'fromdate', 'gmtime', 'mktime', 'gmtime|mktime', 'round', 'ceil', 'trunc', 'fabs', 'logb', 'significand', 'exp10', 'combinations', 'walk(.)', 'halt_error', 'input_line_number', 'splits(",")', 'ascii(65)', 'tojson|fromjson', 'getpath(["a","b"])', 'have_decnum', '@base32', '@base32d', 'min_by(.a)', 'max_by(.a)', 'unique_by(length)', 'to_entries|from_entries', 'del(.[0]?)', 'del(.a?)', 'delpaths([paths])', 'pick(.a)', 'pick(.[1])', 'debug(1)', 'error', 'add(.[]?)', 'have_literal_numbers', 'ltrimstr("a")', 'rtrimstr("c")', 'trimstr("a")', 'getpath(["a",0])', 'limit(2;.[]?)', 'skip(1;.[]?)', 'nth(1)', 'nth(1;.[]?)', 'until(true;.)', 'indices(1)', 'indices("a")', 'index("a")', 'rindex("a")', 'inside([1,[2]])', 'contains("a")', 'contains({a:1})', 'splits("a")', 'split(",")', 'split("a";null)', 'split("[a-c]";"g")', 'join(",")', 'join(null)', 'test("A";"i")', 'match("a+";"g")', '[match("";"g").offset]', 'capture("(?<x>[a-z])(?<y>\\\\d)?")', 'scan("[a-z]")', 'scan("([a-z])(.)")', 'sub("a";"z")', 'gsub("a";"b\\(.)")', 'gsub("";"-")', 'gsub("(?<l>[a-z])";"<\\(.l)>")', 'strptime("%Y-%m-%dT%H:%M:%SZ")', 'strftime("%A %j %U %e")', 'range(3)', 'range(0;10;3)', 'range(5;0;-2)', 'ltrimstr(1)', 'startswith("a")', 'endswith("c")', 'has("a")', 'has(0)', 'in({"a":1})', 'map(.)', 'map_values(empty)', 'map_values(.,.)', 'bsearch(1)', 'bsearch("a")', 'splits("a+";"g")', 'ascii_downcase|explode', 'getpath(["a"])?', 'limit(0;1,2)', 'first(empty)', 'isempty(.[]?)', 'error(null)', 'tojson|length', '$__loc__', 'input', '[inputs]', 'ascii?', 'modulemeta?', 'getpath([])', 'while(length>1;.[1:])', '[repeat(.;1)]?', 'frexp', 'ldexp(.;2)', 'scalb(.;1)', 'pow(.;2)', 'log2', 'drem(.;3)', 'nearbyint', 'gamma', 'tojson|@json', '@text "v\\(.)"', '@sh "e \\(.)"', '@uri "q=\\(.)"', '@csv "\\([1,"a"])"']
P0 = [p for p in P0 if p not in ('repeat', '[repeat(.;1)]?', 'gamma', 'halt_error')]
def f(d):
    if d <= 0 or R.random() < .25: return C(P0) if R.random() < .8 else C(['1', '0', '-1', 'null', '"a"', '[]', '{}', '[1,2,3]', '{"a":1}', 'true', 'empty', '1.5', '"x\\(.)"', '10', '[3,1,2]'])
    g = lambda: f(d - 1); k = R.randrange(20)
    if k < 6: return f"({g()} | {g()})"
    if k == 6: return f"({g()}, {g()})"
    if k == 7: return f"[{g()}]"
    if k == 8: return f"({g()} {C(['+', '-', '*', '/', '%'])} {g()})"
    if k == 9: return f"({g()} {C(['==', '<', '<=', '!=', '>', 'and', 'or', '//'])} {g()})"
    if k == 10: return f"(try {g()} catch \"E\")"
    if k == 11: return f"(if {g()} then {g()} else {g()} end)"
    if k == 12: return f"{{a: {g()}, (\"b\",\"c\"): {g()}}}"
    if k == 13: return f"(reduce ({g()}) as $x (null; [., $x] | tojson | length))"
    if k == 14: return f"[foreach ({g()}) as $x (0; .+1; [., $x])]"
    if k == 15: return f"({C(['.a', '.[0]', '.[1:]', '.[]', '.. ', '.a.b', '.[-1]', 'first', 'last', '(.a,.b)', '.[1:][0]', GP, '(.[]|select(. != null))', '.[:2]', 'if .a then .a else .b end', '.a // .b'])} {C(['|=', '=', '+=', '//=', '*=', '-='])} {g()})"
    if k == 16: return f"({g()} as [$p, $q] | [$q, $p])"
    if k == 17: return f"({g()} as {{a: $p}} ?// [$p] | [$p])"
    if k == 18: return f"{C(['map', 'select', 'sort_by', 'group_by', 'unique_by', 'min_by', 'max_by', 'with_entries', 'walk', 'del', 'path', 'to_entries|map', 'any', 'all', 'map_values', 'first', 'last', 'isempty', 'paths', 'recurse_down?//', 'add', 'pick', 'limit(2;.),', 'label $f | 1,']).replace('recurse_down?//', 'first')}({g()})"
    return f"(def h($v; g): [$v, g]; h({g()}; {g()}))"
end = time.time() + secs; n = eq = known = 0; D = []
while time.time() < end:
    q = f(R.randint(1, 3)); i = '\n'.join(json.dumps(val(3), ensure_ascii=R.random() < .5) for _ in range(6)); n += 1
    a = run(bj, q, i); b = run(jq, q, i)
    if b[0] == 'TIMEOUT': continue
    if a[0] == b[0] and a[1] == b[1]: eq += 1; continue
    for l in i.split('\n'):
        x, y = run(bj, q, l), run(jq, q, l)
        if x[:2] != y[:2]: a, b, i = x, y, l; break
    # bjq has no @urid (#427); jq 1.8 dropped leaf_paths; jq reads any array as a date
    if '@urid' in q or re.search(rb'an array is not a number of seconds|requires (parsed|array of)', a[2]) or b'leaf_paths/0 is not defined' in b[2]: known += 1; continue
    # short date arrays (#2538) inside try .. catch, where the message above is hidden
    if 'catch' in q and re.search(r'strf|mktime|todate', q): known += 1; continue
    # paths(f) doesn't try f on the whole document (#10936: remove this when it is fixed); path(abs), path(ltrimstr(..)) and similar are refused
    if re.search(r'\bpaths\(', q) or b[0] == 0 and b'Invalid path expression' in a[2] or b'Cannot update string slices' in b[2]: known += 1; continue
    D.append((q, i, a, b))
print('jq seed', seed, 'filters', n, 'equal', eq, 'different', len(D), 'known', known)
D.sort(key=lambda d: (not (d[2][0] == 'TIMEOUT' or (isinstance(d[2][0], int) and (d[2][0] < 0 or d[2][0] > 5))), len(d[0]) + len(d[1]) // 3))
for q, i, a, b in D[:16]: print(repr(q), '<<<', i[:160], '\n   bjq', a[0], (a[1] + a[2])[:170], '\n   jq ', b[0], (b[1] + b[2])[:170])
