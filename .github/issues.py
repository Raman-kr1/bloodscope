#!/usr/bin/env python3
"""After a run on GitHub: one issue, labelled `candidate`, for each test with new differences.
A test that already has an open candidate gets a comment instead. Tests in run.py's KNOWN count only above their limit.
usage: issues.py LOGS       LOGS holds one logs-GROUP folder per test group
       issues.py --check    try it on made-up logs, without GitHub"""
import glob, json, os, re, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); from run import KNOWN, TESTS
MANY = 5   # more than this at once is one problem, not many
def quote(s):
    """a code block the text can't end, so an @name or #1 in random test data notifies nobody"""
    L = [l[:400] for l in s.strip().split('\n')]; L = L if len(L) <= 50 else L[:42] + ['...'] + L[-7:]; s = '\n'.join(L)[:20000]
    f = '`' * max(3, 1 + max(map(len, re.findall('`+', s)), default=0)); return f'{f}text\n{s}\n{f}'
def plan(logs, sha, seed, link):
    out = []; foot = f'\n\nBlood commit: `{sha}`\nLogs (kept for 90 days): {link}\n\nFound by a test, not checked by a person yet. A difference is not always a bug.'
    for d in sorted(glob.glob(logs + '/logs-*')):
        g = os.path.basename(d)[5:]
        if os.path.exists(d + '/HELD_BACK.txt'):   # say nothing more in public
            out.append((f'[{g}] Held back, look at it privately', f'A crash, or something else that must be reported privately, while the `{g}` tests ran with seed {seed}. The logs were held back.' + foot)); continue
        for l in open(d + '/results.tsv') if os.path.exists(d + '/results.tsv') else []:
            n, s, k, _ = l.rstrip('\n').split('\t')
            if k in ('0', 'broken') or n.endswith('-self') or int(k) <= KNOWN.get(n, (0,))[0]: continue
            out.append((f'[{n}] Blood differs from the expected result', f'**What must hold:** {TESTS[n][0]}\n**Differences:** {k}\n**Repeat:** `./run.py {n} -s {seed}`\n\n' + quote(open(f'{d}/{n}_{s}.log', errors='replace').read()) + foot))
    if len(out) > MANY: out = [('Many tests differ at once', 'Probably one cause:\n\n' + '\n'.join('- ' + t for t, _ in out) + f'\n\n**Repeat:** `./run.py NAME -s {seed}`' + foot)]
    return out
def gh(*a, body=None): return subprocess.run(['gh', *a], input=body, stdout=subprocess.PIPE, text=True, check=True).stdout
def post(items):
    me = os.environ['GITHUB_REPOSITORY_OWNER']   # tagged and assigned, so GitHub sends a notification now and for every later comment
    there = {i['title']: i['number'] for i in json.loads(gh('issue', 'list', '--label', 'candidate', '--state', 'open', '--limit', '500', '--json', 'number,title'))}
    for t, b in items:
        if t in there: gh('issue', 'comment', str(there[t]), '--body-file', '-', body='Seen again.\n\n' + b)
        else: gh('issue', 'create', '--title', t, '--label', 'candidate', '--assignee', me, '--body-file', '-', body=f'@{me}\n\n{b}')
        print('comment' if t in there else 'new issue', '|', t)
def check():
    global gh; calls = []; old = gh; KNOWN.clear(); KNOWN['url'] = (9, 'x')
    with tempfile.TemporaryDirectory() as d:
        def group(g, rows, held=False):
            os.makedirs(f'{d}/logs-{g}', exist_ok=True); open(f'{d}/logs-{g}/results.tsv', 'w').writelines(f'{n}\t7\t{k}\t1\n' for n, k in rows)
            for n, _ in rows: open(f'{d}/logs-{g}/{n}_7.log', 'w').write('ping @someone\n```\nend #1\n')
            if held: open(f'{d}/logs-{g}/HELD_BACK.txt', 'w').write('x')
        group('a', [('cron', 0), ('csv', 3), ('toml', 'broken'), ('const-self', 4), ('url', 9)]); assert len(plan(d, 'abc', '7', 'L')) == 1; group('a', [('csv', 3), ('url', 10)]); assert len(plan(d, 'abc', '7', 'L')) == 2; group('a', [('cron', 0), ('csv', 3), ('toml', 'broken'), ('const-self', 4), ('url', 9)]); group('b', [('sql', 2)], held=True)
        p = plan(d, 'abc', '7', 'L'); assert [t for t, _ in p] == ['[csv] Blood differs from the expected result', '[b] Held back, look at it privately'], p
        assert '````text\nping @someone\n```\nend #1\n````' in p[0][1] and 'sql' not in p[1][1] and '@someone' not in p[1][1]
        gh = lambda *a, body=None: calls.append((*a, body)) or json.dumps([{'number': 5, 'title': p[0][0]}]); os.environ['GITHUB_REPOSITORY_OWNER'] = 'me'; post(p); gh = old
        assert calls[1][:3] == ('issue', 'comment', '5') and calls[2][:2] == ('issue', 'create') and 'me' in calls[2] and calls[2][-1].startswith('@me\n') and len(calls) == 3, calls
        group('c', [(n, 1) for n in ('yaml', 'semver', 'lua', 'jq', 'awk')]); m = plan(d, 'abc', '7', 'L'); assert len(m) == 1 and m[0][1].count('\n- ') == 7, m
    print('ok')
if __name__ == '__main__':
    if sys.argv[1] == '--check': check()
    else: post(plan(sys.argv[1], os.environ['SHA'], os.environ['SEED'], f"https://github.com/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ['GITHUB_RUN_ID']}"))
