// The five staged shows: soundcheck, changing of the charm, paper stars, lagoon watch, cabaret.
import * as THREE from 'three';
import {
  TAU, clamp, lerp, smooth, rand, pick, v3, mesh, box, cyl, ball, stdMat, glowMat, goldMat, glowPool, glowPoints,
  glowSprite, canvasTex, textTexture, starShape, markOf, safe, groundAt, onGround, waters, waterAt, afloat, pathOf, sampleCurve,
} from '../rides/kit.js';
import { Crowd, Confetti, beam, bake, stageFrame } from './company.js';

// A stand-in stage (a land that lost its STAGE mark) is this high.
const RISE = 1.2;

/**
 * Where a show plays, from the land's marks: the STAGE (pos = centre of its floor, yaw = towards the audience)
 * and the SHOW mark the audience stands at. A land that lost its STAGE mark gets a stand-in stage ten metres
 * in front of the seats, or failing those where the headliner's MASCOT mark is. With none of the three the
 * show is not staged at all (null, one warning).
 */
function places(ctx, id, mascot) {
  const stage = markOf(ctx, 'STAGE', id);
  const seat = markOf(ctx, 'SHOW', id);
  let pos = null, yaw = 0;
  if (stage) {
    pos = stage.pos.clone();
    yaw = stage.yaw;
  } else if (seat) {
    yaw = seat.yaw + Math.PI;
    pos = onGround(ctx, v3(seat.pos.x + Math.sin(seat.yaw) * 10, seat.pos.y, seat.pos.z + Math.cos(seat.yaw) * 10), RISE);
  } else {
    const home = mascot ? markOf(ctx, 'MASCOT', mascot) : null;
    if (home) { yaw = home.yaw; pos = onGround(ctx, home.pos.clone(), RISE); }
  }
  if (!pos) {
    console.warn(`[shows] no STAGE, SHOW or MASCOT mark to stage "${id}" by: it is left off tonight's bill`);
    return null;
  }
  if (!stage) console.warn(`[shows] no STAGE mark "${id}": a stand-in stage is put up`);
  const frame = stageFrame(pos, yaw);
  const view = seat ? seat.pos.clone() : onGround(ctx, frame.at(0, 0, 10));
  /** the ground the audience and the extras stand on, at frame-local (x, z), plus `lift` */
  const floor = (x, z, lift = 0) => onGround(ctx, frame.at(x, 0, z), lift);
  return { frame, view, floor, marked: !!stage, zone: (stage || seat)?.zone || ctx.world.zoneAt(pos) };
}

/** Shared life cycle: lazy build, a borrowed headliner, timed cues. */
function staged(ctx, borrow, spec) {
  let root = null;
  let performer = null;
  let retry = 0;
  let fired = new Set();
  const { frame, view } = spec.place;
  const home = frame.at(0, 0, 0);

  const show = {
    id: spec.id,
    speaker: spec.speaker,
    mascot: spec.mascot,
    music: spec.music,
    center: home,
    view,
    hear: spec.hear || 50,
    watch: spec.watch || 30,
    action: spec.action,
    get performer() { return performer; },
    start() {
      if (!root) {
        root = new THREE.Group();
        root.name = `show_${spec.id}`;
        ctx.scene.add(root);
        spec.build(root);
      }
      root.visible = true;
      fired = new Set();
      retry = 0;
      spec.begin?.();
    },
    update(dt, elapsed, t, duration, near) {
      retry -= dt;
      if (spec.mascot && !performer && retry <= 0) {
        retry = 2;
        performer = safe('borrow', () => borrow(spec.mascot, home, frame.yaw, spec.anim), null);
      }
      performer?.update(dt);
      if (near > 200) return;
      const cue = (key, at, fn) => { if (elapsed >= at && !fired.has(key)) { fired.add(key); safe(`cue ${key}`, fn); } };
      spec.update(dt, elapsed, t, duration, { cue, performer, home, root });
    },
    stop() {
      performer?.release();
      performer = null;
      spec.end?.();
      if (root) root.visible = false;
    },
  };
  return show;
}

// ================================================================ cabaret

