"""Retarget Mixamo clips onto the Tripo-rigged mascots and export web/assets/glb/mascot_<id>.glb.

    Blender -b --factory-startup --python-exit-code 1 -P build_mascots.py -- knight roxy ... [--preview DIR]

Clips: idle walk wave blowkiss curtsy beckon giggle dance pose shy bow cheer.
Source skeleton: Mixamo (Maria, T-pose rest). Targets: Tripo's mixamo spec or Character-Creator style names.
Characters face Blender -Y; their left is +X.
"""
import bpy, bmesh, sys, os, math, json, glob
from mathutils import Vector, Quaternion

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "animations", "mixamo_raw")
OUT = os.path.join(ROOT, "web", "assets", "glb")
CACHE = os.path.join(ROOT, "animations", "retarget_source.json")
HEIGHT = 2.15
FPS = 30

CHARACTERS = {
    #            source file                         arm_space(deg) arm_r  leg_r  gown
    "knight":   ("characters/tripo/knight_rigged.fbx",   10, 0.17, 0.19, False),
    "roxy":     ("characters/tripo/roxy_rigged.fbx",     10, 0.16, 0.18, False),
    "witch":    ("characters/tripo/witch_rigged.fbx",    13, 0.095, 0.18, False),
    "pirate":   ("characters/tripo/pirate_rigged.fbx",   12, 0.16, 0.18, False),
    "princess": ("characters/tripo/princess_rigged.fbx", 30, 0.105, 0.18, True),
    "valkyrie": ("characters/tripo/valkyrie_zip/*.fbx",  10, 0.17, 0.19, False),
}

WEBBED = {"witch", "princess"}  # Tripo fused their cape / wrist drapes to the arms

SOURCES = {
    "idle": "female_basic/x/idle.fbx",
    "walk": "female_basic/x/walking.fbx",
    "wave": "singles/Waving Gesture.fbx",
    "blowkiss": "singles/Blow A Kiss.fbx",
    "beckon": "singles/Beckoning.fbx",
    "giggle": "singles/Laughing.fbx",
    "dance": "singles/Samba Dancing.fbx",
    "cheer": "singles/Cheering.fbx",
    "sit": "singles/Sitting Idle.fbx",
}
REST_FILE = "female_basic/x/Maria WProp J J Ong.fbx"

FINGERS = ["Thumb", "Index", "Middle", "Ring", "Pinky"]
DRIVEN = ["Hips", "Spine", "Spine1", "Spine2", "Neck", "Head"]
CC = {"Hip": "Hips", "Waist": "Spine", "Spine01": "Spine1", "Spine02": "Spine2",
      "NeckTwist01": "Neck", "Head": "Head"}
CHILD = {}
for S, s in (("Left", "L"), ("Right", "R")):
    DRIVEN += [S + n for n in ("Shoulder", "Arm", "ForeArm", "Hand", "UpLeg", "Leg", "Foot", "ToeBase")]
    CC.update({s + "_Clavicle": S + "Shoulder", s + "_Upperarm": S + "Arm", s + "_Forearm": S + "ForeArm",
               s + "_Hand": S + "Hand", s + "_Thigh": S + "UpLeg", s + "_Calf": S + "Leg",
               s + "_Foot": S + "Foot", s + "_ToeBase": S + "ToeBase"})
    CHILD.update({S + "Arm": S + "ForeArm", S + "ForeArm": S + "Hand", S + "Hand": S + "HandMiddle1",
                  S + "UpLeg": S + "Leg", S + "Leg": S + "Foot"})
    for f in FINGERS:
        for i in (1, 2, 3):
            DRIVEN.append(f"{S}Hand{f}{i}")
            CC[f"{s}_{'Mid' if f == 'Middle' else f}{i}"] = f"{S}Hand{f}{i}"
            if i < 3:
                CHILD[f"{S}Hand{f}{i}"] = f"{S}Hand{f}{i + 1}"


def canon(name):
    n = name.split(":")[-1]
    return CC.get(n, n)


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS


def import_fbx(path):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    arm = next(o for o in new if o.type == "ARMATURE")
    return arm, [o for o in new if o.type == "MESH"]


# ------------------------------------------------------------------ source motion

