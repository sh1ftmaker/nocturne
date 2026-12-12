#!/usr/bin/env python3
"""Bring a VRM mascot into the park.

    python3 tools/add_vrm.py check <file.vrm>              what is in it, and whether the park can use it
    python3 tools/add_vrm.py add <id> <file.vrm> [light.vrm]  check it, copy it to web/assets/vrm/<id>.vrm, make the phone copy,
                                                           measure her and take `ready: false` off her entry
    python3 tools/add_vrm.py words [persona ...]           read the words files against bible/v3/STYLE.md

<id> is an entry of web/src/people/vrmCast.js; write that first (docs/interaction/CONTRACT.md, "Adding a VRM mascot").
With a light version of the same character, phones get that one.
`add` is also how a newer version of her file comes in. It never touches the file it copies from. Needs ImageMagick."""
import json
import pathlib
import re
import shutil
import struct
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
CAST = ROOT / 'web/src/people/vrmCast.js'
BONES = ['hips', 'spine', 'head', 'leftUpperArm', 'leftLowerArm', 'leftHand', 'rightUpperArm', 'rightLowerArm', 'rightHand',
         'leftUpperLeg', 'leftLowerLeg', 'leftFoot', 'rightUpperLeg', 'rightLowerLeg', 'rightFoot']
FACES = ['happy', 'angry', 'sad', 'relaxed', 'surprised', 'blink', 'aa', 'ih', 'ou', 'ee', 'oh']


def mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def local(n):
    if 'matrix' in n:
        m = n['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    x, y, z, w = n.get('rotation', [0, 0, 0, 1])
    s, t = n.get('scale', [1, 1, 1]), n.get('translation', [0, 0, 0])
    r = [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
         [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
         [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]
    return [[r[i][j] * s[j] for j in range(3)] + [t[i]] for i in range(3)] + [[0, 0, 0, 1]]


def read(path):
    raw = pathlib.Path(path).read_bytes()
    if raw[:4] != b'glTF':
        sys.exit(f'{path} is not a binary glTF / VRM file')
    n = struct.unpack('<I', raw[12:16])[0]
    return json.loads(raw[20:20 + n]), raw[20 + n + 8:], len(raw)


def check(path):
    """Prints what matters and returns (problems that stop her, crown in metres or None)."""
    doc, blob, size = read(path)
    ext = doc.get('extensions', {})
    vrm = ext.get('VRMC_vrm')
    stop, warn = [], []
    if not vrm:
        stop.append('VRM 0.x: export it as VRM 1.0 (the park has only been tried with 1.0)' if 'VRM' in ext else 'no VRM in this file')
        print('\n'.join('STOP  ' + s for s in stop))
        return stop, None
    human = {k: v['node'] for k, v in vrm['humanoid']['humanBones'].items()}
    if miss := [b for b in BONES if b not in human]:
        stop.append('bones missing: ' + ', '.join(miss))
    if 'leftMiddleProximal' not in human:
        warn.append('no finger bones: her hands stay open in a hold')
    have = vrm.get('expressions', {}).get('preset', {})
    if miss := [f for f in FACES if f not in have]:
        warn.append('expressions missing: ' + ', '.join(miss))
    tris = sum(doc['accessors'][p['indices']]['count'] // 3 for m in doc['meshes'] for p in m['primitives'] if 'indices' in p)
    draws = sum(len(m['primitives']) for m in doc['meshes'])
    if tris > 90000:
        warn.append(f'{tris} triangles: the others have 54,000 to 84,000')
    if draws > 20:
        warn.append(f'{draws} pieces to draw: join what shares a material')
    used = set(doc.get('extensionsUsed', []))
    if odd := used & {'KHR_draco_mesh_compression', 'EXT_meshopt_compression', 'KHR_texture_basisu'}:
        stop.append('compressed with ' + ', '.join(odd) + ': the park has no decoder for it')
    pix = []
    for im in doc.get('images', []):
        v = doc['bufferViews'][im['bufferView']]
        o = v.get('byteOffset', 0)
        out = subprocess.run(['magick', 'identify', '-format', '%w %h', im['mimeType'].split('/')[1] + ':-'], input=blob[o:o + v['byteLength']], stdout=subprocess.PIPE)
        if out.returncode == 0:
            pix.append(tuple(map(int, out.stdout.split()[:2])))
    mb = sum(w * h for w, h in pix) * 4 * 4 / 3 / 1e6
    if mb > 400:
        warn.append(f'{mb:.0f} MB of textures on the graphics card: 2048 pixels is enough for anything but the face')
    if size > 25e6:
        warn.append(f'{size / 1e6:.0f} MB to download')

    # where her head really ends: a hat, horns or a crown would otherwise count as height and make her small
    parent = {c: i for i, n in enumerate(doc['nodes']) for c in n.get('children', [])}

    def world(i):
        m = local(doc['nodes'][i])
        while i in parent:
            i = parent[i]
            m = mul(local(doc['nodes'][i]), m)
        return m
    at = lambda b: [world(human[b])[r][3] for r in range(3)]
    crown = None
    if not stop:
        hp = at('head')
        floor, top, peak = 9e9, -9e9, -9e9
        for node_i, node in enumerate(doc['nodes']):
            if 'mesh' not in node:
                continue
            m = local({}) if 'skin' in node else world(node_i)
            for p in doc['meshes'][node['mesh']]['primitives']:
                a = doc['accessors'][p['attributes']['POSITION']]
                v = doc['bufferViews'][a['bufferView']]
                step, o = v.get('byteStride', 12), v.get('byteOffset', 0) + a.get('byteOffset', 0)
                for k in range(a['count']):
                    q = struct.unpack_from('<3f', blob, o + k * step)
                    x, y, z = (sum(m[r][c] * q[c] for c in range(3)) + m[r][3] for r in range(3))
                    floor, top = min(floor, y), max(top, y)
                    if abs(x - hp[0]) < .05 and abs(z - hp[2]) < .05:
                        peak = max(peak, y)
        eyes = [at(b)[1] for b in ('leftEye', 'rightEye') if b in human]
        line = f'height {top - floor:.3f} m, over the head joint {peak - floor:.3f} m, head joint {hp[1] - floor:.3f} m'
        if eyes:
            line += f', eyes {eyes[0] - floor:.3f} m'
            # bare-headed characters: the crown is as far over the eyes as the eyes are over the head joint, give or take
            guess = eyes[0] + CROWN * (eyes[0] - hp[1])
            if peak > guess + .07:
                crown = round(guess - floor, 3)
                warn.append(f'something stands {peak - guess:.2f} m over her head (hat, horns, crown): crown: {crown} in her entry keeps her the right height')
        print(line)
    meta = vrm.get('meta', {})
    springs = ext.get('VRMC_springBone', {}).get('springs', [])
    print(f"{meta.get('name')}: {size / 1e6:.1f} MB, {tris} triangles in {draws} pieces, {len(pix)} pictures (largest {max(max(p) for p in pix) if pix else 0}), "
          f"{len(springs)} springs, {'MToon' if 'VRMC_materials_mtoon' in used else 'ordinary'} materials")
    print(f"licence: redistribution {'allowed' if meta.get('allowRedistribution') else 'NOT allowed'} by the file, use {meta.get('commercialUsage')}. The park is public: whoever made her decides.")
    for w in warn:
        print('NOTE  ' + w)
    for s in stop:
        print('STOP  ' + s)
    return stop, crown


CROWN = 3.0


def entry(text, who):
    """(start, end) of the vrm({ ... }) of this id."""
    m = re.search(r"vrm\(\{[^\n]*?\bid: '%s'|vrm\(\{\s*\n\s*id: '%s'" % (who, who), text)
    if not m:
        sys.exit(f"no entry with id '{who}' in {CAST.relative_to(ROOT)}: write that first")
    depth, i = 0, text.index('(', m.start())
    for j in range(i, len(text)):
        depth += {'(': 1, ')': -1}.get(text[j], 0)
        if depth == 0:
            return m.start(), j + 1
    sys.exit('unbalanced entry')


def add(who, path, light=None):
    text = CAST.read_text()
    a, b = entry(text, who)
    stop, crown = check(path)
    if stop:
        sys.exit(1)
    to = ROOT / 'web/assets/vrm' / f'{who}.vrm'
    shutil.copyfile(path, to)
    to.chmod(0o644)
    subprocess.run([sys.executable, str(ROOT / 'tools/phone_vrm.py'), who, *([light] if light else [])], check=True)
    mine = re.sub(r'\n[ \t]*ready: false,[^\n]*|ready: false, ?', '', text[a:b])
    if crown and 'crown:' not in mine:
        mine = re.sub(r"(model: '[^']*',)", rf'\1 crown: {crown},', mine, count=1)
    CAST.write_text(text[:a] + mine + text[b:])
    print(f'{who} is in. Look at her: tools/qa.sh eval tools/qa/cast.js, or ?cast={who}&hold=hug:{who} in the address')


def words(which):
    sys.path.insert(0, str(ROOT / 'bible/v3'))
    import lint_lines as lint
    bad = total = 0
    for f in sorted((ROOT / 'web/data/vrm').glob('*.json')):
        if which and f.stem not in which:
            continue
        d, rows = json.loads(f.read_text()), []
        rows += [(k, t) for k, v in d.get('moments', {}).items() for t in v]
        rows += [('walked_off' if '_bark_' in k else k, t) for k, t in d.get('lines', {}).items()]
        talk, dates = d.get('talk', {}), d.get('dates', {})
        rows += [('walked_off', t) for t in talk.get('barks', [])] + [(f'talk.{k}', n['line']) for k, n in talk.get('nodes', {}).items()]
        for k, n in talk.get('nodes', {}).items():
            for c in n.get('choices', []):
                if c.get('next') and c['next'] not in talk['nodes']:
                    bad += 1
                    print(f'{f.stem}: {k} leads to {c["next"]}, which is not there')
        rows += [(f'dates.{k}', dates[k]) for k in ('offer', 'yes', 'no', 'letgo') if k in dates] + [('dates.walk', t) for t in dates.get('walk', [])]
        for p, s in dates.get('scenes', {}).items():
            rows += [(f'dates.{p}', t) for t in [s['arrive'], s['close']] + [b['line'] for b in s['beats']] + [c[1] for b in s['beats'] for c in b['choices']]]
        lint.NAMES[f.stem] = '|'.join(d.get('called', [f.stem.capitalize()]))
        seen = set()
        for sit, text in rows:
            total += 1
            e = lint.check(f.stem, sit, text) + (['said twice'] if text in seen else [])
            seen.add(text)
            if e:
                bad += 1
                print(f'{f.stem}/{sit}: {text}\n     -> {", ".join(e)}')
    print(f'{total} lines, {bad} to look at')


if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == 'check':
        sys.exit(1 if check(a[1])[0] else 0)
    elif len(a) in (3, 4) and a[0] == 'add':
        add(*a[1:])
    elif a and a[0] == 'words':
        words(a[1:])
    else:
        sys.exit(__doc__)