export function createCabaret(ctx, { borrow, sparks }) {
  const place = places(ctx, 'cabaret', 'princess');
  if (!place) return null;
  const { frame, marked } = place;
  let panels, spots, dancers, confetti, footlights, pool;

  return staged(ctx, borrow, {
    id: 'cabaret',
    place,
    speaker: 'Princess Marcella',
    mascot: 'princess',
    music: 'cabaret',
    anim: 'dance',
    hear: 55,
    watch: 32,

    build(root) {
      const g = frame.group(root);
      const gold = goldMat();
      if (!marked) {
        const h = RISE;
        box(12, h, 6.5, stdMat(0x35221c), 0, -h / 2, -0.2, g);
        box(12.2, 0.08, 6.7, gold, 0, -0.05, -0.2, g);
      }
      // pleated velvet curtain, two halves hinged at the wings
      const velvet = stdMat(0x8d1530, { side: THREE.DoubleSide, roughness: 0.9, emissive: 0x2a0510 });
      // the modelled proscenium is 19 m wide; the stand-in stage is smaller
      const half = marked ? 8.6 : 5.1;
      const height = marked ? 8.6 : 5.2;
      panels = [-1, 1].map((side) => {
        const geo = new THREE.PlaneGeometry(half, height, 90, 1);
        const p = geo.attributes.position;
        for (let i = 0; i < p.count; i++) p.setZ(i, Math.sin(p.getX(i) * 8) * 0.13);
        geo.computeVertexNormals();
        const hinge = new THREE.Group();
        hinge.position.set(side * half, 0, 2.4);
        mesh(geo, velvet, -side * half / 2, height / 2, 0, hinge);
        g.add(hinge);
        return hinge;
      });
      const bulbs = [];
      if (!marked) {
        box(10.6, 0.45, 0.2, velvet, 0, 5.4, 2.4, g);
        for (let i = -12; i <= 12; i++) bulbs.push(v3(i * 0.43, 5.55, 2.5));
        for (let y = 0.3; y < 5.6; y += 0.4) bulbs.push(v3(-5.25, y, 2.5), v3(5.25, y, 2.5));
        g.add(glowPoints(bulbs, 0xffcf6e, 0.3, 1));
      }
      footlights = glowPoints(Array.from({ length: 19 }, (_, i) => v3(i - 9, 0.15, marked ? 3.7 : 2.7)), 0xffe0a0, 0.6, 0.9);
      g.add(footlights);

      spots = [0xff6fc0, 0xffd08a, 0xb08bff, 0xff9ad0].map((color, i) => {
        const b = beam(color, 9, 1.1, 0.1);
        b.position.set((i - 1.5) * 3.4, 7.8, 4.5);
        g.add(b);
        return b;
      });
      pool = glowPool(0xff9ad0, 4.5, 0.55);
      pool.position.y = 0.05;
      g.add(pool);
      dancers = new Crowd(root, 4, { colors: [0xd2457f, 0xfdf6f0], plume: 0xff4fb4 });
      confetti = new Confetti(root, 520, frame.pos.y + 0.03);
    },

    update(dt, elapsed, t, duration, { cue, performer }) {
      const open = smooth(1.2, 4.5, elapsed) * (1 - smooth(duration - 4.5, duration - 1.2, elapsed));
      panels.forEach((h) => { h.scale.x = 1 - open * 0.86; });
      const beat = elapsed * (118 / 60) * Math.PI;
      const sway = Math.sin(elapsed * 0.55) * 1.7 * smooth(6, 9, elapsed) * (1 - smooth(duration - 14, duration - 10, elapsed));
      const twirl = smooth(0, 1.4, (elapsed % 11) - 9.4) * TAU;
      performer?.place(frame.at(sway, Math.abs(Math.sin(beat)) * 0.06, 0.2), frame.yaw + twirl + Math.sin(elapsed * 0.9) * 0.25);
      pool.position.x = sway;
      spots.forEach((s, i) => {
        s.userData.aim(v3(sway + Math.sin(t * 0.9 + i * 1.7) * (open > 0.9 ? 2.2 : 0.4), 0, Math.cos(t * 0.7 + i) * 1.2));
        s.visible = elapsed > 0.5;
      });
      footlights.material.opacity = 0.6 + 0.4 * Math.abs(Math.sin(beat));
      [[-3.9, -0.7], [-2.5, -1.5], [2.5, -1.5], [3.9, -0.7]].forEach(([x, z], i) => {
        const kick = Math.max(0, Math.sin(beat + (i % 2) * Math.PI));
        dancers.set(i, frame.at(x + Math.sin(beat / 2) * 0.35, 0, z), frame.yaw + Math.sin(beat / 4 + i) * 0.3,
          { swing: kick * 0.9 * (i % 2 ? 1 : -1), arms: 0.35 + 0.45 * Math.abs(Math.sin(beat / 2)), wave: Math.sin(beat / 2) });
      });

      cue('drum', 0.2, () => ctx.audio.sfx('drumroll', { pos: frame.pos }));
      cue('open', 3.4, () => { confetti.burst(frame.at(0, 4.5, 1.5)); ctx.audio.sfx('applause', { pos: frame.pos }); performer?.play('curtsy'); });
      cue('dance1', 8, () => performer?.play('dance', { seconds: 20 }));
      cue('kiss', duration * 0.42, () => { performer?.play('blowkiss', { seconds: 4 }); ctx.audio.sfx('heart', { pos: frame.pos }); });
      cue('dance2', duration * 0.48, () => performer?.play('dance', { seconds: duration * 0.35 }));
      cue('mid', duration * 0.55, () => {
        confetti.burst(frame.at(0, 4.8, 1.5));
        for (const x of [-4.4, 4.4]) sparks.fountain(frame.at(x, 0.1, 2), 0xffc24a, { count: 220, power: 6.5, spread: 0.5, spanSeconds: 3 });
      });
      cue('final', duration - 11, () => {
        performer?.play('curtsy', { seconds: 5 });
        confetti.burst(frame.at(0, 5, 2));
        ctx.audio.sfx('applause', { pos: frame.pos });
        ctx.audio.sfx('cheer', { pos: frame.pos });
        for (const x of [-4.4, -2, 2, 4.4]) sparks.fountain(frame.at(x, 0.1, 2.2), 0xff2e9e, { count: 140, power: 8, spread: 0.7, spanSeconds: 2.5 });
      });
      confetti.update(dt);
    },

    action: {
      label: 'Blow her a kiss',
      use() {
        confetti?.burst(frame.at(0, 4, 2));
        ctx.audio.sfx('heart');
        ctx.ui.subtitle('Princess Marcella', 'Caught it. Thank you, darling.', 4);
        safe('heart', () => ctx.heart.warm('princess', 1));
      },
    },
  });
}