def sample_sources():
    stamp = [os.path.getmtime(os.path.join(RAW, p)) for p in [REST_FILE] + list(SOURCES.values())]
    if os.path.exists(CACHE):
        data = json.load(open(CACHE))
        if data.get("stamp") == stamp:
            return data
    data = {"stamp": stamp, "clips": {}}
    clear()
    arm, meshes = import_fbx(os.path.join(RAW, REST_FILE))
    mw = arm.matrix_world
    data["rest_q"] = {canon(b.name): list((mw @ b.matrix_local).decompose()[1]) for b in arm.data.bones}
    data["rest_p"] = {canon(b.name): list(mw @ b.head_local) for b in arm.data.bones}
    for clip, rel in SOURCES.items():
        clear()
        arm, meshes = import_fbx(os.path.join(RAW, rel))
        for m in meshes:
            bpy.data.objects.remove(m)
        act = arm.animation_data.action
        f0, f1 = (int(round(v)) for v in act.frame_range)
        bones = {canon(pb.name): pb for pb in arm.pose.bones if canon(pb.name) in DRIVEN}
        frames = []
        for f in range(f0, f1 + 1):
            bpy.context.scene.frame_set(f)
            mw = arm.matrix_world
            q, p = {}, {}
            for n, pb in bones.items():
                m = mw @ pb.matrix
                q[n] = list(m.decompose()[1])
                if n == "Hips" or "Foot" in n or "Toe" in n:
                    p[n] = list(m.translation)
            frames.append({"q": q, "p": p})
        data["clips"][clip] = frames
        print("SAMPLED", clip, len(frames), flush=True)
    json.dump(data, open(CACHE, "w"))
    return data


# ------------------------------------------------------------------ target rig

class Rig:
    def __init__(self, arm):
        self.arm = arm
        bones = list(arm.data.bones)
        order, todo = [], [b for b in bones if b.parent is None]
        while todo:
            b = todo.pop(0)
            order.append(b)
            todo += list(b.children)
        self.order = [b.name for b in order]
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in order}
        self.rest_q = {b.name: b.matrix_local.decompose()[1] for b in order}
        self.rest_p = {b.name: b.head_local.copy() for b in order}
        self.by_canon, self.canon_of = {}, {}
        for b in order:
            c = canon(b.name)
            if c in DRIVEN and c not in self.by_canon:
                self.by_canon[c] = b.name
                self.canon_of[b.name] = c
        self.children = {n: [] for n in self.order}
        for n, p in self.parent.items():
            if p:
                self.children[p].append(n)

    def subtree(self, name):
        out, todo = [], [name]
        while todo:
            n = todo.pop()
            out.append(n)
            todo += self.children[n]
        return out

    def follow(self, Q, n):
        p = self.parent[n]
        if p is None:
            return self.rest_q[n].copy()
        return Q[p] @ self.rest_q[p].inverted() @ self.rest_q[n]

    def positions(self, Q, hips_offset):
        P = {}
        hips = self.by_canon["Hips"]
        for n in self.order:
            p = self.parent[n]
            if p is None:
                P[n] = self.rest_p[n].copy()
            else:
                P[n] = P[p] + (Q[p] @ self.rest_q[p].inverted()) @ (self.rest_p[n] - self.rest_p[p])
            if n == hips:
                P[n] = P[n] + hips_offset
        return P


