// NOCTURNE audio engine. Everything is synthesised with WebAudio except the voice lines in
// assets/audio/voice/<character>/<lineId>.m4a (fetched one line at a time, when it is first said).
//
//   const audio = createAudio();
//   audio.unlock();                      // from a user gesture (also self-unlocks on first input)
//   audio.setZone('court');              // zone music + remembers where you are
//   audio.music('parade', {fade: 2});    // a show/ride/title cue overrides the zone music
//   audio.music(null);                   // ...and this returns to the zone music
//   audio.voice('witch/witch_hello.m4a', {pos});  // one voiced line, from a point or () => point
//   audio.update(dt, camera);            // every frame: positional ambience and voices
//
// music('<zone id>') also ends an override. music('none') is silence until the next cue.
// 'title' ends by itself when the zone changes.

import { makeKit } from '../audio/instruments.js';
import { MusicPlayer } from '../audio/music.js';
import { SONGS } from '../audio/songs.js';
import { PHONE } from './phone.js';
import { SFX, SFX_MIX } from '../audio/sfx.js';
import { Ambience } from '../audio/ambience.js';
import { makeImpulse, spatialise, toXYZ } from '../audio/util.js';

const TUNES = {"promise": "hub", "revue": "revue", "market": "revue", "cyber": "circuit", "circuit": "circuit", "hexwood": "hexwood", "frost": "lagoon", "garden": "hexwood", "lagoon": "lagoon", "court": "court", "arrival": "hub"};
const ZONES = ["promise", "revue", "market", "cyber", "circuit", "hexwood", "frost", "garden", "lagoon", "court", "arrival"];
const VOICE_DIR = new URL('../../../assets/audio/voice/', import.meta.url);
// the voice files are mastered to -16 LUFS; 0.45 puts them where the earlier -23 LUFS set sat at 1.0
const BASE = { master: 0.95, music: 0.72, sfx: 0.85, voice: 0.45, ambience: 0.45 };
const DUCK = { music: 0.3, ambience: 0.5 };
const VOICE_CACHE = PHONE ? 6 : 24; // lines kept decoded, 0.2 MB a second each

