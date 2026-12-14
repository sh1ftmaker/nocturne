// A VRM avatar as a mascot body: same interface as people/actor.js (root, play, setBase, anim, shot,
// headPosition, update) plus what a VRM adds: expressions, blinking, eye look-at, spring-bone hair and
// cloth, and mouth shapes while a line is on screen.
//
// Scale. The model is scaled uniformly so the crown of her head stands at actor.js HEIGHT. three-vrm's
// spring bones work in world space but keep hit radii, collider radii, stiffness and gravity in the
// model's own metres, so those four are multiplied by the same factor here (otherwise the hair would
// hang softer and fall through her shoulders at 1.47x).
//
// Lighting. Whatever materials the file has become the park's plush (vrmLoad.js dressMesh, people/cloth.js).
//
// Cost. update() does nothing but timers while she is out of the camera's view; beyond FULL_RANGE she
// is posed without springs, face or eyes. One of a crew is cheaper still: see LEAN.
import * as THREE from 'three';
import { HEIGHT } from './actor.js';
import { VRMHumanBoneParentMap } from 'three-vrm';
import { fitClips } from './vrmRetarget.js';
import { measureBody } from './vrmMeasure.js';
import { attribute, job } from '../core/backroom.js';
import { Swing } from './swing.js';
import { dressMesh, frame, openVRM, uploadTextures } from './vrmLoad.js';
import { clamp, damp, wrapAngle } from './util.js';
import { AA, EE, FV, IH, OH, OU } from '../talk/mouths.js';
import { isTouch } from '../core/touch.js';

const CLIPS = ['idle', 'walk', 'wave', 'blowkiss', 'curtsy', 'beckon', 'giggle', 'dance', 'pose', 'shy', 'bow', 'cheer', 'sit'];
const FULL_RANGE = 42;   // metres: springs, face and eyes run inside this
// one of a crew (vrmCast.js count), by metres from the camera: shell fur within `fine`; hair and cloth move
// every frame within `swing`, every other frame within twice that; face and eyes within `face`
const LEAN = { fine: 5, swing: 7, face: 20 };
const LEAN_LOW = { fine: 0, swing: 4, face: 12 }; // low quality, and touch screens
const LOOK_RANGE = 8.5;  // she notices the guest inside this
const LOOK_KEEP = 10.5;  // and lets go beyond this
const WIND = 1.5;        // m/s of her own travel that hair and cloth feel; faster than that they come along
const DEG = Math.PI / 180;

// Expression weights per mood. The custom brow / eye / mouth shapes are mixed rather than the presets, so
// a mood can keep the eyes open (and blinking) or the mouth free for speech.
const MOODS = {
  neutral: {},
  relaxed: { brow_relaxed: 0.7, relaxed_mouth: 0.5 },
  smile: { brow_happy: 0.6, happy_mouth_closed: 0.9 },
  happy: { brow_happy: 1, happy_mouth: 0.7, happy_eye: 0.3 },
  joy: { brow_happy: 1, happy_mouth: 1, happy_eye: 1 },
  surprised: { brow_surprised: 1, surprised_eye: 1, surprised_mouth: 0.75 },
  // (blink_smile and happy_mouth_closed both at 1 pull the lash line inside her face: keep them under)
  shy: { brow_sad: 0.4, blink_smile: 0.85, happy_mouth_closed: 0.6 },
  wink: { brow_happy: 0.7, blink_smile_L: 1, happy_mouth: 0.55 },
  dreamy: { brow_relaxed: 1, relaxed_eye: 0.8, relaxed_mouth: 0.8 },
  // the rest are people/vrmFeel.js's
  noticed: { brow_surprised: 1, surprised_eye: 0.75, surprised_mouth: 0.15 },
  curious: { brow_surprised: 0.7, surprised_eye: 0.3, happy_mouth_closed: 0.5 },
  tender: { brow_relaxed: 0.6, relaxed_eye: 0.45, happy_mouth_closed: 0.7 },
  content: { brow_relaxed: 0.8, blink_smile: 0.9, happy_mouth_closed: 0.5 },
  smug: { brow_angry: 0.4, relaxed_eye: 0.8, happy_mouth_closed: 1 },
  flustered: { brow_sad: 1, surprised_eye: 0.6, surprised_mouth: 0.25 },
  pout: { brow_angry: 0.8, angry_eye: 0.4, angry_mouth: 1 },
  sad: { brow_sad: 1, sad_eye: 1, sad_mouth: 1 },
  determined: { brow_angry: 0.9, angry_eye: 0.6, happy_mouth_closed: 0.4 },
};
// and how she carries her head with it (radians: [chin down, towards her left shoulder]); half the face is under
// a fringe, so this is what reads from a few metres away
const TILT = {
  curious: [0, 0.2], tender: [0.05, 0.13], content: [0.1, 0.14], smug: [-0.1, -0.08], shy: [0.2, 0.1], flustered: [0.16, -0.1],
  pout: [0.1, -0.12], sad: [0.22, 0.06], determined: [0.06, 0], noticed: [-0.06, 0], surprised: [-0.1, 0], joy: [-0.08, 0.08], dreamy: [0.04, 0.12],
};