// ================================================================ soundcheck

export function createSoundcheck(ctx, { borrow, sparks }) {
  const place = places(ctx, 'soundcheck', 'roxy');
  if (!place) return null;
  const { frame, marked } = place;
  const KEYS = [0xff2e9e, 0x22e0ff, 0x9d5cff, 0xffb020];
  let bars, lasers, crowd, cones, spots, key = 0;
  const dummy = new THREE.Object3D();
  const color = new THREE.Color();
  const BARS = 32;

  return staged(ctx, borrow, {
    id: 'soundcheck',
    place,
    speaker: 'Fenna Rask',
    mascot: 'roxy',
    music: 'ride',
    anim: 'dance',
    hear: 55,
    watch: 32,

    build(root) {
      const g = frame.group(root);
      cones = [];
      const ring = new THREE.TorusGeometry(0.46, 0.05, 8, 28);
      // pulsing rings on the speaker stacks (modelled by the zone, or our own)
      const stackX = marked ? 7.6 : 3.6;
      const stackZ = marked ? -4.95 : -0.47;
      for (const x of [-stackX, stackX]) {
        for (const y of marked ? [0.75, 2.2] : [0.6, 1.85]) cones.push(mesh(ring, glowMat(0xff2e9e, 1.8), x, y, stackZ, g));
      }
      if (!marked) {
        const props = new THREE.Group();
        g.add(props);
        const black = stdMat(0x14101c, { metalness: 0.4 });
        const chrome = stdMat(0xcfd0e8, { metalness: 0.95, roughness: 0.15 });
        for (const x of [-3.6, 3.6]) for (const y of [0.6, 1.85]) box(1.25, 1.2, 0.8, black, x, y, -0.9, props);
        cyl(0.55, 0.55, 0.55, stdMat(0xe0448f, { metalness: 0.6, emissive: 0x44082a }), 0, 0.55, -2.1, props, 20).rotation.x = Math.PI / 2;
        for (const [x, y] of [[-0.75, 0.95], [0.75, 0.95], [-0.3, 1.2], [0.3, 1.2]]) {
          cyl(0.26, 0.26, 0.22, chrome, x, y, -2, props, 16);
          cyl(0.025, 0.025, y, chrome, x, y / 2, -2, props, 6);
        }
        cyl(0.02, 0.02, 1.55, chrome, 0.35, 0.78, 0.65, props, 6);
        ball(0.07, black, 0.35, 1.6, 0.65, props, 8);
        bake(props);
      }

      bars = new THREE.InstancedMesh(new THREE.BoxGeometry(0.22, 1, 0.1).translate(0, 0.5, 0),
        new THREE.MeshBasicMaterial(), BARS);
      bars.frustumCulled = false;
      g.add(bars);
      for (let i = 0; i < BARS; i++) bars.setColorAt(i, color.set(0xff2e9e));

      // laser fans: soft additive ribbons that face the camera, 0.15 m wide at the fixture and 0.4 m at the far
      // end, fading along their length (they were one-pixel lines, which read as debug drawing)
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.BufferAttribute(new Float32Array(24 * 4 * 3), 3)); // the beam's start
      geo.setAttribute('aEnd', new THREE.BufferAttribute(new Float32Array(24 * 4 * 3), 3));
      const lq = new Float32Array(24 * 4 * 2), li = [];
      for (let i = 0; i < 24; i++) {
        lq.set([0, -1, 0, 1, 1, -1, 1, 1], i * 8); // along the beam, across it
        li.push(i * 4, i * 4 + 2, i * 4 + 1, i * 4 + 1, i * 4 + 2, i * 4 + 3);
      }
      geo.setAttribute('aQ', new THREE.BufferAttribute(lq, 2));
      geo.setIndex(li);
      lasers = new THREE.Mesh(geo, new THREE.ShaderMaterial({
        uniforms: { uColor: { value: new THREE.Color(0x22e0ff) } },
        vertexShader: `attribute vec3 aEnd; attribute vec2 aQ; varying vec2 vQ;
          void main() {
            vec4 a = modelViewMatrix * vec4(position, 1.0), b = modelViewMatrix * vec4(aEnd, 1.0);
            vec4 p = mix(a, b, aQ.x);
            vec3 side = normalize(cross(b.xyz - a.xyz, p.xyz) + vec3(1e-5, 0.0, 0.0));
            p.xyz += side * aQ.y * mix(0.075, 0.2, aQ.x);
            vQ = aQ;
            gl_Position = projectionMatrix * p;
          }`,
        fragmentShader: `uniform vec3 uColor; varying vec2 vQ;
          void main() {
            float across = exp(-vQ.y * vQ.y * 3.5) * (1.0 - vQ.y * vQ.y);
            float along = pow(1.0 - vQ.x, 1.6) * smoothstep(0.0, 0.03, vQ.x);
            gl_FragColor = vec4(uColor * across * along * 1.5, 1.0);
          }`,
        transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide,
      }));
      lasers.frustumCulled = false;
      g.add(lasers);
      spots = [-3, 3].map((x) => {
        const b = beam(x < 0 ? 0xff2e9e : 0x9d5cff, 8, 1.2, 0.12);
        b.position.set(x, 6.5, 2);
        g.add(b);
        return b;
      });
      crowd = new Crowd(root, 14, { staff: 'glow', colors: [0x2a1c44, 0x6a1240, 0x17313a] });
    },

    update(dt, elapsed, t, duration, { cue, performer }) {
      const beat = elapsed * (128 / 60);
      const hit = Math.exp(-(beat % 1) * 5);
      const tint = KEYS[(Math.floor(beat / 8) + key) % KEYS.length];
      performer?.place(frame.at(Math.sin(elapsed * 0.8) * 1.2, Math.abs(Math.sin(beat * Math.PI)) * 0.1, 0.2),
        frame.yaw + Math.sin(elapsed * 0.6) * 0.45);
      cones.forEach((c) => { c.scale.setScalar(1 + hit * 0.18); c.material.color.set(tint).multiplyScalar(1.8); });
      for (let i = 0; i < BARS; i++) {
        const h = 0.25 + Math.abs(Math.sin(i * 0.7 + t * 5.3) * Math.sin(i * 1.9 - t * 3.1)) * 2.4 + hit * (i % 4 === 0 ? 1.2 : 0.25);
        dummy.position.set((i - (BARS - 1) / 2) * (marked ? 0.36 : 0.28), 0.05, marked ? -6.5 : -3.1);
        dummy.scale.set(1, h * 0.75, 1);
        dummy.updateMatrix();
        bars.setMatrixAt(i, dummy.matrix);
        bars.setColorAt(i, color.set(KEYS[(i >> 3) % KEYS.length]).multiplyScalar(1.7));
      }
      bars.instanceMatrix.needsUpdate = true;
      bars.instanceColor.needsUpdate = true;

      const arr = lasers.geometry.attributes.position.array, end = lasers.geometry.attributes.aEnd.array;
      for (let i = 0; i < 24; i++) {
        const side = i < 12 ? -1 : 1;
        const a = ((i % 12) / 11 - 0.5) * 2.2 + Math.sin(t * 1.3 + side) * 0.5;
        const lift = 0.1 + Math.sin(t * 0.9 + i * 0.2) * 0.35;
        for (let k = 0; k < 4; k++) {
          arr.set([side * 7, 7.6, 0.8], (i * 4 + k) * 3);
          end.set([side * 7 + Math.sin(a) * 16, 7.6 + lift * 14, 0.8 + Math.cos(a) * 16], (i * 4 + k) * 3);
        }
      }
      lasers.geometry.attributes.position.needsUpdate = true;
      lasers.geometry.attributes.aEnd.needsUpdate = true;
      lasers.material.uniforms.uColor.value.set(tint);
      lasers.visible = elapsed > 4;
      spots.forEach((s, i) => s.userData.aim(v3(Math.sin(t * 1.6 + i * Math.PI) * 2.4, 0, Math.cos(t * 1.1 + i) * 1.4)));

      for (let i = 0; i < 14; i++) {
        const side = i % 2 ? 1 : -1;
        const col = Math.floor(i / 2);
        // the front rows stand on whatever floor is in front of the stage, and bounce on it
        const p = place.floor(side * (2.2 + (col % 4) * 1.05 + (col > 3 ? 0.5 : 0)), 5 + Math.floor(col / 4) * 1.6 + (i % 3) * 0.2);
        p.y += Math.abs(Math.sin(beat * Math.PI + i * 0.15)) * 0.14;
        crowd.set(i, p, frame.yaw + Math.PI, { arms: 0.75, wave: Math.sin(beat * Math.PI + i * 0.2) });
      }

      cue('horn', 0.3, () => ctx.audio.sfx('horn', { pos: frame.pos }));
      for (let s = 0; s < 3; s++) {
        cue(`song${s}`, 3 + s * (duration / 3.2), () => {
          ctx.audio.sfx('cheer', { pos: frame.pos });
          performer?.play(s === 1 ? 'pose' : 'dance', { seconds: duration / 3.4 });
          for (const x of [-5.5, 5.5]) sparks.fountain(frame.at(x, 0.1, 1.6), tint, { count: 150, power: 9, spread: 0.6, spanSeconds: 1.8 });
        });
      }
      cue('end', duration - 7, () => { performer?.play('cheer', { seconds: 5 }); ctx.audio.sfx('applause', { pos: frame.pos }); });
    },

    action: {
      label: 'Call out a key',
      use() {
        const take = (text) => { ctx.audio.sfx('cheer'); ctx.ui.subtitle('Fenna Rask', text, 4.5); };
        const call = (n, name) => () => {
          if (Math.random() < 0.7) { key = n; take(`${name}! Good call. Here we go.`); }
          else take(`${name}? Cute. I'm playing mine anyway.`);
        };
        ctx.ui.modal({
          title: 'Call out a key',
          body: 'Fenna might play your key, or she might play her own. Either way it will be loud.',
          actions: [
            { label: 'E minor', primary: true, onClick: call(0, 'E minor') },
            { label: 'A major', onClick: call(1, 'A major') },
            { label: 'D major', onClick: call(2, 'D major') },
            { label: 'Let her pick' },
          ],
        });
      },
    },
  });
}

