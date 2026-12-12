// One mascot body: GLB (or stand-in), cross-faded clips, head tracking and springs.
import * as THREE from 'three';
import { buildStandin, buildPoster } from './standin.js';
import { findSprings, restoreSprings, updateSprings } from './springs.js';
import { clamp, damp, wrapAngle, webURL } from './util.js';
import { dressCloth } from './cloth.js';

// Mascot height: 2.15 m plus one foot (the guests are 1.78 m).
export const HEIGHT = 2.455;
export const CLIPS = ['idle', 'walk', 'wave', 'blowkiss', 'curtsy', 'beckon', 'giggle', 'dance', 'pose', 'shy', 'bow', 'cheer', 'sit'];
const ONE_SHOT_SECONDS = { wave: 2.6, blowkiss: 2.4, curtsy: 2.4, beckon: 2.6, giggle: 2.2, dance: 6, pose: 3.5, shy: 3, bow: 2.4, cheer: 2.8 };

const UP = new THREE.Vector3(0, 1, 0);
const _axis = new THREE.Vector3();
const _pq = new THREE.Quaternion();
const _pqi = new THREE.Quaternion();
const _d = new THREE.Quaternion();
const _p = new THREE.Quaternion();
const _v = new THREE.Vector3();

export class Actor {
  constructor(id, color) {
    this.id = id;
    this.root = new THREE.Group();
    this.root.name = `mascot_${id}`;
    this.color = color;
    this.base = 'idle';
    this.shot = null; // { name, left }
    this.current = null;
    this.actions = {};
    this.mixer = null;
    this.standin = null;
    this.bones = [];
    this.springs = [];
    this.layers = []; // poses laid over the clips (arm IK, sitting): { restore(), apply(dt), early }
    // (an early layer, the physics pose, goes on before the head turns to look; the others after it)
    this.lookYaw = 0;
    this.lookPitch = 0;
    this.speed = 0;
    this.time = Math.random() * 10;
    this.poster = null;
  }

  async load(world) {
    let gltf = null;
    try {
      gltf = await world.load(webURL(`assets/glb/mascot_${this.id}.glb`));
    } catch (e) {
      console.warn(`[mascots] ${this.id} GLB failed:`, e);
    }
    if (gltf && gltf.scene) {
      try {
        this.useModel(gltf);
        return this;
      } catch (e) {
        console.warn(`[mascots] ${this.id} GLB unusable:`, e);
        this.root.clear();
        this.mixer = null;
        this.actions = {};
        this.bones = [];
        this.springs = [];
      }
    }
    console.warn(`[mascots] using stand-in for ${this.id}`);
    this.standin = buildStandin(this.id);
    this.root.add(this.standin.group);
    this.poster = buildPoster(this.id, this.color);
    return this;
  }