// A model without the fine shapes above wears the first of these it has all the shapes for: its own whole
// faces if it brought any, else the presets every VRM has. (Weights stay under 1: whole faces are strong.)
const PLAIN = {
  relaxed: [{ content: 0.35 }, { relaxed: 0.5 }],
  smile: [{ smile: 0.7 }, { happy: 0.35 }],
  happy: [{ smile: 1 }, { happy: 0.65 }],
  joy: [{ joy: 1 }, { happy: 1 }],
  surprised: [{ surprised: 0.9 }],
  shy: [{ content: 0.7, sad: 0.15 }, { relaxed: 0.6, sad: 0.25 }],
  wink: [{ wink: 1 }, { blinkLeft: 1, happy: 0.4 }],
  dreamy: [{ content: 0.7 }, { relaxed: 0.8 }],
  noticed: [{ surprised: 0.4 }],
  curious: [{ surprised: 0.2, smile: 0.3 }, { surprised: 0.25 }],
  tender: [{ content: 0.5, smile: 0.3 }, { relaxed: 0.6, happy: 0.2 }],
  content: [{ content: 1 }, { relaxed: 0.7, blink: 0.9 }],
  smug: [{ smug: 1 }, { happy: 0.3, angry: 0.15 }],
  flustered: [{ sad: 0.35, surprised: 0.2 }],
  pout: [{ sad: 0.4, angry: 0.35 }],
  sad: [{ sad: 0.8 }],
  determined: [{ fierce: 0.6 }, { angry: 0.4 }],
};
/** The moods as this model can make them: { mood: { expression: weight } }. */
function moodsFor(has) {
  const out = {};
  for (const [mood, mix] of Object.entries(MOODS)) {
    const can = (m) => Object.keys(m).every((name) => has[name]);
    out[mood] = can(mix) ? mix : (PLAIN[mood] || []).find(can) || {};
  }
  return out;
}

// what her face does during a gesture, unless the brain asks for something else
const ANIM_MOOD = {
  wave: 'happy', beckon: 'smile', blowkiss: 'wink', giggle: 'joy', cheer: 'joy', dance: 'happy',
  shy: 'shy', curtsy: 'smile', bow: 'dreamy', pose: 'smug', sit: 'relaxed',
};
const MOUTH = /mouth/;
const VISEMES = ['aa', 'ih', 'ou', 'ee', 'oh'];
// what a key of a recorded line (talk/mouths.js) is made of. Nobody has teeth on the lip for an F: a sliver of teeth
const LIPS = { aa: AA, ih: IH, ou: OU, ee: EE, oh: OH };
const SLIVER = 0.45;
const SMILE = 0.12;      // what is left of a mood's mouth in one that speaks; none of it on shut lips (M, B, P, a pause)
const SEAL = 0.2;        // m_close at 1 leaves a gap to whoever looks up at her, and the guest does
const LIP_LEAD = 0.02;   // seconds: a frame is seen about this long after it is worked out
const VOWEL = { a: 'aa', e: 'ee', i: 'ih', o: 'oh', u: 'ou', y: 'ih' };

// the names the hold rig asks for (mascotRig.js: the six's skeletons) -> VRM humanoid bones
const RIG_BONES = { Hips: 'hips', Spine: 'spine', Spine1: 'chest', Spine2: 'upperChest', Neck: 'neck', Head: 'head' };
for (const s of ['Left', 'Right']) {
  const v = s.toLowerCase();
  Object.assign(RIG_BONES, {
    [`${s}Arm`]: `${v}UpperArm`, [`${s}ForeArm`]: `${v}LowerArm`, [`${s}Hand`]: `${v}Hand`, [`${s}HandMiddle1`]: `${v}MiddleProximal`,
    [`${s}UpLeg`]: `${v}UpperLeg`, [`${s}Leg`]: `${v}LowerLeg`, [`${s}Foot`]: `${v}Foot`,
  });
}
// degrees each finger joint bends from flat to a fist
const FIST = { Proximal: [4, 74], Intermediate: [5, 88], Distal: [4, 52] };
const REST_CURL = 0.22; // hanging at her side

const UP = new THREE.Vector3(0, 1, 0);
const RIGHT = new THREE.Vector3(1, 0, 0);
const AHEAD = new THREE.Vector3(0, 0, 1);
const _v = new THREE.Vector3();
const _w = new THREE.Vector3();
const _q = new THREE.Quaternion();
const _q2 = new THREE.Quaternion();
const _m = new THREE.Matrix4();
const _frustum = new THREE.Frustum();
const _sphere = new THREE.Sphere();

// ------------------------------------------------------------------ the actor

export class VrmActor {
  constructor(id, color, ctx) {
    this.id = id;
    this.ctx = ctx;
    this.root = new THREE.Group();
    this.root.name = `mascot_${id}`;
    this.color = color;
    this.base = 'idle';
    this.shot = null;
    this.current = null;
    this.actions = {};
    this.mixer = null;
    this.vrm = null;
    this.layers = []; // poses laid over the clips on the normalized bones, before the look: { restore(), apply(dt) }
    this.poster = null;
    this.standin = null;
    this.speed = 0;
    this.time = Math.random() * 10;
    this.scale = 1;
    this.walkSpeed = 1.15; // metres a second at which the walk clip does not skate (measured on load)
    // head and eyes
    this.headYaw = 0;
    this.headPitch = 0;
    this.gaze = new THREE.Vector3();
    this.gazeSet = false;
    this.watching = false;
    this.glance = { left: 2, yaw: 0, pitch: 0 };
    this.avert = 0.25;       // 0 to 1: how often, and how far, her eyes leave the guest's face
    this.away = { left: 2.5, on: 0, x: 0, y: 0 };
    this.tilt = { down: 0, side: 0 };
    this.nodding = 0;        // seconds left of a nod
    // face
    this.face = {};          // expression name -> current weight
    this.mood = 'relaxed';   // what the brain wants
    this.beat = null;        // { mood, left }: a passing expression on top
    this.blink = { next: 1.5 + Math.random() * 3, t: -1, again: false };
    this.speech = null;      // { t, duration, env, vowels }
    this.mouth = { aa: 0, ih: 0, ou: 0, ee: 0, oh: 0 };
    this.line = null;        // the recording she is saying (talk/voices.js)
    this.lip = { parts: [], key: 0, on: 0, open: new Float32Array(8) }; // its mouth: see followLine()
    // level of detail
    this.hands = null; // { L: { joints, curl }, R }: see fingers()
    this.level = 2;
    this.wake = true;
    this.last = new THREE.Vector3(1e9, 0, 0);
    this.lastYaw = 0;
    this.stats = { level: 2, ms: 0, measured: null };
  }