def retarget(rig, src, clip, arm_space, gown):
    """Returns a list of (Q: bone -> armature-space rotation, hips_offset) per frame."""
    srest_q = {k: Quaternion(v) for k, v in src["rest_q"].items()}
    srest_p = {k: Vector(v) for k, v in src["rest_p"].items()}
    frames = src["clips"][clip]
    align = {}
    for c, child in CHILD.items():
        if c in rig.by_canon and child in rig.by_canon:
            dt = (rig.rest_p[rig.by_canon[child]] - rig.rest_p[rig.by_canon[c]]).normalized()
            ds = (srest_p[child] - srest_p[c]).normalized()
            align[c] = dt.rotation_difference(ds)
            if c[-1] == "2" and c[:-1] + "1" in CHILD:  # fingertip bones reuse the middle segment
                align[c[:-1] + "3"] = align[c]
    hips = rig.by_canon["Hips"]
    ratio = rig.rest_p[hips].z / srest_p["Hips"].z
    feet = [n for n in ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase") if n in rig.by_canon and n in srest_p]
    smin_rest = min(srest_p[n].z for n in feet)
    tmin_rest = min(rig.rest_p[rig.by_canon[n]].z for n in feet)
    first = Vector(frames[0]["p"]["Hips"])
    last = Vector(frames[-1]["p"]["Hips"])
    out = []
    for i, fr in enumerate(frames):
        Q = {}
        space = {}
        for S, sign in (("Left", -1), ("Right", 1)):
            q = fr["q"].get(S + "Arm")
            space[S] = Quaternion()
            if q and S + "Arm" in align:
                n = rig.by_canon[S + "Arm"]
                child = rig.by_canon[S + "ForeArm"]
                D = Quaternion(q) @ srest_q[S + "Arm"].inverted()
                d = (D @ align[S + "Arm"] @ (rig.rest_p[child] - rig.rest_p[n])).normalized()
                space[S] = Quaternion((0, 1, 0), sign * math.radians(arm_space) * max(0.0, min(1.0, -d.z + 0.2)))
        for n in rig.order:
            c = rig.canon_of.get(n)
            leg = c is not None and any(k in c for k in ("UpLeg", "Leg", "Foot", "Toe"))
            if c is None or c not in fr["q"] or c not in srest_q or (gown and leg):
                Q[n] = rig.follow(Q, n)
                continue
            D = Quaternion(fr["q"][c]) @ srest_q[c].inverted()
            q = D @ align.get(c, Quaternion()) @ rig.rest_q[n]
            for S in ("Left", "Right"):
                if c.startswith(S) and not leg and "Shoulder" not in c:
                    q = space[S] @ q
            if gown and c == "Hips":
                q = rig.rest_q[n].slerp(q, 0.3)
            Q[n] = q
        t = i / max(1, len(frames) - 1)
        h = Vector(fr["p"]["Hips"])
        off = (h - first.lerp(last, t)) * ratio
        off.z = (h.z - srest_p["Hips"].z) * ratio * 0.35 if gown else 0.0
        if not gown:
            P = rig.positions(Q, off)
            smin = min(fr["p"][n][2] for n in feet)
            tmin = min(P[rig.by_canon[n]].z for n in feet)
            off.z = (smin - smin_rest) * ratio + tmin_rest - tmin
        out.append((Q, off))
    return out


# ------------------------------------------------------------------ procedural gestures

def rotate(rig, Q, canon_name, R):
    if canon_name not in rig.by_canon:
        return
    for n in rig.subtree(rig.by_canon[canon_name]):
        Q[n] = R @ Q[n]


def aim(rig, Q, bone, child, target, w):
    if bone not in rig.by_canon or child not in rig.by_canon:
        return
    n, c = rig.by_canon[bone], rig.by_canon[child]
    cur = (Q[n] @ rig.rest_q[n].inverted()) @ (rig.rest_p[c] - rig.rest_p[n])
    R = cur.normalized().rotation_difference(Vector(target).normalized())
    rotate(rig, Q, bone, Quaternion().slerp(R, w))


def pitch(rig, Q, bone, deg):  # positive bends forward (toward -Y)
    rotate(rig, Q, bone, Quaternion((1, 0, 0), math.radians(deg)))


def roll(rig, Q, bone, deg):  # positive tips toward her left (+X)
    rotate(rig, Q, bone, Quaternion((0, 1, 0), math.radians(deg)))


def arms(rig, Q, w, side, upper, fore):
    S = "Left" if side > 0 else "Right"
    aim(rig, Q, S + "Arm", S + "ForeArm", upper, w)
    aim(rig, Q, S + "ForeArm", S + "Hand", fore, w)
    aim(rig, Q, S + "Hand", S + "HandMiddle1", fore, w * 0.8)


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def g_curtsy(rig, Q, w, t, gown):
    for sg in (1, -1):
        arms(rig, Q, w, sg, (0.72 * sg, -0.05, -0.69), (0.82 * sg, -0.28, -0.5))
    pitch(rig, Q, "Spine1", 9 * w)
    pitch(rig, Q, "Head", 14 * w)
    roll(rig, Q, "Head", 8 * w)
    if not gown:
        aim(rig, Q, "LeftUpLeg", "LeftLeg", (0.05, -0.5, -0.86), w)
        aim(rig, Q, "LeftLeg", "LeftFoot", (0.0, 0.42, -0.9), w)
        aim(rig, Q, "RightUpLeg", "RightLeg", (0.12, -0.2, -0.98), w)
        aim(rig, Q, "RightLeg", "RightFoot", (0.2, 0.75, -0.63), w)
    return -0.17 * w if gown else 0.0


def g_bow(rig, Q, w, t, gown):
    arms(rig, Q, w, -1, (-0.4, -0.25, -0.88), (0.8, -0.58, 0.18))  # right hand to heart
    arms(rig, Q, w, 1, (0.55, 0.25, -0.8), (0.5, 0.2, -0.84))
    pitch(rig, Q, "Spine", 11 * w)
    pitch(rig, Q, "Spine1", 9 * w)
    pitch(rig, Q, "Spine2", 5 * w)
    pitch(rig, Q, "Head", -9 * w)
    return 0.0


def g_shy(rig, Q, w, t, gown):
    sway = math.sin(t * math.tau * 0.8)
    for sg in (1, -1):
        arms(rig, Q, w, sg, (0.28 * sg, -0.4, -0.87), (-0.62 * sg, -0.66, -0.42))
    roll(rig, Q, "Spine", 4 * w * sway)
    pitch(rig, Q, "Head", 15 * w)
    roll(rig, Q, "Head", (9 + 5 * sway) * w)
    rotate(rig, Q, "Spine1", Quaternion((0, 0, 1), math.radians(11 * w * sway)))
    return 0.0


def g_pose(rig, Q, w, t, gown):
    arms(rig, Q, w, 1, (0.78, 0.12, -0.61), (-0.74, -0.1, -0.66))        # hand on hip
    arms(rig, Q, w, -1, (-0.62, -0.42, -0.66), (0.12, -0.42, 0.9))       # fingers by the cheek
    roll(rig, Q, "Spine", -7 * w)
    roll(rig, Q, "Spine2", 5 * w)
    roll(rig, Q, "Head", 12 * w)
    return 0.0


GESTURES = {"curtsy": (g_curtsy, 2.8), "bow": (g_bow, 2.6), "shy": (g_shy, 3.4), "pose": (g_pose, 3.8)}


def procedural(rig, idle, name, gown):
    fn, seconds = GESTURES[name]
    n = int(seconds * FPS)
    feet = [rig.by_canon[c] for c in ("LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase") if c in rig.by_canon]
    out = []
    for i in range(n + 1):
        t = i / FPS
        w = smooth(t / 0.75) * smooth((seconds - t) / 0.75)
        Q0, off0 = idle[i % len(idle)]
        Q = {k: v.copy() for k, v in Q0.items()}
        dip = fn(rig, Q, w, t, gown)
        off = off0.copy()
        if gown:
            off.z += dip
        else:
            for c in ("LeftFoot", "RightFoot"):  # keep soles flat after bending knees
                if c in rig.by_canon:
                    f = rig.by_canon[c]
                    R = Q0[f] @ Q[f].inverted()
                    rotate(rig, Q, c, R)
            off.z += min(rig.positions(Q0, off0)[f].z for f in feet) - min(rig.positions(Q, off0)[f].z for f in feet)
        out.append((Q, off))
    return out


TORSO = ("Spine", "Spine1", "Spine2", "Neck", "Head")


def calm_torso(rig, idle, motion, keep):
    """Big-headed bodies read badly doubled over: keep only part of the source's torso lean."""
    for i, (Q, _) in enumerate(motion):
        Q0 = idle[i % len(idle)][0]
        for c in TORSO:
            if c in rig.by_canon:
                n = rig.by_canon[c]
                Q[n] = Q0[n].slerp(Q[n], keep)
    return motion


def arms_only(rig, idle, motion):
    """Take the arms from `motion`, everything else from idle (the Beckoning source is seated)."""
    out = []
    for i, (Qm, _) in enumerate(motion):
        Q0, off = idle[i % len(idle)]
        Q = {k: v.copy() for k, v in Q0.items()}
        for S in ("Left", "Right"):
            if S + "Arm" in rig.by_canon:
                for n in rig.subtree(rig.by_canon[S + "Arm"]):
                    Q[n] = Qm[n].copy()
        w = smooth(i / 12) * smooth((len(motion) - 1 - i) / 12)
        for n in rig.order:
            Q[n] = Q0[n].slerp(Q[n], w)
        out.append((Q, off))
    return out


# ------------------------------------------------------------------ mesh

def prepare_mesh(arm, meshes):
    bpy.ops.object.select_all(action="DESELECT")
    for o in [arm] + meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    pts = [o.matrix_world @ v.co for o in meshes for v in o.data.vertices]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    k = HEIGHT / (hi.z - lo.z)
    arm.scale = (k, k, k)
    arm.location = (-(lo.x + hi.x) / 2 * k, -(lo.y + hi.y) / 2 * k, -lo.z * k)
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / max(1e-9, ab.length_squared)))
    return (p - (a + ab * t)).length


