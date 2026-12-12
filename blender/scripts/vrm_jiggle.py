# VRM spring bones for the chest and the seat.
#
# The park already simulates VRMC_springBone (people/vrmActor.js). This adds a short
# spring chain on each breast and each glute, parented to the upper chest and the
# hips. The head of the bone sits on the chest wall or the back of the pelvis and
# the tail sits in the apex, so a step nods the outer mass instead of twisting it.
# Weight is heavy at the tail and gone by the base, which stays on the torso.
# Erza already has breast bones; those are re-aimed and repainted with the same rule.
#
#   blender -b --factory-startup --python-exit-code 1 -P blender/scripts/vrm_jiggle.py -- --out /tmp/vrm_jiggle
#
# Writes one .vrm per avatar into --out, plus report.json. Does not replace the
# files in web/assets/vrm. Textures are copied back from the source after export
# so the glTF exporter cannot recompress them.

import json
import math
import struct
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path("/bigdata/agent-tom/projects/nocturne/web/assets/vrm")
MODELS = [
    "darkness.vrm", "erza.vrm", "erza-sculpted.vrm", "plush.vrm",
    "jezza.vrm", "juno.vrm", "morwenna.vrm", "sunniva.vrm", "wren.vrm",
]

# Model-space spring settings. The runtime multiplies stiffness, gravity and
# radii by the avatar's scale, and the bone length scales with it, so the angle
# is the same on the unscaled file. Drag is not scaled.
# Stiffness is a fixed pull in metres per second along the rest direction, then
# the tail is put back on the bone length. It is not a Hooke spring. Drag keeps
# (1 - drag) of the tail velocity each frame. Gravity stays 0: a pull downward
# would sag the sculpted rest pose.
# 1.5 barely leaves rest on a walk. 0.18 keeps most of the velocity, so the mass
# swings like a pendulum. These come back in one motion: a 2.5 cm walk lags the
# tip by about a centimetre and a half, and a step is done inside a third of a second.
BREAST = dict(stiff=0.55, drag=0.66, hit=0.02)
BUTT = dict(stiff=0.65, drag=0.72, hit=0.032)

TORSO_KEYS = ("hips", "spine", "chest", "upperChest", "neck",
              "leftUpperArm", "rightUpperArm", "leftShoulder", "rightShoulder",
              "leftUpperLeg", "rightUpperLeg")


def enable_addon():
    bpy.ops.preferences.addon_enable(module="bl_ext.blender_org.vrm")
    from bl_ext.blender_org.vrm.editor.extension_accessor import get_armature_extension
    from bl_ext.blender_org.vrm.editor.spring_bone1.handler import update_pose_bone_rotations
    return get_armature_extension, update_pose_bone_rotations


def wipe():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.armatures,
                 bpy.data.actions, bpy.data.node_groups, bpy.data.curves):
        for block in list(coll):
            coll.remove(block)


def humanoid(arm, get_armature_extension):
    ext = get_armature_extension(arm.data)
    hb = ext.vrm1.humanoid.human_bones.human_bone_name_to_human_bone()
    return {name.value: bone.node.bone_name for name, bone in hb.items() if bone.node.bone_name}, ext


def axes(arm, hum):
    def head(key):
        b = arm.data.bones[hum[key]]
        return arm.matrix_world @ b.head_local

    hips, chest = head("hips"), head("chest")
    up = (chest - hips).normalized()
    left = head("leftUpperArm") - hips
    left = (left - up * left.dot(up)).normalized()
    front = left.cross(up).normalized()
    return hips, up, left, front


def bone_world(arm, name):
    b = arm.data.bones[name]
    return arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local


def scalars(point, origin, up, left, front):
    d = point - origin
    return d.dot(left), d.dot(up), d.dot(front)


def compose(origin, up, left, front, side, height, forward):
    return origin + left * side + up * height + front * forward


def read_weights(obj):
    names = [g.name for g in obj.vertex_groups]
    rows = []
    for v in obj.data.vertices:
        row = {}
        for g in v.groups:
            if g.weight > 1e-4 and g.group < len(names):
                row[names[g.group]] = g.weight
        rows.append(row)
    return rows


def world_cos(obj):
    mw = obj.matrix_world
    flat = [0.0] * (len(obj.data.vertices) * 3)
    obj.data.vertices.foreach_get("co", flat)
    return [mw @ Vector(flat[i:i + 3]) for i in range(0, len(flat), 3)]


