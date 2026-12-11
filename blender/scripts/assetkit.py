"""assetkit: shared plumbing for the parametric asset modules (asset_*.py).

Kit   a local-space mesh accumulator. Asset code draws in the asset's own frame (metres, +Z up, the
      front facing local -Y, +X to the right of someone looking at the front), then Kit.flush() moves the
      lot to (x, y, z, yaw, scale) in park coordinates and hands it to nk.add, one call per material, so it
      exports, culls and lights like everything else. yaw follows nk: yaw 0 faces south (-Y); the facing
      vector is (sin yaw, -cos yaw).
color()  neon/emissive material from a short name ('pink', 'cyan', ...) or a '#rrggbb' hex.
preview  dusk-lit standalone renders (ground plane, gradient sky, bloom) for the asset previews.

Nothing here places anything by itself.
"""
import math
import os
import subprocess

import nk
from mathutils import Matrix, Vector

V = Vector
PI = math.pi

# ------------------------------------------------------------------ colours
NEON = {
    "pink": "neon_pink", "magenta": "neon_pink", "cyan": "neon_cyan", "violet": "neon_violet",
    "gold": "neon_gold", "warm": "neon_gold",
    "red": nk.mat_def("circuit_neon_red", "#ff4060", 0.4, 0.0, "#ff1f3d", 5.0),
    "white": nk.mat_def("circuit_neon_white", "#fff2fb", 0.4, 0.0, "#ffd8f2", 4.0),
    "blue": nk.mat_def("circuit_neon_blue", "#6c7bff", 0.4, 0.0, "#3c4cff", 5.0),
    "teal": nk.mat_def("circuit_neon_teal", "#5ff0e0", 0.4, 0.0, "#18d8c0", 4.0),
}


def color(c, strength=5.0):
    """Material name for a neon colour: a NEON key, an existing material name, or '#rrggbb'."""
    if c in NEON:
        return NEON[c]
    if isinstance(c, str) and c.startswith("#") and len(c) == 7:
        return nk.mat_def(f"circuit_neon_{c[1:].lower()}", c, 0.4, 0.0, c, strength)
    return c