  /** opts: { url, motion (a mascot GLB with the 13 clips), armDrop, crew (one of several bodies of this file),
   *  crown (metres from her soles to the top of her head, if something covers it), fine (names of meshes only worth drawing close up: shell fur), cloth (people/cloth.js) } */
  async load(world, { url, motion, armDrop = 0, crew = false, fine = [], crown: told = null, cloth = {} }) {
    const [{ vrm, pack }, source] = await Promise.all([openVRM(url, crew), motion ? world.load(motion) : null]);
    const known = pack?.known; // an earlier body of the same file has been through all this
    this.vrm = vrm;
    const model = vrm.scene;

    // ---- clips, while she still stands at the origin, unscaled
    let clips = {};
    let walkLocal = 0;
    if (known) {
      // the tracks name the first body's bones: the same keys, for hers
      const node = (name) => vrm.humanoid.getNormalizedBoneNode(name)?.uuid;
      for (const [name, clip] of Object.entries(known.clips)) {
        clips[name] = new THREE.AnimationClip(clip.name, clip.duration, clip.tracks.map((t) => {
          const dot = t.name.indexOf('.');
          return new t.constructor(`${node(known.bones[t.name.slice(0, dot)])}${t.name.slice(dot)}`, t.times, t.values);
        }));
      }
      walkLocal = known.walkLocal;
    } else if (source?.scene) {
      try {
        const r = await fitClips(source, vrm, { names: CLIPS, armDrop, parents: VRMHumanBoneParentMap }, motion);
        clips = r.clips;
        if (r.walkSpeed > 0.2) walkLocal = r.walkSpeed;
        this.stats.retarget = r.info;
      } catch (e) {
        console.warn(`[mascots] ${this.id}: clips could not be retargeted:`, e);
      }
    } else {
      console.warn(`[mascots] ${this.id}: no motion source, she will stand still`);
    }

    // ---- measure: soles, crown (straight above the head joint) and the highest point of anything
    vrm.humanoid.update();
    model.updateMatrixWorld(true);
    const head = vrm.humanoid.getRawBoneNode('head');
    const hp = head.getWorldPosition(new THREE.Vector3());
    const joint = (n) => vrm.humanoid.getNormalizedBoneNode(n)?.getWorldPosition(new THREE.Vector3());
    const sh = joint('leftUpperArm'), hip = joint('leftUpperLeg'), ribs = joint('chest') || joint('spine'), knee = joint('leftLowerLeg');
    // her outline from the front: how far the chest, the belly and the skirt stand out before her spine
    const out = { chest: -Infinity, belly: -Infinity, skirt: -Infinity, pad: -Infinity };
    let floor = Infinity;
    let crown = -Infinity;
    let top = -Infinity;
    const isFine = (o) => { for (let n = o; n && n !== model; n = n.parent) if (fine.includes(n.name)) return true; return false; };
    this.fine = [];
    model.traverse((o) => { if (o.isMesh && isFine(o)) { o.userData.fine = true; this.fine.push(o); } });
    if (known) ({ floor, crown, top } = known);
    else {
      const parts = [];
      model.traverse((o) => {
        if (!o.isMesh || o.userData.fine) return;
        const g = o.geometry.attributes, position = attribute(g.position);
        if (!position) return; // a phone has let go of this geometry's arrays (core/phone.js)
        const part = { position, world: o.matrixWorld.toArray(), every: 1 };
        if (o.isSkinnedMesh) {
          o.skeleton.update();
          Object.assign(part, { skinIndex: attribute(g.skinIndex), skinWeight: attribute(g.skinWeight), bones: o.skeleton.boneMatrices, bind: o.bindMatrix.toArray(), unbind: o.bindMatrixInverse.toArray() });
        }
        parts.push(part);
      });
      const at = (p) => p.toArray();
      const what = { meshes: parts, head: at(hp), shoulder: at(sh), hip: at(hip), ribs: at(ribs), knee: at(knee) };
      const m = await job('measure', what).catch(() => measureBody(what));
      ({ floor, crown, top } = m);
      Object.assign(out, m.out);
    }
    if (!(crown > floor + 0.3)) crown = top;
    if (told) crown = floor + told; // under a hat the highest point is the hat's
    if (known) Object.assign(out, known.out);
    if (pack && !known) {
      const bones = {};
      for (const name of Object.keys(vrm.humanoid.humanBones)) { const n = vrm.humanoid.getNormalizedBoneNode(name); if (n) bones[n.uuid] = name; }
      pack.known = { clips, bones, walkLocal, floor, crown, top, out };
    }
    const k = HEIGHT / (crown - floor);
    this.scale = k;
    if (walkLocal) this.walkSpeed = walkLocal * k;
    this.stats.measured = {
      crown: +(crown - floor).toFixed(4), top: +(top - floor).toFixed(4), scale: +k.toFixed(4),
      crownScaled: +((crown - floor) * k).toFixed(3), topScaled: +((top - floor) * k).toFixed(3),
      walkSpeed: +this.walkSpeed.toFixed(3),
    };

    // what the holds need to know of her, in park metres from the ground under her (people/vrmFit.js)
    {
      const d = (a, b) => (joint(a) && joint(b) ? joint(a).distanceTo(joint(b)) * k : 0);
      const up = (y) => (y - floor) * k;
      this.body = {
        shoulder: up(sh.y), half: Math.abs(sh.x - hp.x) * k, hip: up(hip.y), head: up(hp.y), ribs: up(ribs.y),
        arm: d('leftUpperArm', 'leftLowerArm') + d('leftLowerArm', 'leftHand'), hand: d('leftHand', 'leftMiddleDistal') || 0.2,
        chest: Math.max(0.1, out.chest * k), belly: Math.max(0.1, out.belly * k), skirt: Math.max(0.1, out.skirt * k),
        pad: clamp(up(out.pad), up(sh.y) + 0.05, up(sh.y) + 0.13), // the top of her shoulder, armour and all (hair lies higher)
      };
      this.stats.body = Object.fromEntries(Object.entries(this.body).map(([n, v]) => [n, +v.toFixed(3)]));
    }

    const holder = new THREE.Group();
    holder.scale.setScalar(k);
    holder.position.y = -floor * k;
    holder.add(model);
    this.root.add(holder);
    this.holder = holder;
    this.headBone = head;
    this.eyeHeight = (hp.y - floor) * k;

    // ---- springs at this scale
    const springs = vrm.springBoneManager;
    if (springs) {
      for (const j of springs.joints) {
        j.settings.hitRadius *= k;
        j.settings.stiffness *= k;
        j.settings.gravityPower *= k;
      }
      for (const c of springs.colliders) if (typeof c.shape.radius === 'number') c.shape.radius *= k;
      try { this.swing = Swing.of(vrm, this.root); } catch (e) { console.warn('[vrm] springs stay in the park:', e); }
    }
    const norm = vrm.humanoid.getNormalizedBoneNode('hips')?.parent;
    if (norm && norm !== model) norm.nkQuiet = true; // the posing skeleton: only its turns are used (core/matrices.js)

    // ---- meshes: one generous culling sphere each (skinned bounds do not follow the pose), park lighting
    const bound = new THREE.Sphere(new THREE.Vector3(0, (crown + floor) / 2, 0), (crown - floor) * 0.85);
    model.nkBound = new THREE.Sphere(bound.center.clone(), bound.radius * 1.3);
    model.traverse((o) => {
      if (!o.isMesh) return;
      o.frustumCulled = true;
      o.castShadow = false;
      if (o.isSkinnedMesh) o.boundingSphere = bound.clone();
      else { o.geometry.computeBoundingSphere(); o.geometry.boundingSphere.radius *= 2; }
      dressMesh(o, this.ctx.renderer, cloth);
    });
    vrm.materials = null; // (what MToon wanted updated every frame)
    if (!known) await uploadTextures(this.ctx.renderer, model);
    this.lean = pack ? LEAN : null;

    // ---- expressions blend instead of switching (a "block" override pops the blink and the mouth)
    const em = vrm.expressionManager;
    this.has = {};
    if (em) {
      for (const e of em.expressions) {
        this.has[e.expressionName] = true;
        for (const key of ['overrideBlink', 'overrideLookAt', 'overrideMouth']) if (e[key] === 'block') e[key] = 'blend';
      }
    }
    this.moods = moodsFor(this.has);
    if (em) this.findLips(em);
    if (vrm.lookAt) {
      vrm.lookAt.autoUpdate = false;
      vrm.lookAt.target = null;
    }

    // ---- clips
    this.mixer = new THREE.AnimationMixer(model);
    for (const [name, clip] of Object.entries(clips)) this.actions[name] = this.mixer.clipAction(clip);
    if (!this.actions.idle) {
      // no clips: at least bring the arms down from the T-pose
      for (const [bone, z] of [['leftUpperArm', 1.25], ['rightUpperArm', -1.25]]) {
        vrm.humanoid.getNormalizedBoneNode(bone)?.quaternion.setFromAxisAngle(new THREE.Vector3(0, 0, 1), z);
      }
    }
    this.neck = ['upperChest', 'neck', 'head'].map((n, i) => ({ node: vrm.humanoid.getNormalizedBoneNode(n), share: [0.15, 0.35, 0.5][i] })).filter((b) => b.node);
    this.findHands();
    this.fadeTo('idle', 0);
    this.mixer.update(0);
    vrm.humanoid.update();
    return this;
  }