  useModel(gltf) {
    const model = gltf.scene;
    model.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(model);
    const h = box.max.y - box.min.y;
    if (!(h > 0.01)) throw new Error('empty model');
    const k = HEIGHT / h;
    const holder = new THREE.Group();
    holder.scale.setScalar(k);
    holder.position.set(-(box.min.x + box.max.x) / 2 * k, -box.min.y * k, -(box.min.z + box.max.z) / 2 * k);
    holder.add(model);
    this.root.add(holder);
    this.holder = holder;
    this.holderY = holder.position.y;

    // metres per unit of her meshes
    const own = new THREE.Vector3();
    model.traverse((o) => { if (o.isMesh) { o.geometry.computeBoundingBox(); own.max(o.geometry.boundingBox.getSize(new THREE.Vector3())); } });
    const unit = 1.7 / Math.max(own.x, own.y, own.z);
    model.traverse((o) => {
      if (!o.isMesh) return;
      o.castShadow = true;
      o.receiveShadow = false;
      if (o.isSkinnedMesh) {
        // clips move limbs outside the bind-pose sphere
        o.computeBoundingSphere();
        o.boundingSphere.radius *= 1.6;
      }
      for (const m of [].concat(o.material)) {
        // the park's plush (people/cloth.js); her metal map is made up (it would leave nothing to light), and her
        // face is part of the one texture, so the nap stays shallow
        if (!m.isMeshStandardMaterial || m.userData.cloth) continue;
        m.metalnessMap = m.roughnessMap = null;
        m.metalness = 0; m.roughness = 1;
        dressCloth(m, { nap: 0.45, face: 0.5, unit, ground: 0 });
      }
    });

    this.mixer = new THREE.AnimationMixer(model);
    for (const clip of gltf.animations || []) {
      const name = clip.name.split('|').pop().toLowerCase().replace(/[\s_.-]?\d+$/, '');
      if (!CLIPS.includes(name) || this.actions[name]) continue;
      // keep clips in place: the brain moves the root, not the animation
      for (const track of clip.tracks) {
        if (/hips\.position$/i.test(track.name)) {
          const v = track.values;
          // the vertical axis is whichever carries the hip height
          const size = [0, 1, 2].map((a) => Math.abs(v[a]));
          const up = size.indexOf(Math.max(...size));
          const size0 = size[up] || 1;
          for (let a = 0; a < 3; a++) {
            // only true root motion is removed; an in-place hip sway stays
            if (a === up || Math.abs(v[v.length - 3 + a] - v[a]) < size0 * 0.15) continue;
            for (let i = 3; i < v.length; i += 3) v[i + a] = v[a];
          }
        }
      }
      this.actions[name] = this.mixer.clipAction(clip);
    }

    const find = (re) => {
      let best = null;
      model.traverse((o) => {
        if (o.isBone && re.test(o.name) && (!best || o.name.length < best.name.length)) best = o;
      });
      return best;
    };
    const neck = find(/neck/i);
    const head = find(/head(?!top|_end|.*end)/i);
    if (neck && head) this.bones = [{ bone: neck, share: 0.4 }, { bone: head, share: 0.6 }];
    else if (head) this.bones = [{ bone: head, share: 0.9 }];
    for (const b of this.bones) b.saved = b.bone.quaternion.clone();
    this.headBone = head;
    this.springs = findSprings(model);
    this.fadeTo('idle', 0);
  }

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
    this.current = next;
  }

  /** Play a gesture once, then return to the base loop. `seconds` loops it for that long. */
  play(name, { seconds } = {}) {
    if (!name) return;
    if (name === 'idle' || name === 'walk') {
      this.shot = null;
      this.base = name;
      this.fadeTo(name);
      return;
    }
    const clip = this.actions[name] && this.actions[name].getClip();
    const natural = clip ? clip.duration : ONE_SHOT_SECONDS[name] || 2.5;
    const loop = seconds !== undefined;
    this.shot = { name, asked: loop, left: loop ? seconds : Math.max(0.6, natural - 0.25) };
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

  /** World position of the face, for cameras. */
  headPosition(out) {
    if (this.headBone) {
      this.headBone.getWorldPosition(out);
      out.y = clamp(out.y + 0.18, this.root.position.y + 1.4, this.root.position.y + 2.45);
      return out;
    }
    return out.set(this.root.position.x, this.root.position.y + 1.95, this.root.position.z);
  }

  /** lookAt: world point to watch, or null to look ahead. */
  update(dt, lookAt) {
    this.time += dt;
    if (this.shot) {
      this.shot.left -= dt;
      if (this.shot.left <= 0) {
        this.shot = null;
        this.fadeTo(this.base, 0.45);
      }
    }
    let yaw = 0;
    let pitch = 0;
    if (lookAt) {
      const dx = lookAt.x - this.root.position.x;
      const dz = lookAt.z - this.root.position.z;
      const rel = wrapAngle(Math.atan2(dx, dz) - this.root.rotation.y);
      if (Math.abs(rel) < 2.3) {
        yaw = clamp(rel, -1.1, 1.1);
        pitch = clamp(Math.atan2(lookAt.y - (this.root.position.y + 2.0), Math.hypot(dx, dz)), -0.4, 0.4);
      }
    }
    const quiet = this.anim === 'dance' ? 0.3 : this.anim === 'bow' ? 0.2 : 1;
    this.lookYaw = damp(this.lookYaw, yaw * quiet, 5, dt);
    this.lookPitch = damp(this.lookPitch, pitch * quiet, 5, dt);

    if (this.standin) {
      this.standin.update(this.anim, this.time, dt, this.speed, this.lookYaw, this.lookPitch);
      return;
    }
    for (const b of this.bones) b.bone.quaternion.copy(b.saved);
    restoreSprings(this.springs);
    for (const l of this.layers) if (!l.early) l.restore();
    for (const l of this.layers) if (l.early) l.restore();
    if (this.current && this.current === this.actions.walk) this.current.timeScale = clamp(this.speed / 1.15, 0.7, 2.2);
    this.mixer.update(dt);
    if (!this.current) {
      this.holder.position.y = this.holderY + Math.sin(this.time * 2) * 0.015;
    }
    if (this.layers.length && this.layers[0].early) {
      this.root.updateMatrixWorld(true);
      for (const l of this.layers) if (l.early) l.apply(dt);
    }
    if (this.bones.length) {
      this.root.updateMatrixWorld(true);
      _axis.set(1, 0, 0).applyQuaternion(this.root.getWorldQuaternion(_pq));
      for (const b of this.bones) {
        const bone = b.bone;
        b.saved.copy(bone.quaternion);
        bone.parent.getWorldQuaternion(_pq);
        _pqi.copy(_pq).invert();
        _d.setFromAxisAngle(UP, this.lookYaw * b.share);
        _p.setFromAxisAngle(_v.copy(_axis).applyAxisAngle(UP, this.lookYaw * b.share), -this.lookPitch * b.share);
        _d.premultiply(_p);
        bone.quaternion.premultiply(_pq).premultiply(_d).premultiply(_pqi);
        bone.updateWorldMatrix(false, true);
      }
    }
    if (this.layers.length) {
      this.root.updateMatrixWorld(true);
      for (const l of this.layers) if (!l.early) l.apply(dt);
    }
    if (this.springs.length) updateSprings(this.springs, dt);
  }
}