def limb_of(group):
    n = group.split(":")[-1]
    for S, s in (("Left", "L_"), ("Right", "R_")):
        rest = n[len(S):] if n.startswith(S) else n[len(s):] if n.startswith(s) else None
        if rest is None:
            continue
        if rest.startswith(("Arm", "ForeArm", "Hand", "Upperarm", "Forearm", "Elbow", "Thumb", "Index", "Mid", "Ring", "Pinky")):
            return S, "arm"
        if rest.startswith(("UpLeg", "Leg", "Foot", "Toe", "Thigh", "Calf", "Knee")):
            return S, "leg"
    return None


def clean_weights(rig, meshes, arm_r, leg_r, gown):
    """Auto-rigs bind hair, capes and gowns to nearby limbs; hand those back to the torso."""
    P = {c: rig.rest_p[n] for c, n in rig.by_canon.items()}
    segs = {}
    for S in ("Left", "Right"):
        hand = P[S + "Hand"]
        tip = hand + (P.get(S + "HandMiddle1", hand + (hand - P[S + "ForeArm"]) * 0.2) - hand) * 2.6
        segs[S, "arm"] = [(P[S + "Arm"], P[S + "ForeArm"]), (P[S + "ForeArm"], hand), (hand, tip)]
        segs[S, "leg"] = [(P[S + "UpLeg"], P[S + "Leg"]), (P[S + "Leg"], P[S + "Foot"]),
                          (P[S + "Foot"], P.get(S + "ToeBase", P[S + "Foot"]))]
    hip_z, neck_z = P["Hips"].z, P["Neck"].z
    moved = 0
    for o in meshes:
        groups = {g.index: g.name for g in o.vertex_groups}

        def vg(c):
            name = rig.by_canon[c]
            return o.vertex_groups.get(name) or o.vertex_groups.new(name=name)

        torso = {c: vg(c) for c in ("Hips", "Spine2", "Head")}
        for v in o.data.vertices:
            p = v.co
            near_arm = min(seg_dist(p, *s) for S in ("Left", "Right") for s in segs[S, "arm"])
            if gown and p.z < hip_z + 0.1 and near_arm > arm_r * 0.8:
                for g in list(v.groups):
                    o.vertex_groups[g.group].remove([v.index])
                torso["Hips"].add([v.index], 1.0, "REPLACE")
                moved += 1
                continue
            freed = {"arm": 0.0, "leg": 0.0}
            for g in list(v.groups):
                limb = limb_of(groups.get(g.group, ""))
                if not limb:
                    continue
                kind = limb[1]
                r = arm_r if kind == "arm" else leg_r
                taper = (1.0, 0.8, 0.75) if kind == "arm" else (1.0, 1.0, 1.0)
                d = min(seg_dist(p, *s) / k for s, k in zip(segs[limb], taper))
                if d > r:
                    freed[kind] += g.weight
                    o.vertex_groups[g.group].remove([v.index])
            if freed["arm"] > 0:
                torso["Head" if p.z > neck_z else "Spine2" if p.z > hip_z + 0.15 else "Hips"].add([v.index], freed["arm"], "ADD")
                moved += 1
            if freed["leg"] > 0:
                torso["Hips"].add([v.index], freed["leg"], "ADD")
                moved += 1
    return moved