export function createAudio(options = {}) {
  const Context = options.AudioContext || globalThis.AudioContext || globalThis.webkitAudioContext;
  const volume = { master: 1, music: 1, sfx: 1, voice: 1, ambience: 1 };
  const listener = { x: 0, y: 1.7, z: 0, rx: 1, rz: 0 };
  const lastPlayed = new Map();
  const voiceCache = new Map();

  let ctx = null;
  let kit = null;
  let bus = null;
  let player = null;
  let ambience = null;
  let timer = null;
  let zone = null;
  let override = null;          // title / show / ride cue, or 'none'
  let pendingFade = 2.5;
  let manualDuck = false;
  let ducked = false;
  let voice = null;             // the one line currently loading or playing
  let disposed = false;

  // ------------------------------------------------------------ graph

  function gainNode(value, dest) {
    const g = ctx.createGain();
    g.gain.value = value;
    if (dest) g.connect(dest);
    return g;
  }

  function reverb(seconds, decay, level, dest) {
    const input = gainNode(1);
    const conv = ctx.createConvolver();
    conv.buffer = makeImpulse(ctx, seconds, decay);
    input.connect(conv);
    conv.connect(gainNode(level, dest));
    return input;
  }

  function build() {
    ctx = new Context({ latencyHint: 'interactive' });
    const comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -12;
    comp.knee.value = 14;
    comp.ratio.value = 5;
    comp.attack.value = 0.005;
    comp.release.value = 0.22;
    comp.connect(ctx.destination);

    const master = gainNode(BASE.master * volume.master, comp);
    const music = gainNode(BASE.music * volume.music, master);
    const sfx = gainNode(BASE.sfx * volume.sfx, master);
    const amb = gainNode(BASE.ambience * volume.ambience, master);
    const speech = gainNode(BASE.voice * volume.voice, master);
    const musicDuck = gainNode(1, music);
    const ambDuck = gainNode(1, amb);

    bus = {
      master, music, sfx, ambience: amb, voice: speech, musicDuck, ambDuck,
      musicVerb: reverb(2.9, 2.6, 0.5, musicDuck),
      sfxVerb: reverb(1.8, 2.8, 0.45, sfx),
    };

    kit = makeKit(ctx);
    player = new MusicPlayer(kit, musicDuck, bus.musicVerb);
    ambience = new Ambience(kit, ambDuck, bus.sfxVerb);
    timer = setInterval(tick, 30);
    applyMusic(pendingFade);
    applyDuck();
  }

  function tick() {
    if (!ctx || ctx.state !== 'running') return;
    try {
      player.tick();
    } catch (err) {
      console.warn('[audio] scheduler', err);
    }
  }

  // ------------------------------------------------------------ unlock

  const GESTURES = ['pointerdown', 'keydown', 'touchend'];

  function unlock() {
    if (disposed || !Context) return Promise.resolve(false);
    try {
      if (!ctx) build();
      if (ctx.state === 'running') {
        removeGestures();
        return Promise.resolve(true);
      }
      return Promise.resolve(ctx.resume()).then(() => {
        removeGestures();
        return true;
      }, () => false);
    } catch (err) {
      console.warn('[audio] unavailable', err);
      return Promise.resolve(false);
    }
  }

  const onGesture = () => { unlock(); };
  function removeGestures() {
    for (const n of GESTURES) globalThis.removeEventListener?.(n, onGesture, true);
  }
  for (const n of GESTURES) globalThis.addEventListener?.(n, onGesture, true);

  const onVisibility = () => {
    if (!ctx) return;
    const p = globalThis.document.hidden ? ctx.suspend() : ctx.resume();
    p?.catch?.(() => {});
  };
  globalThis.document?.addEventListener?.('visibilitychange', onVisibility);

  // ------------------------------------------------------------ music

  function wanted() {
    if (override === 'none') return null;
    return override || TUNES[zone] || zone;
  }

  function applyMusic(fade) {
    pendingFade = fade;
    player?.play(wanted(), fade);
  }

  function music(trackId, { fade = 2.5 } = {}) {
    if (trackId === 'none' || trackId === 'stop') override = 'none';
    else if (trackId == null || trackId === 'zone') override = null;
    else if (ZONES.includes(trackId)) {
      override = null;
      zone = trackId;
    } else if (SONGS[trackId]) override = trackId;
    else {
      console.warn(`[audio] unknown music id "${trackId}"`);
      return;
    }
    applyMusic(fade);
  }

  function setZone(next, { fade = 3 } = {}) {
    if (!ZONES.includes(next) || next === zone) return;
    zone = next;
    if (override === 'title') override = null;
    if (!override) applyMusic(fade);
  }

  // ------------------------------------------------------------ ducking

  function applyDuck() {
    if (!ctx) return;
    const on = manualDuck || !!voice?.source;
    if (on === ducked) return;
    ducked = on;
    const now = ctx.currentTime;
    const set = (param, value) => {
      const from = param.value;
      param.cancelScheduledValues(now);
      param.setValueAtTime(from, now);
      // release waits a beat so back-to-back lines do not pump the music
      param.setTargetAtTime(value, on ? now : now + 0.3, on ? 0.1 : 0.45);
    };
    set(bus.musicDuck.gain, on ? DUCK.music : 1);
    set(bus.ambDuck.gain, on ? DUCK.ambience : 1);
  }

  // ------------------------------------------------------------ sfx

  function sfx(name, { pos, volume: vol = 1 } = {}) {
    if (!ctx || ctx.state !== 'running') return;
    const make = SFX[name];
    if (!make) {
      console.warn(`[audio] unknown sfx "${name}"`);
      return;
    }
    try {
      const mix = SFX_MIX[name] || {};
      const now = ctx.currentTime;
      if (now - (lastPlayed.get(name) ?? -1) < (mix.gap ?? 0.025)) return;

      let level = Number.isFinite(vol) ? Math.max(0, Math.min(2, vol)) : 1;
      let pan = 0;
      const p = toXYZ(pos);
      if (p) {
        const s = spatialise(listener, p, mix.ref ?? 7);
        level *= s.gain;
        pan = s.pan;
      }
      if (level < 0.012) return;
      lastPlayed.set(name, now);

      const input = gainNode(level);
      let out = input;
      if (pan && ctx.createStereoPanner) {
        out = ctx.createStereoPanner();
        out.pan.value = pan;
        input.connect(out);
      }
      out.connect(bus.sfx);
      let send = null;
      if (mix.send) {
        send = gainNode(mix.send, bus.sfxVerb);
        out.connect(send);
      }
      make(kit, input, now + 0.012);
      setTimeout(() => {
        input.disconnect();
        out.disconnect();
        send?.disconnect();
      }, 6000);
    } catch (err) {
      console.warn(`[audio] sfx ${name}`, err);
    }
  }

  // ------------------------------------------------------------ voice

  async function loadVoice(file) {
    if (voiceCache.has(file)) return voiceCache.get(file);
    const res = await fetch(new URL(file, VOICE_DIR));
    if (!res.ok) return null;
    const data = await res.arrayBuffer();
    const buf = await new Promise((resolve, reject) => {
      const p = ctx.decodeAudioData(data, resolve, reject);
      p?.catch?.(() => {});
    });
    voiceCache.set(file, buf);
    if (voiceCache.size > VOICE_CACHE) voiceCache.delete(voiceCache.keys().next().value);
    return buf;
  }

  function endVoice(line, fadeOut) {
    if (!line || line.finished) return;
    line.finished = true;
    clearTimeout(line.timeout);
    const { source, gain, pan, send } = line;
    if (source) {
      const cleanup = () => { gain.disconnect(); pan?.disconnect(); send?.disconnect(); };
      source.onended = cleanup;
      if (fadeOut) {
        gain.gain.setTargetAtTime(0, ctx.currentTime, 0.025);
        try { source.stop(ctx.currentTime + 0.15); } catch { /* already stopped */ }
      } else {
        setTimeout(cleanup, 1500);
      }
    }
    if (voice === line) {
      voice = null;
      applyDuck();
    }
    line.resolve();
  }

  function placeVoice(line, smooth) {
    if (!line.pos) return;
    const p = toXYZ(typeof line.pos === 'function' ? line.pos() : line.pos);
    if (!p) return;
    const s = spatialise(listener, p, 6);
    const level = Math.max(0.3, s.gain);          // stays intelligible at a distance
    if (smooth) {
      line.gain.gain.setTargetAtTime(level, ctx.currentTime, 0.12);
      line.pan?.pan.setTargetAtTime(s.pan * 0.7, ctx.currentTime, 0.1);
    } else {
      line.gain.gain.value = level;
      if (line.pan) line.pan.pan.value = s.pan * 0.7;
    }
  }

  function startVoice(line, buf) {
    const source = ctx.createBufferSource();
    source.buffer = buf;
    const gain = gainNode(1);
    source.connect(gain);
    let out = gain;
    if (line.pos && ctx.createStereoPanner) {
      out = ctx.createStereoPanner();
      gain.connect(out);
      line.pan = out;
    }
    out.connect(bus.voice);
    line.send = gainNode(0.12, bus.sfxVerb);
    out.connect(line.send);
    line.source = source;
    line.gain = gain;
    placeVoice(line, false);
    source.onended = () => endVoice(line, false);
    // a moment ahead, so it starts exactly when said
    const at = ctx.currentTime + 0.01;
    source.start(at);
    // never leave a caller hanging if the context stalls
    line.timeout = setTimeout(() => endVoice(line, true), (buf.duration + 1.5) * 1000);
    applyDuck();
    // currentTime is what is being mixed; what is heard by now left that way earlier (a lot earlier over Bluetooth)
    line.onStart?.(buf.duration, () => (ctx ? ctx.currentTime - (ctx.outputLatency || ctx.baseLatency || 0) - at : buf.duration));
  }

  /**
   * Play one voiced line (a path under assets/audio/voice/). pos: a point or () => point for a positional
   * line. onStart(seconds, heard) is called when it starts to sound; heard() is how many seconds of it have been
   * heard by now (below 0: none yet). Resolves when the line ends, is replaced or
   * stopped, or at once if it cannot be played.
   */
  function playVoice(file, { pos, onStart } = {}) {
    const previous = voice;
    voice = null;
    endVoice(previous, true);
    if (!ctx || ctx.state !== 'running' || !file) {
      applyDuck();
      return Promise.resolve();
    }
    return new Promise((resolve) => {
      const line = { resolve, pos, onStart, finished: false, source: null };
      voice = line;
      loadVoice(file).then((buf) => {
        if (line.finished) return;
        if (!buf || voice !== line) endVoice(line, false);
        else startVoice(line, buf);
      }).catch(() => endVoice(line, false));
      // un-duck if the replaced line is not followed by sound soon
      setTimeout(applyDuck, 600);
    });
  }

  function stopVoice() {
    endVoice(voice, true);
  }

  // ------------------------------------------------------------ frame + volume

  function update(dt, camera) {
    const e = camera?.matrixWorld?.elements;
    if (e) {
      listener.x = e[12];
      listener.y = e[13];
      listener.z = e[14];
      const len = Math.hypot(e[0], e[2]) || 1;
      listener.rx = e[0] / len;
      listener.rz = e[2] / len;
    }
    if (!ctx || ctx.state !== 'running') return;
    try {
      ambience.update(listener, Math.min(0.25, dt || 0));
      if (voice?.source) placeVoice(voice, true);
    } catch (err) {
      console.warn('[audio] update', err);
    }
  }

  function setVolume(kind, value) {
    const key = kind === 'ambient' ? 'ambience' : kind;
    if (!(key in volume) || !Number.isFinite(value)) return;
    volume[key] = Math.max(0, Math.min(1, value));
    if (ctx) bus[key].gain.setTargetAtTime(BASE[key] * volume[key], ctx.currentTime, 0.05);
  }

  function dispose() {
    disposed = true;
    endVoice(voice, false);
    clearInterval(timer);
    removeGestures();
    globalThis.document?.removeEventListener?.('visibilitychange', onVisibility);
    ctx?.close?.();
    ctx = null;
  }

  return {
    unlock,
    sfx,
    voice: playVoice,
    stopVoice,
    music,
    setZone,
    duck(on) {
      manualDuck = !!on;
      applyDuck();
    },
    update,
    setVolume,
    dispose,
    get context() { return ctx; },
    get track() { return wanted(); },
    /** Where the music has got to: { bpm, at } with `at` in beats, or null while there is none. */
    beat() { return ctx?.state === 'running' ? player?.beat() || null : null; },
  };
}

export default createAudio;