# ------------------------------------------------------------------ Kit
class Kit:
    def __init__(self):
        self.parts = {}          # mat -> [verts, faces]
        self.M = Matrix.Identity(4)
        self._stack = []

    # -- frames
    def push(self, pos=(0, 0, 0), yaw=0.0, rot=None):
        """Nest a sub-frame (position, yaw about Z, optional (rx, ry, rz)) on the current one."""
        self._stack.append(self.M)
        M = Matrix.Translation(V(pos)) @ Matrix.Rotation(yaw, 4, "Z")
        if rot:
            rx, ry, rz = rot
            M = M @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Rotation(ry, 4, "Y") @ Matrix.Rotation(rx, 4, "X")
        self.M = self.M @ M
        return self

    def pop(self):
        self.M = self._stack.pop()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.pop()

    def at(self, p):
        """Current-frame point -> asset-local point."""
        return self.M @ V(p)

    # -- raw
    def add(self, verts, faces, mat):
        b = self.parts.setdefault(mat, [[], []])
        n = len(b[0])
        b[0].extend(self.M @ V(v) for v in verts)
        b[1].extend([n + i for i in f] for f in faces)

    def tris(self):
        return sum(len(f) - 2 for _, (v, fs) in self.parts.items() for f in fs)

    # -- primitives (current frame)
    def quad(self, a, b, c, d, mat):
        self.add([a, b, c, d], [[0, 1, 2, 3]], mat)

    def poly(self, pts, mat):
        self.add(pts, [list(range(len(pts)))], mat)

    def box(self, c, size, mat, yaw=0.0, open_bottom=True, open_back=False):
        """Base-centred box: c = (x, y, z of base), size = (sx, sy, sz). open_back drops the +Y face."""
        sx, sy, sz = size[0] / 2, size[1] / 2, size[2]
        R = Matrix.Rotation(yaw, 3, "Z")
        C = V(c)
        vs = [C + R @ V(p) for p in ((-sx, -sy, 0), (sx, -sy, 0), (sx, sy, 0), (-sx, sy, 0),
                                       (-sx, -sy, sz), (sx, -sy, sz), (sx, sy, sz), (-sx, sy, sz))]
        fs = [[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [3, 0, 4, 7]]
        if not open_back:
            fs.append([2, 3, 7, 6])
        if not open_bottom:
            fs.append([3, 2, 1, 0])
        self.add(vs, fs, mat)

    def boxmm(self, lo, hi, mat, open_bottom=True):
        """Axis-aligned box between corners lo and hi."""
        c = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2])
        self.box(c, (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]), mat, open_bottom=open_bottom)

    def cyl(self, c, r, h, mat, seg=8, r2=None, cap=True, bottom=False):
        r2 = r if r2 is None else r2
        x, y, z = c
        lo = [(x + r * math.cos(i / seg * math.tau), y + r * math.sin(i / seg * math.tau), z) for i in range(seg)]
        if r2 <= 1e-4:
            self.add(lo + [(x, y, z + h)], [[i, (i + 1) % seg, seg] for i in range(seg)], mat)
        else:
            hi = [(x + r2 * math.cos(i / seg * math.tau), y + r2 * math.sin(i / seg * math.tau), z + h) for i in range(seg)]
            fs = [[i, (i + 1) % seg, seg + (i + 1) % seg, seg + i] for i in range(seg)]
            if cap:
                fs.append(list(range(seg, 2 * seg)))
            self.add(lo + hi, fs, mat)
        if bottom:
            self.add(lo, [list(range(seg - 1, -1, -1))], mat)

    def rod(self, a, b, r, mat, sides=4, caps=False):
        """Straight prism between two points (struts, legs, lacing)."""
        a, b = V(a), V(b)
        t = (b - a)
        if t.length < 1e-6:
            return
        t.normalize()
        up = V((0, 0, 1)) if abs(t.z) < 0.95 else V((1, 0, 0))
        u = t.cross(up).normalized()
        v = t.cross(u)
        ring = [(u * math.cos((j + 0.5) / sides * math.tau) + v * math.sin((j + 0.5) / sides * math.tau)) * r
                for j in range(sides)]
        vs = [a + o for o in ring] + [b + o for o in ring]
        fs = [[j, (j + 1) % sides, sides + (j + 1) % sides, sides + j] for j in range(sides)]
        if caps:
            fs += [list(range(sides - 1, -1, -1)), list(range(sides, 2 * sides))]
        self.add(vs, fs, mat)

    def tube(self, points, r, mat, sides=4, closed=False):
        """Pipe along a polyline (neon tubes, rails). Parallel-transported ring like nk.tube."""
        P = [V(p) for p in points]
        n = len(P)
        if n < 2:
            return
        verts, prev = [], None
        for i in range(n):
            a = P[(i - 1) % n] if (closed or i > 0) else P[i]
            b = P[(i + 1) % n] if (closed or i < n - 1) else P[i]
            t = (b - a).normalized()
            if prev is None:
                up = V((0, 0, 1)) if abs(t.z) < 0.95 else V((1, 0, 0))
                u = t.cross(up).normalized()
            else:
                u = (prev - t * prev.dot(t)).normalized()
            prev = u
            w = t.cross(u)
            verts += [P[i] + (u * math.cos(j / sides * math.tau) + w * math.sin(j / sides * math.tau)) * r
                      for j in range(sides)]
        faces = []
        for i in range(n if closed else n - 1):
            k = (i + 1) % n
            faces += [[i * sides + j, i * sides + (j + 1) % sides, k * sides + (j + 1) % sides, k * sides + j]
                      for j in range(sides)]
        self.add(verts, faces, mat)

    def bulb(self, p, r, mat="bulb"):
        """A 6-triangle bipyramid: a lamp point that blooms (cheap gold beading)."""
        x, y, z = p
        k = 0.866 * r
        vs = [(x + r, y, z), (x - r / 2, y + k, z), (x - r / 2, y - k, z), (x, y, z + r * 1.2), (x, y, z - r * 1.2)]
        fs = [[0, 1, 3], [1, 2, 3], [2, 0, 3], [1, 0, 4], [2, 1, 4], [0, 2, 4]]
        self.add(vs, fs, mat)

    def bulbs(self, points, spacing, r=0.07, mat="bulb", closed=False):
        P = [V(p) for p in points] + ([V(points[0])] if closed else [])
        carry = spacing / 2
        out = []
        for a, b in zip(P, P[1:]):
            L = (b - a).length
            s = carry
            while s < L:
                q = a.lerp(b, s / L)
                self.bulb(q, r, mat)
                out.append(q)
                s += spacing
            carry = s - L
        return out

    def disc(self, c, r, mat, seg=8, normal="y-"):
        """A flat disc facing -Y (default) or +Z ('z+')."""
        x, y, z = c
        if normal == "z+":
            pts = [(x + r * math.cos(i / seg * math.tau), y + r * math.sin(i / seg * math.tau), z) for i in range(seg)]
        else:
            pts = [(x + r * math.cos(i / seg * math.tau), y, z + r * math.sin(i / seg * math.tau)) for i in range(seg)][::-1]
        self.poly(pts, mat)

    def slab(self, poly2d, y0, y1, mat, back=True):
        """Prism from a CCW outline in the local XZ plane (x, z), extruded from y0 (front) to y1."""
        n = len(poly2d)
        vs = [(x, y0, z) for x, z in poly2d] + [(x, y1, z) for x, z in poly2d]
        fs = [list(range(n - 1, -1, -1))]
        if back:
            fs.append(list(range(n, 2 * n)))
        fs += [[i, n + i, n + (i + 1) % n, (i + 1) % n] for i in range(n)]
        self.add(vs, fs, mat)

    # -- out
    def transform(self, x, y, z, yaw=0.0, scale=1.0):
        return (Matrix.Translation(V((x, y, z))) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(scale, 4))

    def flush(self, x, y, z, yaw=0.0, scale=1.0, group=None):
        """Emit everything into nk at the given placement. Returns (triangle count, world matrix)."""
        W = self.transform(x, y, z, yaw, scale)
        for mat, (vs, fs) in self.parts.items():
            if fs:
                nk.add([W @ v for v in vs], fs, mat, group)
        return self.tris(), W