def cut_webs(rig, meshes):
    """Cloth fused to a sleeve stretches into sheets when the arm lifts: remove the joining faces."""
    shoulders = [rig.rest_p[rig.by_canon[S + "Arm"]] for S in ("Left", "Right")]
    removed = 0
    for o in meshes:
        arm_groups = {g.index for g in o.vertex_groups if (limb_of(g.name) or ("", ""))[1] == "arm"}
        weight = [sum(g.weight for g in v.groups if g.group in arm_groups) for v in o.data.vertices]
        bm = bmesh.new()
        bm.from_mesh(o.data)
        doomed = []
        for f in bm.faces:
            w = [weight[v.index] for v in f.verts]
            if max(w) > 0.55 and min(w) < 0.2:
                c = f.calc_center_median()
                if min((c - s).length for s in shoulders) > 0.24:
                    doomed.append(f)
        removed += len(doomed)
        bmesh.ops.delete(bm, geom=doomed, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
    return removed


def cut_stretched(arm, meshes):
    """Pose the baked clips and drop the faces that get pulled into strands or sheets."""
    sc = bpy.context.scene
    removed = 0
    for o in meshes:
        rest = [v.co.copy() for v in o.data.vertices]
        edges = [(list(p.edge_keys), p.index) for p in o.data.polygons]
        bad = set()
        tracks = {t.name: t for t in arm.animation_data.nla_tracks}
        for name in ("wave", "dance", "cheer", "curtsy", "pose", "blowkiss"):
            for t in tracks.values():
                t.mute = t.name != name
            length = int(tracks[name].strips[0].frame_end)
            for frac in (0.2, 0.35, 0.5, 0.65, 0.8):
                sc.frame_set(max(1, int(length * frac)))
                ev = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
                co = [ev.matrix_world @ v.co for v in ev.data.vertices]
                for keys, index in edges:
                    for a, b in keys:
                        now = (co[a] - co[b]).length
                        if now > 0.09 and now > 2.8 * (rest[a] - rest[b]).length:
                            bad.add(index)
                            break
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in bad], context="FACES")
        bm.to_mesh(o.data)
        bm.free()
        removed += len(bad)
    for t in arm.animation_data.nla_tracks:
        t.mute = True
    sc.frame_set(1)
    return removed