// ================================================================ changing of the charm

export function createChanging(ctx, { borrow, sparks }) {
  const place = places(ctx, 'changing', 'knight');
  if (!place) return null;
  const { frame } = place;
  // the guard drills on the terrace in front of the stage, wherever the land has put it
  const ground = place.floor;
  // the front rank halts clear of the stage's own steps: the first line the land's colliders leave free
  let front = 2.6;
  while (front < 10 && [-3, 3].some((x) => ctx.world.blocked(ground(x, front), 0.45))) front += 0.25;
  let guards, scrolls, pools;

  return staged(ctx, borrow, {
    id: 'changing',
    place,
    speaker: 'Dame Solina Varrow',
    mascot: 'knight',
    music: 'parade',
    anim: 'pose',
    hear: 45,
    watch: 26,

    build(root) {
      guards = new Crowd(root, 8, { staff: 'lance', colors: [0xefe6dc], plume: 0xd6203f });
      const paper = textTexture('PAPER ORDERS', { w: 256, h: 340, size: 40, color: '#5a1030', bg: '#f6e8cc', border: '#b8893a' });
      scrolls = [0, 1, 2].map(() => {
        const m = mesh(new THREE.PlaneGeometry(0.45, 0.6), new THREE.MeshBasicMaterial({ map: paper, side: THREE.DoubleSide }), 0, -20, 0, root);
        m.add(glowSprite(0xffcf5a, 1.4, 0.35));
        return m;
      });
      pools = [-3, 3].map((x) => {
        const p = glowPool(0xffcf6e, 5, 0.35);
        p.position.copy(ground(x, front + 2.4, 0.08));
        root.add(p);
        return p;
      });
    },

    update(dt, elapsed, t, duration, { cue, performer }) {
      // two files of four march up, cross over, and present lances
      performer?.place(frame.at(0, 0, 0), frame.yaw);
      const march = clamp((elapsed - 2) / 12, 0, 1);
      const cross = smooth(duration * 0.45, duration * 0.62, elapsed);
      const retire = smooth(duration - 9, duration, elapsed);
      const moving = (march > 0 && march < 1) || (cross > 0 && cross < 1) || retire > 0;
      for (let i = 0; i < 8; i++) {
        const side = i % 2 ? 1 : -1;
        const row = Math.floor(i / 2);
        const x = lerp(side * 3, -side * 3, cross);
        const z = lerp(front + 11.4, front, march) + row * 1.5 + (cross > 0 && cross < 1 && side > 0 ? 0.7 * Math.sin(cross * Math.PI) : 0) + retire * 7;
        let yaw = march < 1 ? frame.yaw + Math.PI : retire > 0 ? frame.yaw : frame.yaw - side * Math.PI / 2;
        if (cross > 0 && cross < 1) yaw = frame.yaw - side * Math.PI / 2;
        else if (cross >= 1 && retire === 0) yaw = frame.yaw + side * Math.PI / 2;
        const step = moving ? Math.sin(t * 6 + row) * 0.5 : 0;
        guards.set(i, ground(x, z), yaw, { swing: step, wave: moving ? 0 : Math.sin(t * 1.5) * 0.3 });
      }
      for (let k = 0; k < 3; k++) {
        const at = duration * (0.25 + k * 0.17);
        const age = elapsed - at;
        scrolls[k].visible = age > 0 && age < 7;
        if (scrolls[k].visible) {
          const rise = smooth(0, 2, age);
          scrolls[k].position.copy(frame.at(lerp(0, (k - 1) * 2.4, rise), lerp(1.2, 2.4, rise) + Math.sin(t * 2 + k) * 0.12, lerp(0.4, 3.4, rise)));
          scrolls[k].rotation.y = frame.yaw + Math.sin(t * 1.4 + k) * 0.5;
          scrolls[k].scale.setScalar(Math.min(1, age * 3) * (1 - smooth(6, 7, age)));
        }
        cue(`order${k}`, at, () => {
          ctx.audio.sfx('magic', { pos: frame.pos });
          performer?.play(['beckon', 'wave', 'blowkiss'][k], { seconds: 4 });
          sparks.puff(frame.at(0, 1.6, 0.8), 0xffc24a, 70, 3, 0.18);
        });
      }
      pools.forEach((p, i) => { p.material.opacity = 0.25 + 0.15 * Math.sin(t * 2 + i); });
      cue('fanfare', 0.2, () => ctx.audio.sfx('horn', { pos: frame.pos }));
      cue('halt', 14, () => { ctx.audio.sfx('drumroll', { pos: frame.pos }); performer?.play('bow', { seconds: 4 }); });
      cue('salute', duration * 0.7, () => {
        ctx.audio.sfx('horn', { pos: frame.pos });
        performer?.play('cheer', { seconds: 5 });
        for (const x of [-4.5, 4.5]) sparks.fountain(ground(x, front, 0.3), 0xffc24a, { count: 200, power: 9, spread: 0.7, spanSeconds: 2.5 });
      });
      cue('bow', duration - 8, () => { performer?.play('bow', { seconds: 5 }); ctx.audio.sfx('applause', { pos: frame.pos }); });
    },

    action: {
      label: 'Volunteer for a paper order',
      use() {
        ctx.ui.modal({
          title: 'Paper orders',
          body: 'Solina holds out a sealed paper order. Take it, or just salute.',
          actions: [
            {
              label: 'Take the order', primary: true, onClick: () => {
                ctx.inventory.add({ id: 'paper_order', name: 'Paper Order', icon: '\u{1F4DC}', kind: 'keepsake', desc: '"Hold a door for someone, then pay somebody a compliment. Solina."' });
                ctx.audio.sfx('win');
                ctx.ui.subtitle('Dame Solina Varrow', 'Thank you for volunteering. I\'m proud of you already.', 4);
              },
            },
            { label: 'Salute', onClick: () => ctx.ui.subtitle('Dame Solina Varrow', 'A lovely salute. Thank you.', 4) },
          ],
        });
      },
    },
  });
}

