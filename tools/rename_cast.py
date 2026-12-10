"""Rename the cast everywhere text lives.

    python3 tools/rename_cast.py tools/cast_names.json            # dry run: counts per file
    python3 tools/rename_cast.py tools/cast_names.json --write    # apply
    python3 tools/rename_cast.py tools/cast_names.json --only blender/scripts/build_court.py --write

cast_names.json: {"pairs": [["old text", "new text"], ...], "roots": ["web/data", ...]}
Pairs are whole-word, case-sensitive, and applied longest first in ONE pass, so a new name that happens to
contain an old one is never renamed twice and the table can be run again to swap to another set.
Code ids (knight, roxy, witch, pirate, princess, valkyrie, darkness) are never touched: only display text.
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXT = {'.json', '.js', '.mjs', '.md', '.py', '.html', '.css', '.txt'}
SKIP_DIRS = {'node_modules', 'third_party', 'legacy', '.git', 'mixamo_raw', 'vendor', 'remodel_preview'}
SKIP_FILES = {'rename_cast.py', 'cast_names.json', 'voice_cache.json'}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    write = '--write' in sys.argv
    only = sys.argv[sys.argv.index('--only') + 1] if '--only' in sys.argv else None
    if only:
        args = [a for a in args if a != only]
    cfg = json.load(open(args[0]))
    pairs = sorted(cfg['pairs'], key=lambda p: -len(p[0]))
    table = dict(pairs)
    rx = re.compile(r'(?<![A-Za-z])(' + '|'.join(re.escape(o) for o, _ in pairs) + r')(?![A-Za-z])')
    files = []
    if only:
        files = [os.path.join(ROOT, only)]
    else:
        for r in cfg['roots']:
            p = os.path.join(ROOT, r)
            if os.path.isfile(p):
                files.append(p)
                continue
            for d, dirs, names in os.walk(p):
                dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
                files += [os.path.join(d, n) for n in names
                          if os.path.splitext(n)[1] in EXT and n not in SKIP_FILES]
    total = 0
    for f in sorted(set(files)):
        try:
            src = open(f, encoding='utf-8').read()
        except (UnicodeDecodeError, FileNotFoundError):
            continue
        out, n = rx.subn(lambda m: table[m.group(1)], src)
        if n:
            total += n
            print(f'{n:5d}  {os.path.relpath(f, ROOT)}')
            if write:
                open(f, 'w', encoding='utf-8').write(out)
    print(('wrote' if write else 'would change'), total, 'places')


main()