def body_mesh(objects, hum):
    """The skinned mesh that actually carries the torso, not the hair or the skirt chains."""
    want = {hum[k] for k in ("chest", "upperChest") if k in hum}
    best, best_mass = None, -1.0
    for obj in objects:
        if obj.type != "MESH":
            continue
        idx = {g.name: g.index for g in obj.vertex_groups}
        if not want.intersection(idx):
            continue
        mass = 0.0
        use = [idx[n] for n in want if n in idx]
        for v in obj.data.vertices:
            for g in v.groups:
                if g.group in use:
                    mass += g.weight
        if mass > best_mass:
            best, best_mass = obj, mass
    return best


def cluster(cands, sign):
    """Centroid of the outer shell. The hip band also contains the belly, and averaging that band parks the seat on the front of the hip."""
    if len(cands) < 15:
        return None
    if sign < 0:
        extreme = min(t[2] for t in cands)
        # A coat hem is a few verts past the seat. Skip that lip when a thicker shell sits just inward.
        bins = []
        for i in range(10):
            lo = extreme + i * 0.015
            hi = lo + 0.015
            bins.append([t for t in cands if lo <= t[2] < hi])
        start = 0
        while start < 6 and len(bins[start]) < 18:
            later = bins[start + 1:start + 7]
            thick = max((len(b) for b in later), default=0)
            # Only step past a lip when a much thicker shell sits inward of it.
            if thick < max(24, len(bins[start]) * 3):
                break
            start += 1
        shell = [t for b in bins[start:start + 3] for t in b]
        if len(shell) < 20:
            shell = [t for t in cands if t[2] <= extreme + 0.045]
    else:
        extreme = max(t[2] for t in cands)
        depth = lambda t: extreme - t[2]
        shell = [t for t in cands if depth(t) <= 0.035]
        if len(shell) < 20:
            shell = sorted(cands, key=depth)[:max(24, len(cands) // 6)]
    if len(shell) < 15:
        return None
    n = float(len(shell))
    return (
        sum(abs(t[0]) for t in shell) / n,
        sum(t[1] for t in shell) / n,
        sum(t[2] for t in shell) / n,
        len(cands),
    )


def region_candidates(cos, weights, origin, up, left, front, donors, arm_names, h0, h1, side_sign, side_lo=0.03, side_hi=0.12):
    out = []
    for i, co in enumerate(cos):
        w = weights[i]
        if sum(w.get(n, 0.0) for n in arm_names) > 0.25:
            continue
        if sum(w.get(n, 0.0) for n in donors) < 0.35:
            continue
        side, height, forward = scalars(co, origin, up, left, front)
        if not (h0 <= height <= h1):
            continue
        if side_sign > 0 and not (side_lo <= side <= side_hi):
            continue
        if side_sign < 0 and not (-side_hi <= side <= -side_lo):
            continue
        out.append((side, height, forward, i))
    return out


def smooth(nd):
    if nd >= 1.0:
        return 0.0
    t = 1.0 - nd
    return t * t * (3.0 - 2.0 * t)


def influence(side, height, forward, tail, head, radius):
    """Heavy at the apex, nothing at the base. tail and head are (side, height, forward)."""
    dx = side - tail[0]
    dy = height - tail[1]
    dz = forward - tail[2]
    dist = math.sqrt(dx * dx + dy * dy + dz * dz)
    if dist >= radius:
        return 0.0
    radial = smooth(dist / radius)
    bx, by, bz = tail[0] - head[0], tail[1] - head[1], tail[2] - head[2]
    span = bx * bx + by * by + bz * bz
    if span < 1e-8:
        return 0.0
    along = ((side - head[0]) * bx + (height - head[1]) * by + (forward - head[2]) * bz) / span
    # Inside the chest wall the torso should not follow the spring.
    if along < 0.32:
        return 0.0
    u = min(1.0, (along - 0.32) / 0.58)
    axial = u * u * (3.0 - 2.0 * u)
    return radial * axial * 0.84


def steal(weights, cos, origin, up, left, front, donors, name, tail, head, radius):
    """Move a share of the donor bones' weight onto `name`. tail/head are (side, height, forward)."""
    changed = 0
    peak = 0.0
    for i, co in enumerate(cos):
        side, height, forward = scalars(co, origin, up, left, front)
        # a left bone only takes left vertices, and the reverse
        if tail[0] > 0.0 and side < 0.008:
            continue
        if tail[0] < 0.0 and side > -0.008:
            continue
        inf = influence(side, height, forward, tail, head, radius)
        if inf < 0.04:
            continue
        row = weights[i]
        donor_sum = sum(row.get(n, 0.0) for n in donors)
        if donor_sum < 0.05:
            continue
        for n in donors:
            if n in row:
                row[n] *= (1.0 - inf)
                if row[n] < 1e-4:
                    del row[n]
        row[name] = row.get(name, 0.0) + donor_sum * inf
        # keep the four strongest influences, glTF's default
        if len(row) > 4:
            keep = sorted(row.items(), key=lambda kv: -kv[1])[:4]
            total = sum(v for _, v in keep) or 1.0
            weights[i] = {n: v / total for n, v in keep}
            row = weights[i]
        else:
            total = sum(row.values()) or 1.0
            if abs(total - 1.0) > 1e-3:
                for n in list(row):
                    row[n] /= total
        changed += 1
        peak = max(peak, row.get(name, 0.0))
    return changed, peak


def paint_clothing(body, jobs, origin, up, left, front):
    """A skirt shell skinned to the hips sits outside the body. Give that shell the same seat springs."""
    out = {}
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj == body or not jobs:
            continue
        rows = read_weights(obj)
        before = [dict(row) for row in rows]
        cos = world_cos(obj)
        touched = 0
        for donors, name, tail, head, radius in jobs:
            changed, _peak = steal(rows, cos, origin, up, left, front, donors, name, tail, head, radius)
            touched += changed
        if touched:
            write_changed(obj, before, rows)
            out[obj.name] = touched
    return out


def write_changed(obj, before, after):
    names = [g.name for g in obj.vertex_groups]
    have = set(names)
    for row in after:
        for n in row:
            if n not in have:
                obj.vertex_groups.new(name=n)
                have.add(n)
    groups = {g.name: g for g in obj.vertex_groups}
    n = 0
    for i, (old, new) in enumerate(zip(before, after)):
        if old == new:
            continue
        for g in groups.values():
            g.remove([i])
        for name, weight in new.items():
            if weight > 1e-4:
                groups[name].add([i], weight, "REPLACE")
        n += 1
    return n


def release_bone(weights, name, donors):
    """Give a bone's weight back to the torso so a fresh paint does not stack on the old one."""
    for row in weights:
        held = row.pop(name, None)
        if not held:
            continue
        have = [n for n in donors if n in row]
        target = max(have, key=lambda n: row[n]) if have else donors[0]
        row[target] = row.get(target, 0.0) + held


def aim_bone(arm, name, parent_name, head_w, tail_w):
    """Point `name` from head_w to tail_w, creating it under parent_name when it is new."""
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    ed = arm.data.edit_bones
    inv = arm.matrix_world.inverted()
    if name in ed:
        root = ed[name]
        root.use_connect = False
    else:
        root = ed.new(name)
        root.parent = ed[parent_name]
        root.use_connect = False
        root.use_deform = True
    root.head = inv @ head_w
    root.tail = inv @ tail_w
    try:
        root.align_roll(Vector((0.0, 0.0, 1.0)))
    except Exception:
        pass
    direction = (root.tail - root.head).normalized()
    end = None
    for child in root.children:
        if child.use_connect or child.name.endswith("_end") or "End" in child.name:
            end = child
            break
    if end is None:
        end = ed.new(name + "_end")
        end.parent = root
        end.use_deform = True
    end.use_connect = False
    end.head = root.tail.copy()
    end.tail = root.tail + direction * max(0.02, root.length * 0.4)
    end.use_connect = True
    bpy.ops.object.mode_set(mode="OBJECT")


def gravity_dir(ext):
    for sp in ext.spring_bone1.springs:
        for j in sp.joints:
            d = tuple(j.gravity_dir)
            if abs(d[0]) + abs(d[1]) + abs(d[2]) > 0.5:
                return d
    return (0.0, 0.0, -1.0)


def find_spring(ext, name):
    for sp in ext.spring_bone1.springs:
        if sp.vrm_name == name:
            return sp
    return None


def set_spring(ext, name, bones, stiff, drag, hit, gdir):
    spring = find_spring(ext, name)
    if spring is None:
        spring = ext.spring_bone1.add_spring()
        spring.vrm_name = name
    while len(spring.joints) < len(bones):
        spring.add_joint()
    while len(spring.joints) > len(bones):
        spring.joints.remove(len(spring.joints) - 1)
    for i, bone in enumerate(bones):
        j = spring.joints[i]
        j.node.bone_name = bone
        j.stiffness = stiff
        j.drag_force = drag
        j.gravity_power = 0.0
        j.gravity_dir = gdir
        j.hit_radius = hit if i == 0 else hit * 0.5
    return spring


def chain_of(arm, root_name):
    bone = arm.data.bones[root_name]
    kids = [c.name for c in bone.children if c.name.endswith("_end") or "End" in c.name or c.name.endswith("end")]
    if not kids and bone.children:
        kids = [bone.children[0].name]
    if not kids:
        raise RuntimeError(f"{root_name} has no end bone")
    return [root_name, kids[0]]


def clear_pose(arm, ext):
    arm.location = (0.0, 0.0, 0.0)
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)
        if pb.rotation_mode == "QUATERNION":
            pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        elif pb.rotation_mode == "AXIS_ANGLE":
            pb.rotation_axis_angle = (0.0, 0.0, 1.0, 0.0)
        else:
            pb.rotation_euler = (0.0, 0.0, 0.0)
    for sp in ext.spring_bone1.springs:
        for j in sp.joints:
            j.animation_state.initialized_as_tail = False
    bpy.context.view_layer.update()


def bone_degrees(pb):
    if pb.rotation_mode == "QUATERNION":
        return math.degrees(pb.rotation_quaternion.angle)
    if pb.rotation_mode == "AXIS_ANGLE":
        return math.degrees(abs(pb.rotation_axis_angle[0]))
    return math.degrees(pb.rotation_euler.to_quaternion().angle)


def deformed_local(obj, index, arm, parent_name):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    try:
        world = obj.matrix_world @ mesh.vertices[index].co
    finally:
        ev.to_mesh_clear()
    pb = arm.pose.bones[parent_name]
    return (arm.matrix_world @ pb.matrix).inverted() @ world


def jiggle_test(arm, obj, ext, update, parent_for, watch, heavy):
    """A walk-sized bob, about 2.5 cm at 1.8 Hz. Springs lag in world space."""
    ext.spring_bone1.enable_animation = True
    clear_pose(arm, ext)
    for _ in range(3):
        update(bpy.context, 1.0 / 60.0)
        bpy.context.view_layer.update()
    rest = {name: deformed_local(obj, idx, arm, parent_for[name]) for name, idx in heavy.items()}
    peak = {name: 0.0 for name in watch}
    peak_mesh = {name: 0.0 for name in heavy}
    for i in range(72):
        arm.location.z = 0.025 * math.sin(i * 0.188496)
        arm.location.x = 0.012 * math.sin(i * 0.094248)
        bpy.context.view_layer.update()
        update(bpy.context, 1.0 / 60.0)
        bpy.context.view_layer.update()
        for name in watch:
            peak[name] = max(peak[name], bone_degrees(arm.pose.bones[name]))
        for name, idx in heavy.items():
            delta = (deformed_local(obj, idx, arm, parent_for[name]) - rest[name]).length
            peak_mesh[name] = max(peak_mesh[name], delta)
    clear_pose(arm, ext)
    ext.spring_bone1.enable_animation = False
    return {k: round(v, 2) for k, v in peak.items()}, {k: round(v * 1000.0, 2) for k, v in peak_mesh.items()}


def heaviest(weights, name):
    best_i, best_w = None, 0.0
    for i, row in enumerate(weights):
        w = row.get(name, 0.0)
        if w > best_w:
            best_i, best_w = i, w
    return best_i


def glb_load(path):
    data = Path(path).read_bytes()
    length = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + length])
    blob_at = 20 + length
    blen = struct.unpack_from("<I", data, blob_at)[0]
    return doc, bytearray(data[blob_at + 8:blob_at + 8 + blen])