// ================================================================ paper star reading

const FORTUNES = [
  'You\'ll be hugged tonight, for longer than you expect.',
  'Somebody here has been looking at you. It\'s probably me.',
  'You\'ll miss at the ring toss, then get a caramel. That counts as a win.',
  'Your second joke will get the laugh.',
  'You\'ll walk home happy. I don\'t write the sad ones.',
];

export function createPaperStar(ctx, { borrow, sparks }) {
  const place = places(ctx, 'paperstar', 'witch');
  if (!place) return null;
  const { frame } = place;
  const N = 220;
  let ribbon, bigStars, rune, candles;
  const dummy = new THREE.Object3D();

  return staged(ctx, borrow, {
    id: 'paperstar',
    place,
    speaker: 'Delyth Glynn',
    mascot: 'witch',
    music: 'hexwood',
    anim: 'beckon',
    hear: 42,
    watch: 24,

    build(root) {
      const flat = new THREE.ShapeGeometry(starShape(0.16));
      ribbon = new THREE.InstancedMesh(flat, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }), N);
      ribbon.frustumCulled = false;
      root.add(ribbon);
      const c = new THREE.Color();
      for (let i = 0; i < N; i++) ribbon.setColorAt(i, c.set([0xffcf5a, 0xc79aff, 0xff9ad0, 0xfdf6f0][i % 4]).multiplyScalar(1.6));
      const deep = new THREE.ExtrudeGeometry(starShape(0.7), { depth: 0.12, bevelEnabled: false });
      bigStars = [0xffcf5a, 0xc79aff, 0xff7ac8].map((color) => {
        const s = mesh(deep, glowMat(color, 1.7), 0, -20, 0, root);
        s.add(glowSprite(color, 3.4, 0.45));
        s.visible = false;
        return s;
      });
      const circle = canvasTex(512, 512, (g) => {
        g.strokeStyle = '#c79aff';
        g.shadowColor = '#9d5cff';
        g.shadowBlur = 14;
        g.lineWidth = 5;
        for (const r of [240, 205, 90]) { g.beginPath(); g.arc(256, 256, r, 0, TAU); g.stroke(); }
        g.beginPath();
        for (let i = 0; i <= 7; i++) {
          const a = (i * 3 / 7) * TAU;
          const x = 256 + Math.cos(a) * 205, y = 256 + Math.sin(a) * 205;
          if (i) g.lineTo(x, y); else g.moveTo(x, y);
        }
        g.stroke();
      });
      rune = mesh(new THREE.PlaneGeometry(5, 5), new THREE.MeshBasicMaterial({ map: circle, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }), 0, 0, 0, root);
      rune.position.copy(frame.at(0, 0.04, 0.5));
      rune.rotation.x = -Math.PI / 2;
      candles = glowPoints(Array.from({ length: 18 }, (_, i) => {
        const a = (i / 18) * TAU;
        return frame.at(Math.cos(a) * 2.3, 0.3, 0.5 + Math.sin(a) * 2.3);
      }), 0xffa040, 0.65, 1);
      root.add(candles);
    },

    update(dt, elapsed, t, duration, { cue, performer }) {
      performer?.place(frame.at(0, 0, 0), frame.yaw + Math.sin(elapsed * 0.4) * 0.35);
      rune.rotation.z = t * 0.25;
      candles.material.opacity = 0.75 + 0.25 * Math.sin(t * 11) * Math.sin(t * 7);
      const unfurl = smooth(2, 10, elapsed) * (1 - smooth(duration - 5, duration, elapsed));
      for (let i = 0; i < N; i++) {
        const k = i / N;
        const a = k * TAU * 5 + t * 0.7;
        const r = 0.35 + k * 5.5 * unfurl;
        dummy.position.copy(frame.at(Math.cos(a) * r, 2.35 - k * 1.2 + Math.sin(k * 14 + t * 2) * 0.35 + k * k * 3.4, Math.sin(a) * r));
        dummy.rotation.set(t * 1.2 + i, t * 0.9 + i * 0.3, i);
        dummy.scale.setScalar(k < unfurl ? 1 - k * 0.3 : 0);
        dummy.updateMatrix();
        ribbon.setMatrixAt(i, dummy.matrix);
      }
      ribbon.instanceMatrix.needsUpdate = true;

      bigStars.forEach((s, k) => {
        const at = duration * (0.22 + k * 0.22);
        const age = elapsed - at;
        s.visible = age > 0;
        if (s.visible) {
          s.position.copy(frame.at((k - 1) * 2.6, 1 + smooth(0, 3, age) * 3 + Math.sin(t + k) * 0.2, 0.6));
          s.rotation.y = t * 0.9 + k;
          s.scale.setScalar(smooth(0, 1, age) * (1 - smooth(duration - 3, duration, elapsed)));
        }
        cue(`star${k}`, at, () => {
          ctx.audio.sfx('magic', { pos: frame.pos });
          performer?.play(['bow', 'wave', 'giggle'][k], { seconds: 3 });
          sparks.puff(frame.at((k - 1) * 2.6, 3.4, 0.6), [0xffc24a, 0x9d5cff, 0xff2e9e][k], 90, 4, 0.22);
          const p = ctx.player.position;
          if (Math.hypot(p.x - frame.pos.x, p.z - frame.pos.z) < 24) ctx.ui.toast(`Paper star ${k + 1} reads: ${FORTUNES[k]}`);
        });
      });
      cue('chime', 0.3, () => ctx.audio.sfx('bell', { pos: frame.pos }));
      cue('end', duration - 8, () => { performer?.play('curtsy', { seconds: 4 }); ctx.audio.sfx('applause', { pos: frame.pos }); });
    },

    action: {
      label: 'Take a paper star',
      use() {
        const fortune = pick(FORTUNES);
        sparks.puff(v3(ctx.player.position.x, ctx.player.position.y + 1.8, ctx.player.position.z).addScaledVector(ctx.player.forward(v3()), 1.5), 0xc79aff, 40, 1.2, 0.08);
        ctx.ui.modal({
          title: 'Your paper star',
          body: `<p><em>${fortune}</em></p><p>Keep it, or hand it back.</p>`,
          actions: [
            {
              label: 'Keep it', primary: true, onClick: () => {
                ctx.inventory.add({ id: 'paper_star', name: 'Paper Star', icon: '\u{2B50}', kind: 'keepsake', desc: fortune });
                ctx.ui.subtitle('Delyth Glynn', 'It\'s yours. Don\'t lose it.', 4);
              },
            },
            { label: 'Hand it back', onClick: () => ctx.ui.subtitle('Delyth Glynn', 'Fair. I\'ll write you a better one.', 4) },
          ],
        });
      },
    },
  });
}