def to_world(W, p):
    q = W @ V(p)
    return (round(q.x, 3), round(q.y, 3), round(q.z, 3))


def dir_world(W, d):
    q = (W.to_3x3() @ V(d)).normalized()
    return (round(q.x, 4), round(q.y, 4), round(q.z, 4))


def yaw_world(yaw_local, yaw):
    a = (yaw_local + yaw + PI) % math.tau - PI
    return round(a, 4)


# ------------------------------------------------------------------ preview (dusk)
GROUND = nk.mat_def("preview_wet_asphalt", "#1a1522", 0.18, 0.35)


def _comp_bloom(sc, strength=0.9):
    try:
        ng = bpy_data().node_groups.new("bloom", "CompositorNodeTree")
        ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
        rl = ng.nodes.new("CompositorNodeRLayers")
        g = ng.nodes.new("CompositorNodeGlare")
        g.inputs["Type"].default_value = "Bloom"
        g.inputs["Threshold"].default_value = 1.2
        g.inputs["Strength"].default_value = strength
        g.inputs["Size"].default_value = 0.6
        out = ng.nodes.new("NodeGroupOutput")
        ng.links.new(rl.outputs["Image"], g.inputs["Image"])
        ng.links.new(g.outputs[0], out.inputs[0])
        sc.compositing_node_group = ng
        sc.render.use_compositing = True
    except Exception as e:  # compositor API differs: render without bloom
        print("assetkit: no bloom", e)


def bpy_data():
    import bpy
    return bpy.data


