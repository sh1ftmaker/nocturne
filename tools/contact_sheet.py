"""Tile images into one sheet using Blender's bundled numpy.

Usage: Blender -b -P tools/contact_sheet.py -- OUT.png COLS CELL_W CELL_H IMG [IMG ...]
"""
import sys
import bpy
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
out, cols, cw, ch, files = args[0], int(args[1]), int(args[2]), int(args[3]), args[4:]
rows = (len(files) + cols - 1) // cols
sheet = np.ones((rows * ch, cols * cw, 4), dtype=np.float32)
for i, f in enumerate(files):
    img = bpy.data.images.load(f)
    w, h = img.size
    s = min(cw / w, ch / h)
    img.scale(max(1, int(w * s)), max(1, int(h * s)))
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    r, c = i // cols, i % cols
    y0 = (rows - 1 - r) * ch + (ch - h) // 2  # Blender rows run bottom-up
    x0 = c * cw + (cw - w) // 2
    sheet[y0:y0 + h, x0:x0 + w] = px
res = bpy.data.images.new("sheet", cols * cw, rows * ch, alpha=True)
res.pixels = sheet.ravel()
res.filepath_raw = out
res.file_format = "PNG"
res.save()
print("SHEET", out)
