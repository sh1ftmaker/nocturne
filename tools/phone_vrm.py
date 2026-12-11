#!/usr/bin/env python3
"""Reduced copies of the VRM characters for phones: web/assets/vrm/*.vrm -> web/assets/vrm/phone/*.vrm

Only the pictures change (at most 1024 px along the longer side; JPEG unless they use their alpha channel).
Four 4096 px skins are 270 MB on the graphics card, which alone can get a phone's tab killed; at 1024 px they
are 17 MB. web/src/core/phone.js picks these files on a phone, so run this after adding or changing a VRM:

    python3 tools/phone_vrm.py [name ...]        needs ImageMagick (magick)
"""
import json
import pathlib
import struct
import subprocess
import sys

MAX, QUALITY = 1024, 86
ROOT = pathlib.Path(__file__).resolve().parent.parent / 'web/assets/vrm'


def magick(data, kind, *args):
    return subprocess.run(['magick', f'{kind}:-', *args], input=data, stdout=subprocess.PIPE, check=True).stdout


def reduce(data, mime):
    kind = mime.split('/')[1]
    w, h, opaque = magick(data, kind, '-format', '%w %h %[opaque]', 'info:').decode().split()
    size = ['-resize', f'{MAX}x{MAX}>'] if max(int(w), int(h)) > MAX else []
    if opaque.lower() == 'true':
        out, new = magick(data, kind, *size, '-strip', '-sampling-factor', '4:4:4', '-quality', str(QUALITY), 'jpeg:-'), 'image/jpeg'
    else:
        out, new = magick(data, kind, *size, '-strip', 'png:-'), 'image/png'
    return (out, new) if size or len(out) < len(data) else (data, mime)


def convert(path, to):
    raw = path.read_bytes()
    n = struct.unpack('<I', raw[12:16])[0]
    doc = json.loads(raw[20:20 + n])
    blob = raw[20 + n + 8:]
    images = {}
    for im in doc.get('images', []):
        v = doc['bufferViews'][im['bufferView']]
        start = v.get('byteOffset', 0)
        images[im['bufferView']], im['mimeType'] = reduce(blob[start:start + v['byteLength']], im['mimeType'])
    out = bytearray()
    for i, v in enumerate(doc['bufferViews']):
        start = v.get('byteOffset', 0)
        part = images.get(i, blob[start:start + v['byteLength']])
        out += b'\0' * (-len(out) % 4)
        v['byteOffset'], v['byteLength'] = len(out), len(part)
        out += part
    out += b'\0' * (-len(out) % 4)
    doc['buffers'][0]['byteLength'] = len(out)
    head = json.dumps(doc, separators=(',', ':'), ensure_ascii=False).encode()
    head += b' ' * (-len(head) % 4)
    to.parent.mkdir(exist_ok=True)
    to.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(head) + len(out))
                   + struct.pack('<I4s', len(head), b'JSON') + head + struct.pack('<I4s', len(out), b'BIN\0') + out)
    print(f'{path.name}: {len(raw) / 1e6:.1f} -> {to.stat().st_size / 1e6:.1f} MB')


names = sys.argv[1:]
for f in sorted(ROOT.glob('*.vrm')):
    if not names or f.stem in names:
        convert(f, ROOT / 'phone' / f.name)