def shrink_textures():
    for m in bpy.data.materials:  # opaque characters: an alpha link only forces heavy PNG textures
        if m.use_nodes:
            for link in list(m.node_tree.links):
                if link.to_node.type == "BSDF_PRINCIPLED" and link.to_socket.name == "Alpha":
                    m.node_tree.links.remove(link)
    for img in bpy.data.images:
        if img.size[0] == 0:
            continue
        data = img.colorspace_settings.name != "sRGB"
        limit = 1024 if data else 2048
        if img.size[0] > limit:
            img.scale(limit, int(img.size[1] * limit / img.size[0]))
            img.pack()


# ------------------------------------------------------------------ bake and export

def bake(rig, name, frames):
    arm = rig.arm
    ad = arm.animation_data or arm.animation_data_create()
    act = bpy.data.actions.new(name)
    ad.action = act
    keyed = [n for n in rig.order if n in rig.canon_of]
    prev = {}
    hips = rig.by_canon["Hips"]
    for i, (Q, off) in enumerate(frames):
        for n in keyed:
            p = rig.parent[n]
            rel_rest = rig.rest_q[p].inverted() @ rig.rest_q[n] if p else rig.rest_q[n]
            rel_pose = Q[p].inverted() @ Q[n] if p else Q[n]
            basis = rel_rest.inverted() @ rel_pose
            if n in prev:
                basis.make_compatible(prev[n])
            prev[n] = basis
            pb = arm.pose.bones[n]
            pb.rotation_mode = "QUATERNION"
            pb.rotation_quaternion = basis
            pb.keyframe_insert("rotation_quaternion", frame=i + 1)
        pb = arm.pose.bones[hips]
        p = rig.parent[hips]
        frame_q = (Q[p] @ rig.rest_q[p].inverted() if p else Quaternion()) @ rig.rest_q[hips]
        pb.location = frame_q.inverted() @ off
        pb.keyframe_insert("location", frame=i + 1)
    ad.action = None
    track = ad.nla_tracks.new()
    track.name = name
    strip = track.strips.new(name, 1, act)
    if hasattr(strip, "action_slot") and strip.action_slot is None and act.slots:
        strip.action_slot = act.slots[0]
    track.mute = True
    for pb in arm.pose.bones:
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)


