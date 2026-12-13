#!/usr/bin/env python3
"""Build another edition of the park beside the live one, from the files in which it differs.

    tools/edition.py <name> <package>/web <site> [--base c96c2ac] [--title "..."]

<site>/<name>/ gets an index.html and only the files that differ (checkout of gh-pages: publish that folder). Everything else,
the code included, is the live park's own: the page sends the addresses of its own files into its folder (fetch, below).
Its saved progress is kept apart (core/state.js, core/phone.js: HERE there must have the name).

A manifest whose land has no model in the package is taken from the live park, with the marks the package changed since --base
put in by kind and id. assets/glb/far/index.json is put together the same way: the package's entries for its own lands.
Run it again when web/index.html, a manifest so merged or the far index changes in the live park. Baked light is the live park's.
"""
import argparse, json, shutil, subprocess
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('name'); ap.add_argument('package', type=Path); ap.add_argument('site', type=Path)
ap.add_argument('--base', default='c96c2ac'); ap.add_argument('--title')
a = ap.parse_args()
repo = Path(__file__).resolve().parent.parent
web, out = repo / 'web', a.site / a.name
if out.exists(): shutil.rmtree(out)
dump = lambda d: json.dumps(d, separators=(',', ':'), ensure_ascii=False)
files = sorted(str(f.relative_to(a.package)) for f in a.package.rglob('*') if f.is_file())
own = {Path(f).stem for f in files if Path(f).parent == Path('assets/glb')}
kept = []
for f in files:
    src = a.package / f
    if (web / f).exists() and (web / f).read_bytes() == src.read_bytes(): continue
    data = None
    if f.startswith('data/manifest/') and src.stem not in own:
        key = lambda m: (m['kind'], m['id'])
        base = {key(m): m for m in json.loads(subprocess.check_output(['git', 'show', f'{a.base}:web/{f}'], cwd=repo))}
        new = {key(m): m for m in json.loads(src.read_text())}
        ch = {k for k in {*base, *new} if base.get(k) != new.get(k)}
        live = json.loads((web / f).read_text())
        data = [new[key(m)] if key(m) in ch else m for m in live if key(m) not in ch or key(m) in new]
        data += [new[k] for k in ch if k in new and k not in {key(m) for m in live}]
        print(f, 'live, with', len(ch), 'marks of the package:', sorted({k[0] for k in ch}))
    elif f == 'assets/glb/far/index.json':
        data = json.loads((web / f).read_text())
        for z, e in json.loads(src.read_text())['zones'].items():
            if z in own: data['zones'][z] = e
    (out / f).parent.mkdir(parents=True, exist_ok=True)
    if data is None: shutil.copyfile(src, out / f)
    else: (out / f).write_text(dump(data))
    kept.append(f)

page = (web / 'index.html').read_text()
send = f"""<base href="../">
  <script>
    // this edition's own files are in its folder, everything else is the live park's (tools/edition.py)
    (() => {{
      const own = new Set({json.dumps(kept)});
      const root = new URL('./', document.baseURI), get = window.fetch;
      window.fetch = (r, o) => {{
        const u = new URL(r.url || r, document.baseURI), f = u.href.startsWith(root.href) ? u.pathname.slice(root.pathname.length) : '';
        if (own.has(f)) {{ u.pathname = root.pathname + {json.dumps(a.name + '/')} + f; r = r instanceof Request ? new Request(u, r) : u.href; }}
        return get.call(window, r, o);
      }};
    }})();
  </script>"""
assert page.count('<meta charset="utf-8">') == 1
page = page.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n  ' + send)
if a.title: page = page.replace('<title>', f'<title>{a.title} · ', 1)
(out / 'index.html').write_text(page)
print(out, len(kept), 'files', round(sum(f.stat().st_size for f in out.rglob('*') if f.is_file()) / 1e6), 'MB')
