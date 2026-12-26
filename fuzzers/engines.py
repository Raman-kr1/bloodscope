"""One generated program, three engines (vm, native dev, native release); Python works out the right answers.  engines.py WORK seed tests"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
W, seed, n = sys.argv[1:4]; B = os.environ.get('BLOODBIN', os.path.expanduser('~/.blood/bin/blood')); H = os.path.dirname(os.path.abspath(__file__)); D = f'{W}/tmp/eng{seed}'
os.makedirs(D, exist_ok=True); open(D + '/package.blood', 'w').write('Package { name: "g2", entry: "g2.main", caps: [.Stdio] }\n')
subprocess.run([sys.executable, H + '/gen2.py', seed, n, D + '/main.blood'], check=True)
def go(a): p = subprocess.run([B, 'test', '--all-reaching', *a], cwd=D, capture_output=True, text=True); return p.stdout + p.stderr
E = [['--engine', 'vm'], ['--engine', 'native', '--dev'], ['--engine', 'native', '--release']]
for a, o in zip(E, map(go, E)):   # one after another: they share one store
    L = o.split('\n'); print(seed, a[-1], next((l for l in L if ' picked=' in l), 'NO SUMMARY'))
    print(*[l[:260] for l in L if l.startswith(('refused', '  fail', '[check]', '[load]'))][:8], sep='\n')