def glb_save(path, doc, blob):
    head = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
    head += b" " * ((4 - len(head) % 4) % 4)
    blob = bytes(blob)
    blob += b"\x00" * ((4 - len(blob) % 4) % 4)
    doc["buffers"][0]["byteLength"] = len(blob)
    # re-dump after the length is known
    head = json.dumps(doc, separators=(",", ":"), ensure_ascii=False).encode()
    head += b" " * ((4 - len(head) % 4) % 4)
    total = 28 + len(head) + len(blob)
    out = struct.pack("<4sII", b"glTF", 2, total) + struct.pack("<I4s", len(head), b"JSON") + head
    out += struct.pack("<I4s", len(blob), b"BIN\x00") + blob
    Path(path).write_bytes(out)


def restore_images(src, dst):
    """Put the source file's texture bytes back, matched by image name."""
    odoc, oblob = glb_load(src)
    ndoc, nblob = glb_load(dst)
    original = {}
    for image in odoc.get("images", []):
        view = odoc["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        original[image.get("name")] = (image.get("mimeType"), bytes(oblob[start:start + view["byteLength"]]))
    replaced = []
    chunks = []
    cursor = 0
    for index, view in enumerate(ndoc["bufferViews"]):
        start = view.get("byteOffset", 0)
        chunk = bytes(nblob[start:start + view["byteLength"]])
        for image in ndoc.get("images", []):
            if image.get("bufferView") != index:
                continue
            pair = original.get(image.get("name"))
            if not pair:
                continue
            mime, raw = pair
            if mime != image.get("mimeType"):
                raise RuntimeError(f"image {image.get('name')} mime {image.get('mimeType')} != source {mime}")
            chunk = raw
            replaced.append(image.get("name"))
        pad = (4 - cursor % 4) % 4
        cursor += pad
        view["byteOffset"] = cursor
        view["byteLength"] = len(chunk)
        chunks.append(b"\x00" * pad + chunk)
        cursor += len(chunk)
    missing = sorted(set(original) - set(replaced))
    if missing:
        raise RuntimeError(f"export dropped images: {missing}")
    glb_save(dst, ndoc, b"".join(chunks))
    return replaced


def stats(path):
    doc, _ = glb_load(path)
    vrm = doc["extensions"]["VRMC_vrm"]
    exprs = vrm.get("expressions") or {}
    preset = exprs.get("preset") or {}
    custom = exprs.get("custom") or {}
    binds = 0
    for group in list(preset.values()) + list(custom.values()):
        binds += len(group.get("morphTargetBinds") or [])
    springs = doc["extensions"]["VRMC_springBone"].get("springs") or []
    hum = (vrm.get("humanoid") or {}).get("humanBones") or {}
    nodes = doc["nodes"]
    return {
        "meshes": len(doc["meshes"]),
        "nodes": len(nodes),
        "images": sorted(im.get("name") for im in doc.get("images", [])),
        "extensions": sorted(doc.get("extensionsUsed") or []),
        "preset": sorted(preset),
        "custom": len(custom),
        "binds": binds,
        "springs": sorted(sp.get("name") or "" for sp in springs),
        "meta": (vrm.get("meta") or {}).get("name"),
        "human": {k: nodes[v["node"]]["name"] for k, v in hum.items() if isinstance(v, dict) and "node" in v},
        "verts": sum(doc["accessors"][p["attributes"]["POSITION"]]["count"] for m in doc["meshes"] for p in m["primitives"]),
    }


def compare_stats(before, after):
    problems = []
    for key in ("meshes", "custom", "binds", "meta"):
        if before[key] != after[key]:
            problems.append(f"{key}: {before[key]} -> {after[key]}")
    if before["preset"] != after["preset"]:
        problems.append("expression presets changed")
    lost = set(before["extensions"]) - set(after["extensions"])
    if lost:
        problems.append(f"lost extensions {sorted(lost)}")
    lost_springs = set(before["springs"]) - set(after["springs"])
    if lost_springs:
        problems.append(f"lost springs {sorted(lost_springs)[:8]}")
    if abs(after["verts"] - before["verts"]) / max(1, before["verts"]) > 0.02:
        problems.append(f"vert count {before['verts']} -> {after['verts']}")
    for bone in ("hips", "spine", "chest", "upperChest", "head"):
        if before["human"].get(bone) != after["human"].get(bone):
            problems.append(f"humanoid {bone} changed")
    return problems


def heads(arm, names):
    out = {}
    for name in names:
        if name in arm.data.bones:
            head, _tail = bone_world(arm, name)
            out[name] = (round(head.x, 4), round(head.y, 4), round(head.z, 4))
    return out


def process(path, out_dir, get_armature_extension, update):
    print("IMPORT", path.name, flush=True)
    wipe()
    before = stats(path)
    result = bpy.ops.import_scene.vrm(
        filepath=str(path),
        use_addon_preferences=False,
        extract_textures_into_folder=False,
        set_shading_type_to_material_on_import=False,
        set_view_transform_to_standard_on_import=False,
        enable_mtoon_outline_preview=False,
    )
    if result != {"FINISHED"}:
        raise RuntimeError(f"import {result}")
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    hum, ext = humanoid(arm, get_armature_extension)
    origin, up, left, front = axes(arm, hum)
    ref_heads = heads(arm, [hum[k] for k in ("hips", "chest", "upperChest", "head", "leftUpperArm") if k in hum])

    obj = body_mesh(bpy.data.objects, hum)
    weights = read_weights(obj)
    before_weights = [dict(row) for row in weights]
    cos = world_cos(obj)

    def height_of(key):
        return scalars(bone_world(arm, hum[key])[0], origin, up, left, front)[1]

    h_chest, h_upper, h_neck = height_of("chest"), height_of("upperChest"), height_of("neck")
    donors_breast = [hum[k] for k in ("chest", "upperChest", "spine") if k in hum]
    # The glute shell is weighted to the thighs as well as the pelvis.
    donors_butt = [hum[k] for k in ("hips", "spine", "leftUpperLeg", "rightUpperLeg") if k in hum]
    arm_names = [hum[k] for k in ("leftShoulder", "rightShoulder", "leftUpperArm", "rightUpperArm", "neck") if k in hum]

    breast_band = (h_chest + 0.25 * (h_upper - h_chest), h_upper + 0.42 * (h_neck - h_upper))
    butt_band = (-0.11, 0.08)

    report = {"file": path.name, "body": obj.name, "verts": len(cos),
              "breast_band": [round(x, 3) for x in breast_band], "butt_band": [round(x, 3) for x in butt_band],
              "placed": {}, "weights": {}, "springs": {}}

    gdir = gravity_dir(ext)
    made = []
    seat_paint = []

    def place_pair(kind, band, donors, settings, parent_key, backward):
        sign = -1 if backward else 1
        measured = {}
        side_lo, side_hi = (0.02, 0.14) if backward else (0.03, 0.12)
        for side_name, side_sign in (("L", 1), ("R", -1)):
            cands = region_candidates(
                cos, weights, origin, up, left, front, donors, arm_names,
                band[0], band[1], side_sign, side_lo, side_hi,
            )
            measured[side_name] = cluster(cands, sign)
        if backward and measured.get("L") and measured.get("R"):
            # One side with no posterior shell (a skirt ate it) takes the other side's depth.
            for weak, strong in (("L", "R"), ("R", "L")):
                if measured[weak][2] > -0.03 and measured[strong][2] < -0.05:
                    src, dst = measured[strong], measured[weak]
                    measured[weak] = (dst[0], src[1], src[2], dst[3])
            for side_name, sample in measured.items():
                if sample is None or sample[2] > -0.03:
                    raise RuntimeError(f"{kind}_{side_name} shell is not behind the hips: {sample}")
        good = [v for v in measured.values() if v]
        if not good:
            raise RuntimeError(f"no {kind} vertices on {obj.name}")
        # Each bone points out through its own apex. A shared head pulled toward the
        # midline makes one side aim sideways, and that rotation twists the mesh.
        report["placed"][kind] = {
            "samples": {k: (None if v is None else [round(x, 4) for x in v[:3]] + [v[3]]) for k, v in measured.items()},
            "bones": {},
        }
        parent = hum[parent_key]
        parent_f = scalars(bone_world(arm, parent)[0], origin, up, left, front)[2]
        bones = {}
        for side_name, side_sign in (("L", 1), ("R", -1)):
            own = measured.get(side_name)
            if not own:
                raise RuntimeError(f"no {kind}_{side_name} shell on {obj.name}")
            root = f"{kind}_{side_name}"
            apex_side = side_sign * own[0]
            apex_h, apex_f = own[1], own[2]
            if backward:
                # Tail in the cheek. Head on the back of the pelvis, a little higher, almost the same side.
                tail_s = (apex_side, apex_h, apex_f + 0.005)
                head_f = min(parent_f - 0.02, tail_s[2] + 0.075)
                head_s = (apex_side * 0.92, apex_h + 0.012, head_f)
            else:
                # Tail at the apex. Head on the chest wall, directly behind it.
                tail_s = (apex_side, apex_h, apex_f - 0.005)
                head_f = max(parent_f + 0.02, tail_s[2] - 0.08)
                head_s = (apex_side * 0.92, apex_h + 0.012, head_f)
            head_w = compose(origin, up, left, front, *head_s)
            tail_w = compose(origin, up, left, front, *tail_s)
            if (tail_w - head_w).length < 0.035:
                raise RuntimeError(f"{root} would be shorter than 3.5 cm")
            aim_bone(arm, root, parent, head_w, tail_w)
            made.append(root)
            bpy.context.view_layer.update()
            hw, tw = bone_world(arm, root)
            delta = tw - hw
            length = delta.length
            aim = delta.normalized()
            aim_s, aim_u, aim_f = aim.dot(left), aim.dot(up), aim.dot(front)
            report["placed"][kind]["bones"][root] = {
                "len": round(length, 3),
                "head": [round(x, 3) for x in head_s],
                "tail": [round(x, 3) for x in tail_s],
                "aim": [round(aim_s, 2), round(aim_u, 2), round(aim_f, 2)],
            }
            # Mostly straight out of the body. A sideways bone twists when it nods.
            if length > 0.13 or abs(aim_f) < 0.8 or abs(aim_s) > 0.4:
                raise RuntimeError(
                    f"{root} aim side {aim_s:.2f} up {aim_u:.2f} front {aim_f:.2f} len {length:.3f}"
                )
            chain = chain_of(arm, root)
            set_spring(ext, f"{kind.lower()}_{side_name.lower()}", chain, settings["stiff"], settings["drag"], settings["hit"], gdir)
            if root in made:
                hw, tw = bone_world(arm, root)
                head_sc = scalars(hw, origin, up, left, front)
                tail_sc = scalars(tw, origin, up, left, front)
                # Wide enough to cover the cheek or the breast, not the whole hip.
                radius = 0.068 if backward else 0.052
                changed, peak = steal(weights, cos, origin, up, left, front, donors, root, tail_sc, head_sc, radius)
                report["weights"][root] = {"verts": changed, "peak": round(peak, 3),
                                           "tail": [round(x, 4) for x in tail_sc],
                                           "radius": round(radius, 3)}
                if changed < 16 or peak < 0.45:
                    raise RuntimeError(f"{root} took weight on {changed} verts, peak {peak:.2f}")
                if backward:
                    seat_paint.append((donors, root, tail_sc, head_sc, radius))
            bones[root] = (chain, parent)
        return bones

    # An existing breast bone (Erza) is re-aimed and repainted. Releasing its
    # weight first keeps the new paint from stacking on the old one.
    if "Breast_L" in arm.data.bones and "Breast_R" in arm.data.bones:
        for side_name in ("L", "R"):
            release_bone(weights, f"Breast_{side_name}", donors_breast)
    breast_bones = place_pair("Breast", breast_band, donors_breast, BREAST, "upperChest", False)

    butt_bones = place_pair("Butt", butt_band, donors_butt, BUTT, "hips", True)
    written = write_changed(obj, before_weights, weights)
    report["weights"]["rewritten"] = written
    report["weights"]["clothing"] = paint_clothing(obj, seat_paint, origin, up, left, front)

    # The simulation has to see the new weights.
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    watch = list(breast_bones) + list(butt_bones)
    parent_for = {}
    heavy = {}
    final_weights = read_weights(obj)
    for root, (chain, parent) in {**breast_bones, **butt_bones}.items():
        parent_for[root] = parent
        idx = heaviest(final_weights, root)
        if idx is None:
            # existing breast weights were not rewritten into `weights` if we skipped steal;
            # read_weights sees the file's original groups
            idx = heaviest(read_weights(obj), root)
        if idx is None:
            raise RuntimeError(f"{root} has no weighted vertex")
        heavy[root] = idx
    peak_deg, peak_mm = jiggle_test(arm, obj, ext, update, parent_for, watch, heavy)
    report["peak_degrees"] = peak_deg
    report["peak_mm"] = peak_mm
    problems = []
    for name, deg in peak_deg.items():
        if deg < 4.0:
            problems.append(f"{name} only swung {deg} deg")
        if deg > 28.0:
            problems.append(f"{name} swung {deg} deg")
    for name, mm in peak_mm.items():
        if mm < 2.0:
            problems.append(f"{name} mesh only moved {mm} mm")
        if mm > 40.0:
            problems.append(f"{name} mesh moved {mm} mm")
    if problems:
        print("JIGGLE", peak_deg, peak_mm, flush=True)
        raise RuntimeError("jiggle test: " + "; ".join(problems))

    clear_pose(arm, ext)
    bpy.ops.object.mode_set(mode="OBJECT")
    ext.vrm1.humanoid.pose = "restPositionPose"

    out = out_dir / path.name
    print("EXPORT", out, flush=True)
    exported = bpy.ops.export_scene.vrm(
        filepath=str(out),
        use_addon_preferences=False,
        export_invisibles=False,
        export_only_selections=False,
        enable_advanced_preferences=True,
        export_all_influences=False,
        export_lights=False,
        export_gltf_animations=False,
        export_try_sparse_sk=False,
        armature_object_name=arm.name,
        ignore_warning=True,
    )
    if exported != {"FINISHED"}:
        raise RuntimeError(f"export {exported}")
    restore_images(path, out)
    problems = compare_stats(before, stats(out))
    if problems:
        raise RuntimeError("export check failed: " + "; ".join(problems))

    # The exported skeleton has to land where the source skeleton was.
    wipe()
    bpy.ops.import_scene.vrm(
        filepath=str(out),
        use_addon_preferences=False,
        extract_textures_into_folder=False,
        set_shading_type_to_material_on_import=False,
        set_view_transform_to_standard_on_import=False,
        enable_mtoon_outline_preview=False,
    )
    arm2 = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    got = heads(arm2, list(ref_heads))
    drift = []
    for name, xyz in ref_heads.items():
        other = got.get(name)
        if not other:
            drift.append(f"missing {name}")
            continue
        err = math.dist(xyz, other)
        if err > 0.005:
            drift.append(f"{name} moved {err * 1000:.1f} mm")
    hum2, ext2 = humanoid(arm2, get_armature_extension)
    for root in list(breast_bones) + list(butt_bones):
        if root not in arm2.data.bones:
            drift.append(f"missing bone {root}")
    spring_names = {sp.vrm_name for sp in ext2.spring_bone1.springs}
    for needed in ("breast_l", "breast_r", "butt_l", "butt_r"):
        if needed not in spring_names:
            drift.append(f"missing spring {needed}")
    if drift:
        raise RuntimeError("reimport check failed: " + "; ".join(drift))
    # record the stiffness that actually landed
    for sp in ext2.spring_bone1.springs:
        if sp.vrm_name in ("breast_l", "breast_r", "butt_l", "butt_r") and sp.joints:
            j = sp.joints[0]
            report["springs"][sp.vrm_name] = {
                "bone": j.node.bone_name, "stiff": round(j.stiffness, 3),
                "drag": round(j.drag_force, 3), "hit": round(j.hit_radius, 4),
            }
    report["ok"] = True
    print("OK", path.name, report["peak_degrees"], report["peak_mm"], flush=True)
    return report


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out_dir = Path("/tmp/vrm_jiggle")
    picked = []
    if "--out" in argv:
        out_dir = Path(argv[argv.index("--out") + 1])
    for arg in argv:
        if arg.endswith(".vrm"):
            path = Path(arg)
            picked.append(path if path.is_file() else ROOT / path.name)
    targets = picked or [ROOT / name for name in MODELS]
    out_dir.mkdir(parents=True, exist_ok=True)
    get_armature_extension, update = enable_addon()
    reports = []
    for path in targets:
        try:
            reports.append(process(path, out_dir, get_armature_extension, update))
        except Exception:
            import traceback
            err = traceback.format_exc()
            print(err, flush=True)
            reports.append({"file": path.name, "ok": False, "error": err})
    (out_dir / "report.json").write_text(json.dumps(reports, indent=2))
    failed = [r["file"] for r in reports if not r.get("ok")]
    print("WROTE", out_dir / "report.json", "failed", failed, flush=True)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
