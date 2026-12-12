// What a VRM mascot's face does, and why. people/vrmActor.js can make the faces (MOODS) and blends them; this
// picks them from what is going on: the guest coming near, looking, answering, walking off or running into her,
// and every stage of a hold. A face is never held for long: each situation is a short list that she drifts
// through, and an event lays a few beats on top. Temperament (people/vrmCast.js) decides between bold and shy.
// Called once a frame by modules/mascots.js, in a hold or out of one: m.feel(dt, dist).
import { rand } from './util.js';

// [mood, least seconds, most seconds]
const FACES = {
  alone: [['relaxed', 4, 8], ['neutral', 2, 4], ['smile', 2, 4], ['dreamy', 1.5, 3]],
  near: [['smile', 2.5, 5], ['relaxed', 2, 4], ['happy', 1.5, 3]],
  close: [['smile', 2, 4], ['happy', 1.5, 3], ['tender', 1.5, 3]],
  gazeBold: [['smug', 1.8, 3], ['smile', 1.5, 3], ['tender', 1.5, 2.5]],
  gazeShy: [['shy', 1.2, 2], ['smile', 1.2, 2.2], ['flustered', 1.2, 2]],
  talk: [['smile', 2, 3.5], ['happy', 1.2, 2.5], ['curious', 1, 2]],
  approach: [['smug', 0.8, 1.4], ['happy', 1, 2]],
  hug: [['tender', 1.2, 2], ['content', 2.5, 4.5], ['tender', 1, 2], ['content', 3, 5], ['happy', 0.8, 1.4]],
  carry: [['smug', 2.5, 4], ['happy', 1.2, 2.2], ['smug', 2, 3.5], ['tender', 1.2, 2]],
  drag: [['happy', 1.5, 3], ['smug', 1.5, 2.5], ['joy', 0.8, 1.3]],
  place: [['determined', 1, 1.8], ['smug', 1.5, 2.5], ['smile', 1.5, 2.5]],
  pin: [['smug', 1.8, 3], ['curious', 1, 2], ['smile', 1.5, 2.5]],
  selfie: [['happy', 2, 3], ['joy', 0.8, 1.4]],
  dance: [['happy', 2, 3.5], ['tender', 1.5, 2.5], ['joy', 0.8, 1.4]],
};

