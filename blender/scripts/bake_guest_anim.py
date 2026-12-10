"""Bake Mixamo clips for the hand-rigged park guests -> web/assets/anim/guests_anim.{json,bin}.

    Blender -b --factory-startup --python-exit-code 1 -P bake_guest_anim.py

The web side (people/figures.js) owns the guest skeleton and skin weights; this file only carries motion.
Per frame, in three.js axes (Y up, facing +Z), as int16:
  17 x quaternion (x, y, z, w) / 32767  = the Mixamo bone's world rotation away from its T-pose rest
  hips offset (x, y, z) and foot lift, each / 10000, in units of the source rest hip height
"""
import array
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
from mathutils import Quaternion, Vector  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(ROOT, "animations", "mixamo_raw")
OUT = os.path.join(ROOT, "web", "assets", "anim")
FPS = 30
REST_FILE = "female_basic/x/Maria WProp J J Ong.fbx"

BONES = ["Hips", "Spine1", "Spine2", "Neck", "Head",
         "LeftArm", "LeftForeArm", "LeftHand", "RightArm", "RightForeArm", "RightHand",
         "LeftUpLeg", "LeftLeg", "LeftFoot", "RightUpLeg", "RightLeg", "RightFoot"]
# limb bones the web must re-aim from the guest's own rest direction to Mixamo's: bone -> child
CHILD = {"LeftArm": "LeftForeArm", "LeftForeArm": "LeftHand", "LeftHand": "LeftHandMiddle1",
         "RightArm": "RightForeArm", "RightForeArm": "RightHand", "RightHand": "RightHandMiddle1",
         "LeftUpLeg": "LeftLeg", "LeftLeg": "LeftFoot", "RightUpLeg": "RightLeg", "RightLeg": "RightFoot"}

#            clip: (file, max seconds)
CLIPS = {
    "walk_f": ("female_basic/x/walking.fbx", 4),
    "walk_m": ("singles/Walking.fbx", 4),
    "idle": ("female_basic/x/idle.fbx", 8),
    "shift": ("gestures/x/weight shift.fbx", 6),
    "talk": ("singles/Talking.fbx", 7),
    "nod": ("gestures/x/head nod yes.fbx", 4),
    "happy": ("gestures/x/happy hand gesture.fbx", 4),
    "laugh": ("singles/Laughing.fbx", 6),
    "wave": ("singles/Waving Gesture.fbx", 4),
    "clap": ("singles/Clapping.fbx", 4),
    "cheer": ("singles/Cheering.fbx", 5),
    "dance": ("singles/Samba Dancing.fbx", 8),
    "drink": ("singles/Drinking.fbx", 9),
    "phone": ("singles/Texting While Standing.fbx", 8),
    "sit": ("singles/Sitting Idle.fbx", 7),
}


def canon(name):
    return name.split(":")[-1]


def import_fbx(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS
    bpy.ops.import_scene.fbx(filepath=path)
    return next(o for o in bpy.data.objects if o.type == "ARMATURE")


def to3(v):
    return Vector((v.x, v.z, -v.y))


def q3(q):
    return (q.x, q.z, -q.y, q.w)


def main():
    arm = import_fbx(os.path.join(RAW, REST_FILE))
    mw = arm.matrix_world
    rest_q = {canon(b.name): (mw @ b.matrix_local).decompose()[1] for b in arm.data.bones}
    rest_p = {canon(b.name): mw @ b.head_local for b in arm.data.bones}
    hip_h = rest_p["Hips"].z
    foot_rest = min(rest_p["LeftFoot"].z, rest_p["RightFoot"].z)
    dirs = {c: list(to3((rest_p[child] - rest_p[c]).normalized())) for c, child in CHILD.items()}

    data = array.array("h")
    meta = {"bones": BONES, "fps": FPS, "dirs": dirs, "clips": {}}
    start = 0
    for clip, (rel, seconds) in CLIPS.items():
        path = os.path.join(RAW, rel)
        if not os.path.exists(path):
            print("MISSING", clip, rel)
            continue
        arm = import_fbx(path)
        act = arm.animation_data.action
        f0, f1 = (int(round(v)) for v in act.frame_range)
        f1 = min(f1, f0 + seconds * FPS)
        pose = {canon(pb.name): pb for pb in arm.pose.bones}
        frames = []
        for f in range(f0, f1 + 1):
            bpy.context.scene.frame_set(f)
            mw = arm.matrix_world
            q = [(mw @ pose[n].matrix).decompose()[1] @ rest_q[n].inverted() for n in BONES]
            hips = mw @ pose["Hips"].head
            lift = min((mw @ pose["LeftFoot"].head).z, (mw @ pose["RightFoot"].head).z) - foot_rest
            frames.append((q, hips.copy(), lift))

        first, last = frames[0][1], frames[-1][1]
        travel = Vector((last.x - first.x, last.y - first.y, 0))
        stride = travel.length / hip_h if clip.startswith("walk") else 0.0
        mean = sum((h for _, h, _ in frames), Vector()) / len(frames)
        n = len(frames)
        out = []
        for i, (q, h, lift) in enumerate(frames):
            if clip.startswith("walk"):  # play in place: take the steady forward travel out
                t = i / max(1, n - 1)
                flat = h - first.lerp(last, t)
            else:
                flat = h - mean
            off = Vector((flat.x, flat.y, h.z - rest_p["Hips"].z)) / hip_h
            out.append((q, to3(off), lift / hip_h))

        if clip.startswith("walk"):
            out = out[:-1]  # the last frame repeats the first, one stride on
        else:  # ease the tail back into the first frame so the loop has no pop
            blend = min(12, len(out) // 3)
            q0, off0, lift0 = out[0]
            for k in range(blend):
                i = len(out) - blend + k
                w = (k + 1) / (blend + 1)
                q, off, lift = out[i]
                out[i] = ([a.slerp(b, w) for a, b in zip(q, q0)], off.lerp(off0, w), lift + (lift0 - lift) * w)

        for q, off, lift in out:
            for quat in q:
                data.extend(int(round(max(-1, min(1, v)) * 32767)) for v in q3(quat))
            data.extend(int(round(max(-3, min(3, v)) * 10000)) for v in (off.x, off.y, off.z, lift))
        meta["clips"][clip] = {"start": start, "frames": len(out), "stride": round(stride, 4)}
        start += len(out)
        print("BAKED", clip, len(out), "stride", round(stride, 3), "hips_y", round(out[len(out) // 2][1].y, 3), flush=True)

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "guests_anim.bin"), "wb") as f:
        data.tofile(f)
    with open(os.path.join(OUT, "guests_anim.json"), "w") as f:
        json.dump(meta, f)
    print("DONE frames", start, "bytes", len(data) * 2)


main()