// ================================================================ lagoon watch

export function createWatch(ctx, { borrow, sparks }) {
  const place = places(ctx, 'watch', 'pirate');
  if (!place) return null;
  const { frame } = place;
  // The watch is kept wherever the land moors its stage (tonight the deck of the Mutiny). The water it plays
  // to is the sheet nearest the stage; jets and lanterns go where that water is open.
  const sheets = waters(ctx);
  const sheet = waterAt(ctx, frame.pos.x, frame.pos.z, 40, sheets);
  const muzzle = frame.at(-6, 1.3, 0.6); // the saluting gun, at the rail to her right
  let jets = [], beams, lanterns, timer = 0, bowRequested = false;

  /**
   * Six jets: up to three in open water in front of the stage, to either side of her, the rest in the open
   * water behind; none on the boats' course, no two closer than five metres.
   */
  function placeJets() {
    const course = pathOf(ctx, 'boat');
    const lane = course ? sampleCurve(course.curve, course.closed, 2).pts : [];
    const front = [], behind = [];
    for (let z = 12; z >= -24; z -= 1.5) {
      for (let x = -16; x <= 16; x += 2) {
        const p = frame.at(x, 0, z);
        const wet = sheet ? sheet.has(p.x, p.z) && afloat(ctx, p.x, p.z, sheets)
          : Math.abs(groundAt(ctx, p.x, p.z, frame.pos.y) - place.view.y) < 0.6; // no water: the floor the audience is on
        if (!wet || Math.hypot(p.x - place.view.x, p.z - place.view.z) < 3) continue;
        if (lane.some((q) => Math.hypot(q.x - p.x, q.z - p.z) < 3)) continue;
        p.y = (sheet ? sheet.y : groundAt(ctx, p.x, p.z, frame.pos.y)) + 0.1;
        if (z <= 0) behind.push({ p, d: Math.hypot(x, z) });
        else if (Math.abs(x) >= 4) front.push({ p, d: Math.hypot(x, z) });
      }
    }
    const take = (list, n, out) => {
      list.sort((a, b) => a.d - b.d);
      for (const { p } of list) {
        if (out.length >= n) break;
        if (!out.some((q) => q.distanceTo(p) < 5)) out.push(p);
      }
      return out;
    };
    const out = take(behind, 6, take(front, 3, []));
    if (!out.length) console.warn('[shows] watch: no open water or floor by the stage for the jets');
    return out;
  }

  return staged(ctx, borrow, {
    id: 'watch',
    place,
    speaker: 'Captain Nima Corsen',
    mascot: 'pirate',
    music: 'lagoon',
    anim: 'pose',
    hear: 60,
    watch: 40,

    build(root) {
      jets = placeJets();
      // searchlights from behind the stage
      beams = [0x22e0ff, 0xffd08a, 0xff6fc0].map((color, i) => {
        const b = beam(color, 42, 3.2, 0.07);
        b.position.copy(frame.at((i - 1) * 4, 5.4, -2));
        root.add(b);
        return b;
      });
      // paper lanterns adrift on the open water round about
      const pts = [];
      for (let tries = 0; sheet && pts.length < 40 && tries < 600; tries++) {
        const x = rand(sheet.x0, sheet.x1), z = rand(sheet.z0, sheet.z1);
        if (Math.hypot(x - frame.pos.x, z - frame.pos.z) < 45 && afloat(ctx, x, z, sheets)) pts.push(v3(x, sheet.y + 0.3, z));
      }
      lanterns = glowPoints(pts.length ? pts : [v3(0, -999, 0)], 0xffa45c, 1.1, 0.95);
      lanterns.visible = pts.length > 0;
      root.add(lanterns);
    },

    begin() { timer = 3; },

    update(dt, elapsed, t, duration, { cue, performer }) {
      const bow = bowRequested;
      performer?.place(frame.at(0, 0, 0), bow ? Math.atan2(ctx.player.position.x - frame.pos.x, ctx.player.position.z - frame.pos.z)
        : frame.yaw + Math.sin(elapsed * 0.35) * 0.5);
      beams.forEach((b, i) => {
        const a = t * 0.45 + (i * TAU) / 3;
        b.userData.aim(v3(b.position.x + Math.cos(a) * 20, b.position.y + 28 + Math.sin(t * 0.7 + i) * 8, b.position.z + Math.sin(a) * 20));
      });
      lanterns.position.y = Math.sin(t * 1.4) * 0.07;
      timer -= dt;
      if (timer <= 0) {
        timer = 1.4;
        if (jets.length) sparks.fountain(pick(jets), pick([0x22e0ff, 0xbfeaff, 0xff6fc0]), { count: 130, power: rand(10, 17), spread: 0.8, size: 0.35, spanSeconds: 1.1, gravity: 10, life: 2.2 });
        if (jets.length && Math.random() < 0.4) ctx.audio.sfx('splash', { pos: frame.pos, volume: 0.6 });
      }
      for (let k = 0; k < 3; k++) {
        cue(`salute${k}`, duration * (0.2 + k * 0.28), () => {
          sparks.puff(muzzle, 0xfff0c8, 90, 6, 1.1);
          sparks.glow(0xffc24a, 0.06);
          ctx.audio.sfx('launch', { pos: muzzle });
          performer?.play(k === 1 ? 'wave' : 'bow', { seconds: 4 });
        });
      }
      cue('bell', 0.3, () => ctx.audio.sfx('bell', { pos: frame.pos }));
      cue('end', duration - 8, () => {
        performer?.play('bow', { seconds: 5 });
        ctx.audio.sfx('applause', { pos: frame.pos });
        jets.forEach((j) => sparks.fountain(j, 0xffc24a, { count: 150, power: 18, spread: 0.7, size: 0.4, spanSeconds: 3, life: 2.6 }));
      });
    },

    end() { bowRequested = false; },

    action: {
      label: 'Ask her for a bow',
      use() {
        bowRequested = true;
        setTimeout(() => { bowRequested = false; }, 6000);
        this.show?.performer?.play('bow', { seconds: 4 });
        ctx.audio.sfx('bell');
        ctx.ui.subtitle('Captain Nima Corsen', 'A bow, just for you. There.', 5);
        safe('heart', () => ctx.heart.warm('pirate', 1));
      },
    },
  });
}
