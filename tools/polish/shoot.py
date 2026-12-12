#!/usr/bin/env python3
"""python3 tools/polish/shoot.py body.js outdir : body.js is a function body that returns an array of data URLs (use __shots).
Any other string results are written to outdir/extra.txt."""
import sys, subprocess, json, base64, os, tempfile
body, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
src = open(os.path.join(root, 'tools/polish/shoot_pre.js')).read() + '\nJSON.stringify((() => {\n' + open(body).read() + '\n})())'
f = tempfile.NamedTemporaryFile('w', suffix='.js', delete=False); f.write(src); f.close()
raw = out + '/raw.txt'
r = subprocess.run([os.path.join(root, 'tools/qa.sh'), 'eval', f.name, '--out', out], stdout=open(raw, 'w'), stderr=subprocess.PIPE, text=True, cwd=root)
txt = open(raw).read()
try:
    body_txt = txt[:txt.rindex('\nconsole')] if '\nconsole' in txt else txt
    data = json.loads(body_txt.strip())
except Exception as e:
    open(out + '/raw.txt', 'w').write(txt); print('parse failed', e, r.stderr[:500]); sys.exit(1)
n = 0
for k, d in enumerate(data):
    if isinstance(d, str) and d.startswith('data:image'):
        open(f'{out}/{k:02d}.jpg', 'wb').write(base64.b64decode(d.split(',')[1])); n += 1
    else: print(d)
print(n, 'pictures in', out, txt[txt.rindex('\nconsole'):][:300] if '\nconsole' in txt else '')
