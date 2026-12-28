import sys, random, subprocess, time, os, shutil, tempfile
AWK = [shutil.which('original-awk') or '/usr/bin/awk'] + [x for x in [shutil.which('gawk')] if x]   # the awk macOS has (this is its name on Ubuntu), and GNU's: only a difference from both counts
kind, seed, secs, binp = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
R = random.Random(seed); C = R.choice; E = dict(os.environ, LC_ALL='C')
def run(a, i):
    try: p = subprocess.run(a, input=i, capture_output=True, timeout=8, env=E); return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired: return 'TIMEOUT', b'', b''
W = ['a', 'B', 'b10', '10', '9', '-3', '0.5', '1e2', '', 'zz', 'Ab', '007', '+5', 'x y', '-0', '3K', '2M', 'v1.10', 'v1.9', 'JAN', 'feb', '_']
def data(): return '\n'.join(C([' ', ',', '\t', '  ']).join(C(W) for _ in range(R.randint(0, 5))) for _ in range(R.randint(0, 12))) + C(['\n', '\n', ''])
def ex(d):
    if d <= 0: return C(['$1', '$2', '$NF', 'NF', 'NR', '$0', '1', '0', '2.5', '"a"', '"10"', '""', 'x', '-3', '1e3', '"b1"', 'a[$1]'])
    g = lambda: ex(d - 1); k = R.randrange(13)
    if k < 3: return f"({g()} {C(['+', '-', '*'])} {g()})"
    if k < 5: return f"({g()} {C(['<', '==', '>', '!=', '<=', '&&', '||'])} {g()})"
    if k == 5: return f"({g()} {g()})"
    if k == 6: return f"({g()} ~ {C(['/a/', '/^[0-9]+$/', '/b*1/', '/(a|b)+/', '/[^a-z]/', '/^$/', '/[[:upper:]]/', '/x.y|z/'])})"
    if k == 7: return f"({g()} ? {g()} : {g()})"
    if k == 8: return f"substr({g()}, {g()}, {g()})"
    if k == 9: return f"sprintf(\"{C(['%d', '%5.2f', '%s|', '%-5s|', '%x', '%c', '%03d', '%.2e', '%g', '%i', '%5s|%%'])}\", {g()})"
    if k == 10: return C(['length(%s)', 'toupper(%s)', 'tolower(%s)', 'int(%s)', '-%s', '!%s', '(%s) % 7', '(%s)^2', 'index(%s, "1")']).replace('%s', g())
    if k == 11: return f"({C(['x', '$2', '$4', 'NF', 'a[$1]'])} {C(['=', '+=', '-='])} {g()})"
    return f"({C(['x++', '++x', 'x--', 'a[$1]++'])})"
def st(d):
    k = R.randrange(9)
    if k < 4: return f"print {', '.join(ex(d) for _ in range(R.randint(1, 3)))}"
    if k == 4: return f"n = split({ex(1)}, q, {C(['/,/', chr(34) + ' ' + chr(34), '/[ab]/', chr(34) + ',' + chr(34)])}); print n, q[1], q[n]"
    if k == 5: return f"{C(['sub', 'gsub'])}({C(['/a/', '/[0-9]+/', '/b*/', '/^/', '/$/', '/ +/'])}, {C([chr(34) + s + chr(34) for s in ['X', '[&]', '', '&&']])}{C(['', ', $1', ', $2'])}); print; print NF"
    if k == 6: return f"for (i = NF; i > 0; i--) printf \"%s;\", $i; print {ex(1)}"
    if k == 7: return f"if (match({ex(1)}, {C(['/[0-9]+/', '/a|b/', '/z*/'])})) print RSTART, RLENGTH"
    return f"{C(['$1', '$3', 'NF', '$0'])} = {ex(1)}; print; print NF"
end = time.time() + secs; n = eq = 0; D = []
while time.time() < end:
    i = data().encode(); n += 1
    if kind == 'awk':
        prog = C(['', 'NR > 1 ', '$1 ', '/a/ ', 'NR==2,/b/ ', '!($1 in s) ']) + '{ ' + '; '.join(st(R.randint(1, 2)) for _ in range(R.randint(1, 2))) + ' }' + C(['', ' END { print NR, x }'])
        o = C([[], [], ['-F,'], ['-F\t'], ['-F[ ,]'], ['-v', 'OFS=-']]); a = run([binp] + o + [prog], i); lab = o + [prog]
        for x in AWK:
            b = run([x] + o + [prog], i)
            if a[:2] == b[:2] or (a[0] and b[0]): break
    else:
        o = R.sample(['-n', '-r', '-u', '-f', '-b', '-s', '-g', '-h', '-V', '-M', '-d', '-i'], R.randint(0, 3)) + C([[], ['-k2'], ['-k1,1'], ['-k2,2n'], ['-k2,2r', '-k1,1n'], ['-k1.2,1.3'], ['-k2b,2'], ['-k3nr', '-k1'], ['-t,', '-k2'], ['-t,', '-k2,2n'], ['-t ', '-k1.2,2.1r']])
        a, b = run([binp] + o, i), run(['/usr/bin/sort'] + o, i); lab = o
    if a[:2] == b[:2] or (a[0] and b[0] and a[0] != 'TIMEOUT'): eq += 1
    else: D.append((lab, i, a, b))
print(kind, seed, 'cases', n, 'equal', eq, 'different', len(D))
D.sort(key=lambda d: len(str(d[0])) + len(d[1]))
seen = {}
for l, i, a, b in D:
    key = (str(sorted(x[:2] for x in l)) if kind == 'sort' else '', a[0], a[2][:40])
    seen[key] = seen.get(key, 0) + 1
    if seen[key] <= (1 if kind == 'sort' else 9) and len(seen) < 14: print(l, '<<<', i[:110], '\n   blood', a[0], (a[1] + a[2])[:170], '\n   sys  ', b[0], (b[1] + b[2])[:170])