def export(path):
    want = dict(filepath=path, export_format="GLB", export_animations=True, export_animation_mode="NLA_TRACKS",
                export_image_format="WEBP", export_image_quality=88, export_jpeg_quality=88, export_extras=False,
                export_skins=True, export_yup=True, export_force_sampling=True,
                export_optimize_animation_size=True, export_def_bones=False)
    have = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    bpy.ops.export_scene.gltf(**{k: v for k, v in want.items() if k in have})


def preview(rig, cid, clips, out_dir):
    """One still per clip, front three-quarter view, for eyeballing deformation."""
    sc = bpy.context.scene
    arm = rig.arm
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.lens = 60
    cam.location = Vector((1.9, -5.0, 1.5))
    cam.rotation_euler = (Vector((0, 0, 1.08)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "TEXTURE"
    sc.render.resolution_x, sc.render.resolution_y = 420, 520
    sc.render.film_transparent = False
    ad = arm.animation_data
    paths = []
    for name, frac in (("idle", 0.0), ("walk", 0.3), ("wave", 0.5), ("blowkiss", 0.5), ("curtsy", 0.5), ("beckon", 0.5),
                       ("giggle", 0.45), ("dance", 0.3), ("pose", 0.5), ("shy", 0.5), ("bow", 0.5), ("cheer", 0.4), ("sit", 0.5)):
        for t in ad.nla_tracks:
            t.mute = t.name != name
            t.is_solo = False
        sc.frame_set(1 + int((len(clips[name]) - 1) * frac))
        path = os.path.join(out_dir, f"{cid}_{name}.png")
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        paths.append(path)
    print("PREVIEW", cid, " ".join(paths))


def build(cid, src, preview_dir):
    rel, arm_space, arm_r, leg_r, gown = CHARACTERS[cid]
    matches = glob.glob(os.path.join(ROOT, rel))
    if not matches:
        print("SKIP", cid, "no source file")
        return
    clear()
    arm, meshes = import_fbx(matches[0])
    if arm.animation_data:
        arm.animation_data_clear()
    prepare_mesh(arm, meshes)
    rig = Rig(arm)
    missing = [c for c in ("Hips", "Neck", "Head", "LeftArm", "LeftForeArm", "LeftHand", "LeftUpLeg", "RightFoot") if c not in rig.by_canon]
    if missing:
        raise RuntimeError(f"{cid}: unmapped bones {missing}")
    moved = clean_weights(rig, meshes, arm_r, leg_r, gown)
    cut = cut_webs(rig, meshes) if cid in WEBBED else 0
    print("CUT", cid, cut)
    shrink_textures()
    idle = retarget(rig, src, "idle", arm_space, gown)
    clips = {"idle": idle}
    for name in ("walk", "wave", "blowkiss", "giggle", "dance", "cheer", "sit"):
        clips[name] = retarget(rig, src, name, arm_space, gown)
    calm_torso(rig, idle, clips["giggle"], 0.4)
    calm_torso(rig, idle, clips["wave"], 0.55)
    clips["beckon"] = arms_only(rig, idle, retarget(rig, src, "beckon", arm_space, gown))
    for name in GESTURES:
        clips[name] = procedural(rig, idle, name, gown)
    for name, frames in clips.items():
        bake(rig, name, frames)
    if cid in WEBBED:
        print("STRETCHED", cid, cut_stretched(arm, meshes))
        for pb in arm.pose.bones:
            pb.rotation_quaternion = (1, 0, 0, 0)
            pb.location = (0, 0, 0)
    for t in arm.animation_data.nla_tracks:
        t.mute = False
    path = os.path.join(OUT, f"mascot_{cid}.glb")
    export(path)
    blob = open(path, "rb").read()
    print("BUILT", cid, "bytes", len(blob), "reweighted", moved, "private_path", b"/Users/" in blob,
          "tris", sum(len(p.vertices) - 2 for o in meshes for p in o.data.polygons), flush=True)
    if preview_dir:
        preview(rig, cid, clips, preview_dir)


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    preview_dir = None
    if "--preview" in argv:
        i = argv.index("--preview")
        preview_dir = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
        os.makedirs(preview_dir, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    src = sample_sources()
    for cid in argv or list(CHARACTERS):
        build(cid, src, preview_dir)


main()