  // ---------------------------------------------------------------- hands

  /** The normalized bone for one of the hold rig's names, or null (mascotRig.js). */
  findBone(name) {
    return (RIG_BONES[name] && this.vrm?.humanoid.getNormalizedBoneNode(RIG_BONES[name])) || null;
  }

  findHands() {
    const h = this.vrm.humanoid;
    this.hands = {};
    for (const [key, side, sign] of [['L', 'left', -1], ['R', 'right', 1]]) {
      const joints = [];
      for (const finger of ['Index', 'Middle', 'Ring', 'Little']) {
        for (const seg of ['Proximal', 'Intermediate', 'Distal']) {
          const node = h.getNormalizedBoneNode(side + finger + seg);
          const more = finger === 'Little' ? 5 : finger === 'Index' ? -4 : 0; // fingers never bend quite alike
          if (node) joints.push({ node, axis: new THREE.Vector3(0, 0, sign), from: FIST[seg][0] + more * 0.5, to: FIST[seg][1] + more });
        }
      }
      for (const [seg, from, to] of [['Metacarpal', 10, 34], ['Proximal', 4, 30], ['Distal', 4, 34]]) {
        const node = h.getNormalizedBoneNode(`${side}Thumb${seg}`);
        if (node) joints.push({ node, axis: new THREE.Vector3(0, -sign, 0), from, to });
      }
      this.hands[key] = { joints, hand: h.getNormalizedBoneNode(`${side}Hand`), curl: -1 };
    }
  }