export function createFeel(ctx, m, def) {
  const { actor } = m;
  const { bold, shy, playful } = def.temper;
  let scene = null;
  let step = 0;
  let left = 0;
  let beats = [];        // [mood, seconds] still to come
  let beatLeft = 0;
  let wasNear = false;
  let noticeIn = 0;      // seconds before she makes anything of noticing the guest again
  let bumpIn = 0;
  let winkIn = rand(2, 4);
  let struggled = 0;
  let stood = 0;         // seconds the guest has been with her, for how much their leaving means
  let hold = null;       // the kind she is in
  let looked = 0;

  /** A few beats on top of whatever she was wearing: [[mood, seconds], ...]. */
  function react(list) {
    beats = list.slice();
    beatLeft = 0;
  }

  function setScene(name) {
    if (scene === name) return;
    scene = name;
    step = 0;
    left = 0;
  }

  const mine = (e) => e?.id === m.id;
  const bus = ctx.bus;
  bus.on('hold:start', (e) => {
    if (!mine(e)) return;
    hold = e.kind;
    struggled = 0;
    winkIn = rand(2.5, 4.5);
    react([]);
  });
  bus.on('hold:end', (e) => {
    if (!mine(e)) return;
    hold = null;
    if (e.no) react([['surprised', 0.5], ['smile', 1.8]]);
    else if (e.fled) react([['surprised', 0.7], ['sad', 1.8]]);
    else react([['tender', 1.4], [playful > 0.5 ? 'happy' : 'smile', 1.6]]);
    wasNear = true;
    stood = 0;
  });

  /** The guest did something with their body at her; she answers with her face (and her head for a yes or a no). */
  function verb(name) {
    if (name === 'nod') { actor.nod(); react([['happy', 1.8]]); }
    else if (name === 'shake') react(shy > 0.5 ? [['surprised', 0.5], ['sad', 1.6], ['smile', 1]] : [['surprised', 0.4], ['pout', 1.8], ['smug', 1]]);
    else if (name === 'wave') react([['noticed', 0.35], ['happy', 2]]);
    else if (name === 'bow') react([['noticed', 0.4], [bold > 0.6 ? 'smug' : 'tender', 2]]);
    else if (name === 'offer') react([['noticed', 0.4], [shy > 0.5 ? 'flustered' : 'smug', 1.2], ['happy', 1.5]]);
    else if (name === 'touch') react(shy > 0.5 ? [['surprised', 0.4], ['shy', 1.6], ['happy', 1.2]] : [['noticed', 0.3], ['tender', 2]]);
  }

  /** Other things that happen to her, called by people/wanderer.js: left, ignored, teased. */
  function event(name) {
    if (name === 'left') react([['surprised', 0.5], ['sad', 2.4], ['relaxed', 1]]);
    else if (name === 'ignored') react([['pout', 2.2], [shy > 0.5 ? 'sad' : 'determined', 1.4]]);
    else if (name === 'caught') react([['shy', 1.2], ['flustered', 1.4], ['smile', 1.2]]);
  }

  function update(dt, dist) {
    noticeIn -= dt;
    bumpIn -= dt;
    const gaze = ctx.together?.gestures.gaze;
    looked = gaze?.id === m.id && dist < 8 ? looked + dt : 0;

    // run into, or knocked over (physics/bodies.js): a start, then she sulks or laughs it off
    const body = m.phys;
    if (body?.on && !body.pending && bumpIn <= 0 && dist < 2.2 && (body.down || body.speed > Math.max(0, body.sentSpeed) + 0.9)) {
      bumpIn = 5;
      const laugh = Math.random() < playful;
      react([['surprised', body.down ? 1.1 : 0.6], laugh ? ['joy', 1.8] : ['pout', 2.2], ['smile', 1]]);
      if (!body.down && laugh && !actor.shot) actor.play('giggle', { seconds: 1.6 });
    }

    if (hold) {
      const h = ctx.holds?.active;
      setScene(h?.seized ? (FACES[hold] ? hold : 'close') : 'approach');
      // struggling: surprise, then she enjoys it
      const level = h?.struggle || 0;
      if (level > 0.45 && struggled <= 0) {
        struggled = 3;
        react([['surprised', 0.45], playful > 0.5 ? ['joy', 1.3] : ['smug', 1.5]]);
      }
      struggled -= dt;
      // a wink on the way, now and then
      if (hold === 'carry' && h?.seized && (winkIn -= dt) <= 0 && !beats.length) {
        winkIn = rand(6, 11);
        react([['smug', 0.3], ['wink', 0.55], ['smug', 0.8]]);
      }
    } else {
      const near = dist < 8;
      if (near && !wasNear && noticeIn <= 0) {
        noticeIn = 12;
        react([['noticed', 0.6], [shy > 0.5 && Math.random() < shy ? 'shy' : 'smile', 1.8]]);
      }
      if (dist < 3.5) stood += dt;
      else if (dist > 5.5) {
        // gone after a while together, without a goodbye
        if (stood > 5 && m.state !== 'talk') event('left');
        stood = 0;
      }
      if (near) wasNear = true;
      else if (dist > 11) wasNear = false;
      const steady = looked > 1.4;
      if (m.state === 'talk') setScene('talk');
      else if (steady) setScene(bold >= shy ? 'gazeBold' : 'gazeShy');
      else setScene(dist < 3.5 ? 'close' : near ? 'near' : 'alone');
    }
    // under a steady look the shy ones look away more
    actor.avert = scene === 'gazeShy' ? 0.8 : scene === 'gazeBold' ? 0.15 : 0.15 + shy * 0.35;

    if ((left -= dt) <= 0) {
      const list = FACES[scene] || FACES.near;
      const [mood, a, b] = list[step % list.length];
      // alone she wanders through them in no order
      step = scene === 'alone' ? Math.floor(Math.random() * list.length) : step + 1;
      left = rand(a, b);
      actor.setMood(mood);
    }
    if ((beatLeft -= dt) <= 0 && beats.length) {
      const [mood, seconds] = beats.shift();
      beatLeft = seconds;
      actor.flash(mood, seconds + 0.05);
    }
  }

  return { update, verb, event, react, get scene() { return scene; } };
}
