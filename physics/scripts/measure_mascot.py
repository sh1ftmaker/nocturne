# blender -b --python scripts/measure_mascot.py -- <glb> [<glb> ...]
# Measures a Mixamo-rigged mascot GLB in its bind pose: overall height, and the bounding box of the
# vertices that are skinned mostly to each group of bones (head, torso, upper arm, forearm, hand, thigh,
# shin, foot). Vertices are taken in mesh space, which for a glTF skin is the bind space of the armature.
import bpy, sys, json
import numpy as np
GROUPS = {
    "head": ["Head", "HeadTop_End", "Neck"], "torso": ["Hips", "Spine", "Spine1", "Spine2", "LeftShoulder", "RightShoulder"],
    "upper_arm": ["LeftArm"], "forearm": ["LeftForeArm"], "hand": ["LeftHand*"],
    "thigh": ["LeftUpLeg"], "shin": ["LeftLeg"], "foot": ["LeftFoot", "LeftToeBase", "LeftToe_End"],
}
def match(bone, pats):
    b = bone.split(":")[-1]
    return any(b == p or (p.endswith("*") and b.startswith(p[:-1])) for p in pats)
out = {}
for path in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    info = {"objects": []}
    allp = []
    grp_pts = {g: [] for g in GROUPS}
    arm = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"][0]
    info["armature_scale"] = [round(s, 4) for s in arm.matrix_world.to_scale()]
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        skinned = any(m.type == "ARMATURE" for m in ob.modifiers)
        P = np.array([tuple(v.co) for v in ob.data.vertices])
        info["objects"].append([ob.name, skinned, len(P), P.min(0).round(2).tolist(), P.max(0).round(2).tolist()])
        if not skinned:
            continue
        allp.append(P)
        names = [g.name for g in ob.vertex_groups]
        for v in ob.data.vertices:
            w = {}
            for ge in v.groups:
                for g, pats in GROUPS.items():
                    if match(names[ge.group], pats):
                        w[g] = w.get(g, 0.0) + ge.weight
            for g, val in w.items():
                if val > 0.6:
                    grp_pts[g].append(tuple(v.co))
    P = np.concatenate(allp)
    info["bbox_min"] = P.min(0).round(3).tolist(); info["bbox_max"] = P.max(0).round(3).tolist()
    info["groups"] = {}
    for g, pts in grp_pts.items():
        if pts:
            Q = np.array(pts)
            info["groups"][g] = {"n": len(Q), "min": Q.min(0).round(3).tolist(), "max": Q.max(0).round(3).tolist(),
                                 "size": (Q.max(0) - Q.min(0)).round(3).tolist()}
    info["bones"] = {b.name.split(":")[-1]: [round(c, 3) for c in b.head_local] for b in arm.data.bones
                     if "Hand" not in b.name or b.name.endswith("Hand")}
    out[path.split("/")[-1]] = info
print("MEASURE_JSON " + json.dumps(out))