  /** Fingers of one hand ('L' | 'R'): curl 0 flat to 1 a fist, `weight` of it over how they hang at rest. */
  fingers(key, curl, weight = 1) {
    const hand = this.hands?.[key];
    if (!hand) return;
    const c = REST_CURL + (curl - REST_CURL) * weight;
    if (Math.abs(c - hand.curl) < 0.002) return;
    hand.curl = c;
    for (const j of hand.joints) j.node.quaternion.setFromAxisAngle(j.axis, (j.from + (j.to - j.from) * c) * DEG);
  }

  /** The way a palm faces, in the world (the normalized hand's palm is down in a T-pose). */
  palm(key, out) {
    const hand = this.hands?.[key]?.hand;
    return hand ? out.set(0, -1, 0).applyQuaternion(hand.getWorldQuaternion(_q)) : null;
  }

  // ---------------------------------------------------------------- clips (as in actor.js)

  fadeTo(name, fade = 0.35, once = false) {
    if (!this.mixer) return;
    const next = this.actions[name] || this.actions.idle;
    if (!next) return;
    if (next === this.current && !once) return;
    next.enabled = true;
    next.setEffectiveWeight(1);
    next.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat, once ? 1 : Infinity);
    next.clampWhenFinished = once;
    if (next !== this.current) {
      next.reset().play();
      if (this.current && fade > 0) next.crossFadeFrom(this.current, fade, false);
      else if (this.current) this.current.stop();
    } else if (once) {
      next.reset().play();
    }
    if (this.lean && !once && next !== this.current) next.time = Math.random() * next.getClip().duration; // nobody in a crew keeps step
    this.current = next;
  }

  play(name, { seconds } = {}) {
    if (!name) return;
    if (name === 'idle' || name === 'walk') {
      this.shot = null;
      this.base = name;
      this.fadeTo(name);
      return;
    }
    const clip = this.actions[name] && this.actions[name].getClip();
    const natural = clip ? clip.duration : 2.5;
    const loop = seconds !== undefined;
    this.shot = { name, asked: loop, left: loop ? seconds : Math.max(0.6, natural - 0.3) };
    this.fadeTo(name, 0.3, !loop && !!clip);
  }

  setBase(name, speed = 0) {
    this.speed = speed;
    if (name === 'walk' && this.shot) this.shot = null;
    else if (name === this.base) {
      if (!this.shot && this.mixer) this.fadeTo(name);
      return;
    }
    this.base = name;
    if (!this.shot) this.fadeTo(name);
  }

  get anim() {
    return this.shot ? this.shot.name : this.base;
  }

  headPosition(out) {
    const y = this.root.position.y;
    if (this.headBone && this.level > 0) {
      this.headBone.getWorldPosition(out);
      out.y = clamp(out.y + 0.1, y + 1.4, y + 2.45);
      return out;
    }
    return out.set(this.root.position.x, y + (this.eyeHeight || 2.2), this.root.position.z);
  }

  // ---------------------------------------------------------------- face and mouth

  /** The standing mood (relaxed, smile, happy...). */
  setMood(name) {
    if (MOODS[name]) this.mood = name;
  }

  /** A passing expression that gives way after `seconds`. */
  flash(name, seconds = 1.6) {
    if (MOODS[name]) this.beat = { mood: name, left: seconds };
  }

  /** A nod: she agrees. */
  nod() { this.nodding = 0.7; }

  /** Mouth shapes for a line of text, for as long as it would take to say. hush() ends it early. */
  speak(text, seconds) {
    if (this.line && this.line.text !== text) this.line = null; // the one before
    const letters = String(text || '').toLowerCase().replace(/[^a-z .,!?;:-]/g, '');
    this.speech = { t: 0, duration: seconds ?? clamp(letters.length * 0.062, 1.2, 12), letters };
  }

  /** An end to speak(). A recording goes on until its sound does. */
  hush() {
    this.speech = null;
  }

  get speaking() {
    return !!this.speech || !!this.line?.playing;
  }

  /** A recording she says (talk/voices.js): her mouth goes by its sound, and waits while it loads. */
  lips(line) {
    this.line = line;
    this.lip.key = 0;
  }

  /** The morphs of her face that are mouth, to be set over whatever the expressions made of them. */
  findLips(em) {
    const { parts } = this.lip;
    const vowels = new Set();
    for (const [name, shape] of Object.entries(LIPS)) {
      for (const b of em.getExpression(name)?.binds || []) {
        for (const mesh of b.primitives || []) {
          parts.push({ to: mesh.morphTargetInfluences, i: b.index, shape, k: b.weight });
          vowels.add(`${mesh.uuid}/${b.index}`);
        }
      }
    }
    this.vrm.scene.traverse((o) => {
      for (const [name, i] of Object.entries(o.morphTargetDictionary || {})) {
        // 'close': the five who rest with an open smile have it, and it belongs to no expression
        if (name === 'm_close') parts.push({ to: o.morphTargetInfluences, i, shape: 'close', k: 1 });
        else if (/^m_|mouth|mth/i.test(name) && !vowels.has(`${o.uuid}/${i}`)) parts.push({ to: o.morphTargetInfluences, i, shape: 'mood', k: 1 });
      }
    });
  }

  /** The line she is saying, as far as her mouth goes: its track, or null for the letters (or nothing). */
  followLine() {
    const line = this.line;
    if (!line) return null;
    if (!line.playing) {
      // the sound is over, or was stopped; if it never came (no sound allowed yet) the letters go on
      this.line = null;
      if (line.started) this.speech = null;
      return null;
    }
    if (line.mouth || !line.started) return line.mouth;
    // a recording without a track: the letters, but in its time
    if (this.speech?.line !== line) { this.speak(line.text, line.seconds); this.speech.line = line; }
    this.speech.t = Math.max(0, line.heard());
    return null;
  }

  /** The mouth `at` seconds into a track, over the expressions (after their update). */
  moveLips(track, at, dt) {
    const { parts, open } = this.lip;
    const on = this.lip.on = track ? Math.min(1, this.lip.on + dt * 14) : Math.max(0, this.lip.on - dt * 6);
    let sealed = 0;
    if (track) {
      let k = this.lip.key;
      if (at < track.at[k]) k = 0;
      while (k < track.n - 1 && track.at[k + 1] <= at) k++;
      this.lip.key = k;
      open.fill(0);
      if (at >= track.at[0]) {
        const next = Math.min(k + 1, track.n - 1);
        let f = next > k ? (at - track.at[k]) / (track.at[next] - track.at[k]) : 0;
        f = f * f * (3 - 2 * f);
        open[track.shape[k]] += track.open[k] * (1 - f);
        open[track.shape[next]] += track.open[next] * f;
        sealed = (track.open[k] ? 0 : 1 - f) + (track.open[next] ? 0 : f);
      }
      open[IH] += open[FV] * SLIVER;
    }
    const shut = 1 - Math.min(1, open[AA] + open[IH] + open[OU] + open[EE] + open[OH]);
    const smile = 1 - on * (1 - SMILE * (1 - sealed));
    for (let j = 0; j < parts.length; j++) {
      const p = parts[j];
      if (p.shape === 'mood') p.to[p.i] *= smile;
      else if (p.shape === 'close') p.to[p.i] = shut * (1 + SEAL * shut ** 3) * on;
      else p.to[p.i] = p.to[p.i] * (1 - on) + open[p.shape] * p.k * on;
    }
  }

  resetSprings() {
    this.wake = true;
  }

  // ---------------------------------------------------------------- frame

  /** 2 everything, 1 pose only (far), 0 nothing (out of view). */
  detail() {
    if (!this.root.visible || !this.root.parent || this.holder?.visible === false) return 0;
    const cam = this.ctx.camera;
    const p = this.root.position;
    const d = this.camDist = Math.hypot(cam.position.x - p.x, cam.position.y - p.y, cam.position.z - p.z);
    _frustum.setFromProjectionMatrix(_m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
    _sphere.center.set(p.x, p.y + HEIGHT * 0.5, p.z);
    _sphere.radius = HEIGHT * 0.95;
    if (d > 3 && !_frustum.intersectsSphere(_sphere)) return 0;
    return d < (this.lean ? this.lean.face : FULL_RANGE) ? 2 : 1;
  }

  update(dt, lookAt) {
    this.time += dt;
    if (this.shot) {
      this.shot.left -= dt;
      if (this.shot.left <= 0) {
        this.shot = null;
        this.fadeTo(this.base, 0.45);
      }
    }
    if (this.beat && (this.beat.left -= dt) <= 0) this.beat = null;
    if (this.speech) {
      this.speech.t += dt;
      if (this.speech.t > this.speech.duration + 0.15) this.speech = null;
    }
    const vrm = this.vrm;
    if (!vrm) return;
    if (this.lean) this.lean = isTouch() || this.ctx.post?.quality === 'low' ? LEAN_LOW : LEAN;
    const level = this.detail();
    if (level && this.fine?.length) {
      const on = this.camDist < this.lean?.fine + (this.fine[0].visible ? 1 : 0);
      for (const o of this.fine) o.visible = on || !this.lean;
    }
    if (level !== this.level) {
      if (level === 2) this.wake = true;
      this.level = level;
      this.stats.level = level;
    }
    if (level === 0) { this.stats.ms = 0; return; }
    const t0 = performance.now();

    if (this.current && this.current === this.actions.walk) this.current.timeScale = clamp(this.speed / this.walkSpeed, 0.55, 2.2);
    for (let i = this.layers.length - 1; i >= 0; i--) this.layers[i].restore();
    this.mixer.update(dt);
    // the layers go on in their order (the physics pose, then the hold rig) before the head turns to look
    for (const l of this.layers) l.apply(dt);

    if (level === 1) {
      if (!this.asleep) {
        // far away: hair and cloth go back to rest and stay there, the face goes quiet
        vrm.springBoneManager?.reset();
        if (this.swing) this.swing.still = true;
        vrm.expressionManager?.resetValues();
        vrm.expressionManager?.update();
        for (const k in this.face) this.face[k] = 0;
        this.lip.on = 0;
        for (const p of this.lip.parts) if (p.shape === 'close') p.to[p.i] = 0;
        this.asleep = true;
      }
      vrm.humanoid.update();
      this.stats.ms = performance.now() - t0;
      return;
    }
    this.asleep = false;

    // ---- head: a share of the turn towards the guest, the eyes do the rest
    const root = this.root;
    let wantYaw = 0;
    let wantPitch = 0;
    let target = null;
    if (lookAt) {
      const dx = lookAt.x - root.position.x;
      const dz = lookAt.z - root.position.z;
      const dist = Math.hypot(dx, dz);
      const rel = wrapAngle(Math.atan2(dx, dz) - root.rotation.y);
      this.watching = dist < (this.watching ? LOOK_KEEP : LOOK_RANGE) && Math.abs(rel) < (this.watching ? 2.5 : 2.1);
      if (this.watching) {
        wantYaw = clamp(rel, -1.15, 1.15) * 0.8;
        wantPitch = clamp(Math.atan2(lookAt.y - (root.position.y + this.eyeHeight), Math.max(dist, 0.6)), -0.5, 0.35) * 0.7;
        target = lookAt;
      }
    } else {
      this.watching = false;
    }
    if (!this.watching) {
      // nobody near: her eyes wander a little, as someone strolling would
      const g = this.glance;
      if ((g.left -= dt) <= 0) {
        g.left = 1.5 + Math.random() * 3.5;
        const far = Math.random() < 0.35;
        g.yaw = far ? (Math.random() - 0.5) * 1.0 : (Math.random() - 0.5) * 0.4;
        g.pitch = (Math.random() - 0.55) * 0.25;
      }
      wantYaw = g.yaw * 0.6;
      wantPitch = g.pitch * 0.5;
    }
    if (this.watching) {
      // a small look away now and then: down and aside, mostly with the eyes
      const a = this.away;
      if (a.on > 0) a.on -= dt;
      else if ((a.left -= dt) <= 0) {
        a.on = 0.35 + Math.random() * 0.5 + this.avert * 0.6;
        a.left = a.on + 6.5 - this.avert * 4.5 + Math.random() * 2.5;
        a.x = (Math.random() < 0.5 ? -1 : 1) * (0.18 + this.avert * 0.22);
        a.y = -0.06 - Math.random() * 0.2 * (0.4 + this.avert);
      }
      if (a.on > 0) { wantYaw += a.x * 0.35; wantPitch += a.y * 0.4; }
    }
    const quiet = this.anim === 'dance' ? 0.35 : this.anim === 'bow' || this.anim === 'curtsy' ? 0.25 : 1;
    this.headYaw = damp(this.headYaw, wantYaw * quiet, this.watching ? 5 : 2.5, dt);
    this.headPitch = damp(this.headPitch, wantPitch * quiet, this.watching ? 5 : 2.5, dt);
    const [down, side] = TILT[this.beat ? this.beat.mood : this.mood] || [0, 0];
    this.tilt.down = damp(this.tilt.down, down * quiet, 5, dt);
    this.tilt.side = damp(this.tilt.side, side * quiet, 4, dt);
    let nod = this.tilt.down;
    if (this.nodding > 0) {
      this.nodding -= dt;
      const k = 1 - Math.max(0, this.nodding) / 0.7;
      nod += Math.sin(k * Math.PI * 2) * Math.sin(k * Math.PI) * 0.22 + 0.08 * Math.sin(k * Math.PI);
    }
    for (const b of this.neck) {
      _q.setFromAxisAngle(UP, this.headYaw * b.share);
      _q2.setFromAxisAngle(RIGHT, (nod - this.headPitch) * b.share);
      b.node.quaternion.premultiply(_q.multiply(_q2));
      b.node.quaternion.premultiply(_q.setFromAxisAngle(AHEAD, -this.tilt.side * b.share));
    }

    vrm.humanoid.update();
    const swinging = this.swing && !this.swing.gone ? this.swing : null; // (it goes by the matrices of the last picture)
    if (!swinging) root.updateMatrixWorld(true);

    // ---- eyes
    if (vrm.lookAt) {
      this.headBone.getWorldPosition(_v);
      if (target) {
        _w.copy(target);
        if (this.away.on > 0) {
          // aside of the guest's face by that angle, at their distance
          const a = root.rotation.y, d = _v.distanceTo(target);
          _w.x += Math.cos(a) * this.away.x * d;
          _w.z -= Math.sin(a) * this.away.x * d;
          _w.y += this.away.y * d;
        }
      }
      else {
        // a point ahead of her face, pushed by the idle glance
        const a = root.rotation.y + this.headYaw + this.glance.yaw * 0.6;
        _w.set(_v.x + Math.sin(a) * 4, _v.y + this.glance.pitch * 2 - 0.1, _v.z + Math.cos(a) * 4);
      }
      if (!this.gazeSet || this.wake) { this.gaze.copy(_w); this.gazeSet = true; }
      else this.gaze.lerp(_w, 1 - Math.exp(-(target ? 9 : 4) * dt));
      vrm.lookAt.lookAt(this.gaze);
      vrm.lookAt.update(dt);
    }

    this.updateFace(dt);
    vrm.nodeConstraintManager?.update();

    // ---- hair and cloth
    const springs = vrm.springBoneManager;
    let sdt = dt;
    let swing = !!springs;
    if (springs && this.lean) {
      const near = this.lean.swing;
      if (this.camDist > near * 2.2) {
        // back to rest and left there
        if (!this.hung) { springs.reset(); this.hung = true; if (swinging) swinging.still = true; }
        this.wake = true;
        swing = false;
      } else {
        this.hung = false;
        this.owed = (this.owed || 0) + dt;
        this.turn = !this.turn;
        if (this.camDist > near && this.turn && !this.wake) swing = false;
        else { sdt = Math.min(0.05, this.owed); this.owed = 0; }
      }
    }
    if (swinging) {
      if (!this.hung) {
        swinging.still = false;
        if (this.wake) { swinging.wake(); this.wake = false; }
        // less often from afar
        const every = this.camDist > 28 ? 4 : this.camDist > 14 || !swing ? 2 : 1;
        swinging.step(dt, WIND, (this.beatNo = (this.beatNo || 0) + 1) % every === 0);
      }
    } else if (swing) {
      const dt = sdt;
      const p = root.position;
      const jumped = Math.hypot(p.x - this.last.x, p.y - this.last.y, p.z - this.last.z) > Math.max(0.8, 9 * dt)
        || Math.abs(wrapAngle(root.rotation.y - this.lastYaw)) > Math.max(1.2, 14 * dt);
      if (this.wake || jumped) {
        springs.reset();
        this.wake = false;
      } else {
        // running with somebody under her arm would stand her hair on end: the tails are carried along by
        // whatever she travels beyond WIND (they are kept in world space, or their centre's)
        _v.copy(p).sub(this.last);
        const gone = _v.length();
        const felt = WIND * dt;
        if (gone > felt) {
          _v.multiplyScalar(1 - felt / gone);
          for (const j of springs.joints) {
            if (j.center || !j._currentTail) continue;
            j._currentTail.add(_v);
            j._prevTail.add(_v);
          }
        }
        // the solver is per step, not per second: keep the step near 1/60 s whatever the frame rate
        const steps = clamp(Math.round(dt * 60), 1, 3);
        for (let i = 0; i < steps; i++) springs.update(dt / steps);
      }
      this.last.copy(p);
      this.lastYaw = root.rotation.y;
    }
    this.stats.ms = performance.now() - t0;
  }

  updateFace(dt) {
    const em = this.vrm.expressionManager;
    if (!em) return;
    const track = this.followLine();
    const waits = !track && !!this.line && !this.line.started; // for her recording
    const speaking = !!this.speech && !track && !waits;
    const moodName = this.beat ? this.beat.mood : (this.shot && ANIM_MOOD[this.shot.name]) || this.mood;
    const mood = this.moods[moodName] || this.moods.neutral;
    const face = this.face;
    for (const name in mood) if (!(name in face)) face[name] = 0;
    let eyesShut = 0;
    for (const name in face) {
      let want = mood[name] || 0;
      // a speaking mouth belongs to the words; the smile stays in the brows and eyes
      if (speaking && MOUTH.test(name)) want *= 0.12;
      let w = damp(face[name], want, want > face[name] ? 10 : 8, dt);
      if (w < 0.004 && want === 0) w = 0;
      face[name] = w;
      if (this.has[name]) em.setValue(name, w);
      if (/blink_smile|happy_eye|relaxed_eye/.test(name)) eyesShut = Math.max(eyesShut, w);
    }

    // blink: irregular, sometimes twice, never over eyes a smile has already closed
    const b = this.blink;
    let lid = 0;
    if (b.t >= 0) {
      b.t += dt;
      const close = 0.07, hold = 0.035, open = 0.13;
      if (b.t < close) lid = b.t / close;
      else if (b.t < close + hold) lid = 1;
      else if (b.t < close + hold + open) lid = 1 - (b.t - close - hold) / open;
      else {
        b.t = -1;
        b.next = b.again ? 0.12 + Math.random() * 0.1 : 1.6 + Math.random() * 4.2 * (Math.random() < 0.25 ? 0.35 : 1);
        b.again = !b.again && Math.random() < 0.18;
      }
    } else if ((b.next -= dt) <= 0) {
      b.t = 0;
    }
    if (this.has.blink) em.setValue('blink', eyesShut > 0.7 ? 0 : lid * lid * (3 - 2 * lid));

    // mouth: a talking rhythm opens it, the vowels of the line shape it
    const s = speaking ? this.speech : null;
    let open = 0;
    let vowel = null;
    if (s) {
      const k = clamp(s.t / s.duration, 0, 0.9999);
      open = 0.55 + 0.45 * Math.sin(s.t * 21) * Math.sin(s.t * 6.3 + 1);
      // the letter being said about now; a consonant or a pause lets the mouth close
      const at = Math.floor(k * s.letters.length);
      for (let j = 0; j < 3 && !vowel; j++) vowel = VOWEL[s.letters[at + j]] || VOWEL[s.letters[at - j]] || null;
      if (/[ .,!?;:-]/.test(s.letters[at] || ' ')) open *= 0.3;
      open = clamp(open * 1.15, 0, 1);
    }
    for (const v of VISEMES) {
      const want = v === vowel ? open * (v === 'aa' ? 0.85 : 0.75) : 0;
      this.mouth[v] = damp(this.mouth[v], want, 22, dt);
      if (this.mouth[v] < 0.004 && want === 0) this.mouth[v] = 0;
      if (this.has[v]) em.setValue(v, this.mouth[v]);
    }
    em.update();
    const heard = track && this.line.started ? track : null;
    if (heard || this.lip.on > 0) this.moveLips(heard, heard ? this.line.heard() + LIP_LEAD : 0, dt);
  }
}