def dusk_scene(ground=500.0, ground_z=0.0, res=(960, 640), lamps=()):
    """Set up the Blender scene for dusk stills: build nk buckets, gradient sky, low sun, wet ground."""
    import bpy
    s = ground / 2
    nk.add([(-s, -s, ground_z - 0.01), (s, -s, ground_z - 0.01), (s, s, ground_z - 0.01), (-s, s, ground_z - 0.01)],
           [[0, 1, 2, 3]], GROUND)
    tris = nk.build()
    sc = bpy.context.scene
    w = bpy.data.worlds.new("dusk")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    cr = ramp.color_ramp
    cr.elements[0].position, cr.elements[0].color = 0.0, (0.55, 0.16, 0.30, 1)
    cr.elements[1].position, cr.elements[1].color = 0.45, (0.020, 0.012, 0.07, 1)
    e = cr.elements.new(0.12)
    e.color = (0.20, 0.06, 0.25, 1)
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.data.color = 1.0, (1.0, 0.55, 0.7)
    sun.rotation_euler = (math.radians(78), 0, math.radians(-40))
    sc.collection.objects.link(sun)
    fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN"))
    fill.data.energy, fill.data.color = 0.25, (0.45, 0.55, 1.0)
    fill.rotation_euler = (math.radians(55), 0, math.radians(150))
    sc.collection.objects.link(fill)
    for i, (pos, col, energy) in enumerate(lamps):   # stand-ins for the land's street lamps
        L = bpy.data.lights.new(f"lamp{i}", "POINT")
        L.energy, L.color, L.shadow_soft_size = energy, col, 0.3
        L.use_shadow = len(lamps) < 8
        ob = bpy.data.objects.new(f"lamp{i}", L)
        ob.location = pos
        sc.collection.objects.link(ob)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.film_transparent = False
    try:
        sc.eevee.use_raytracing = True
        sc.eevee.taa_render_samples = 32
    except Exception:
        pass
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy" if "AgX - Punchy" in [i.identifier for i in sc.view_settings.bl_rna.properties["look"].enum_items_static] else "None"
    _comp_bloom(sc)
    return tris


def shot(path, cam_pos, target, lens=28, res=None):
    import bpy
    sc = bpy.context.scene
    cam = sc.camera
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    cam.data.lens = lens
    cam.data.clip_end = 2000
    cam.location = cam_pos
    cam.rotation_euler = (V(target) - V(cam_pos)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print("ASSET preview", path)
    return path


def ortho_top(path, centre, size, height=80.0, res=None):
    import bpy
    sc = bpy.context.scene
    cam = sc.camera
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = size
    cam.location = (centre[0], centre[1], height)
    cam.rotation_euler = (0, 0, 0)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    cam.data.type = "PERSP"
    print("ASSET preview", path)
    return path


def montage(tiles, out, cols, label=True, tile="480x320", title=None):
    """Combine stills into one sheet with ImageMagick (if present)."""
    args = ["magick", "montage"]
    for t in tiles:
        p, name = (t if isinstance(t, tuple) else (t, os.path.basename(t)))
        if label:
            args += ["-label", name]
        args.append(p)
    args += ["-tile", f"{cols}x", "-geometry", f"{tile}+4+4", "-background", "#120c1a", "-fill", "#f0d8ff"]
    if title:
        args += ["-title", title]
    args.append(out)
    try:
        subprocess.run(args, check=True)
        print("ASSET sheet", out)
    except Exception as e:
        print("assetkit: montage failed", e)
    return out


def preview_dir(argv):
    """`... -- --preview <dir>` -> dir (or None)."""
    if "--" in argv:
        a = argv[argv.index("--") + 1:]
        if "--preview" in a:
            i = a.index("--preview")
            return a[i + 1] if i + 1 < len(a) else os.path.join(nk.ROOT, "blender", "previews", "assets")
    return None


def arg(argv, name, default=None):
    if "--" in argv:
        a = argv[argv.index("--") + 1:]
        if name in a:
            i = a.index(name)
            return a[i + 1] if i + 1 < len(a) else True
    return default
