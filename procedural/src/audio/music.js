// Lookahead sequencer. Each playing song is a "deck" with its own channel strips and fade
// gains, so tracks crossfade cleanly and a deck that is fading out can be revived in place.

import { SONGS, composePass } from './songs.js';
import { INSTRUMENTS } from './instruments.js';

const LOOKAHEAD = 0.35;   // seconds scheduled ahead of the audio clock
const TAIL = 4;           // seconds a silent deck stays connected so reverb/releases finish

class Deck {
  constructor(kit, id, dry, wet) {
    const ctx = kit.ctx;
    this.kit = kit;
    this.id = id;
    this.song = SONGS[id];
    this.spb = 60 / this.song.bpm;
    this.pass = 0;
    this.index = 0;
    this.part = composePass(id, 0);
    this.passStart = ctx.currentTime + 0.12;
    this.retireAt = Infinity;
    this.nodes = [];

    const gain = (v, dest) => {
      const g = ctx.createGain();
      g.gain.value = v;
      if (dest) g.connect(dest);
      this.nodes.push(g);
      return g;
    };
    this.fadeDry = gain(0, dry);
    this.fadeWet = gain(0, wet);

    let delayIn = null;
    if (this.song.delay) {
      delayIn = gain(1);
      const d = ctx.createDelay(2);
      d.delayTime.value = Math.min(1.9, this.song.delay.beats * this.spb);
      const lp = ctx.createBiquadFilter();
      lp.type = 'lowpass';
      lp.frequency.value = 2600;
      const fb = gain(this.song.delay.feedback, d);
      delayIn.connect(d);
      d.connect(lp);
      lp.connect(fb);
      lp.connect(this.fadeDry);
      this.nodes.push(d, lp);
    }

    this.channels = {};
    for (const [name, m] of Object.entries(this.song.mix)) {
      const input = gain((m.gain ?? 1) * (this.song.level ?? 1));
      const pump = gain(1);
      input.connect(pump);
      let out = pump;
      if (m.pan && ctx.createStereoPanner) {
        const p = ctx.createStereoPanner();
        p.pan.value = m.pan;
        pump.connect(p);
        this.nodes.push(p);
        out = p;
      }
      out.connect(this.fadeDry);
      if (m.send) out.connect(gain(m.send, this.fadeWet));
      if (m.delay && delayIn) out.connect(gain(m.delay, delayIn));
      this.channels[name] = { input, pump };
    }
  }

  fade(to, seconds) {
    const now = this.kit.ctx.currentTime;
    // equal-power curve: two songs that are not alike, crossfaded linearly, dip 3 dB in the middle
    const len = Math.max(0.05, seconds);
    for (const g of [this.fadeDry.gain, this.fadeWet.gain]) {
      const from = g.value;
      g.cancelScheduledValues(now);
      g.setValueAtTime(from, now);
      const curve = new Float32Array(33);
      for (let i = 0; i < curve.length; i++) {
        const x = (i / (curve.length - 1)) * (Math.PI / 2);
        curve[i] = to > from ? from + (to - from) * Math.sin(x) : to + (from - to) * Math.cos(x);
      }
      g.setValueCurveAtTime(curve, now, len);
    }
    this.retireAt = to === 0 ? now + seconds + TAIL : Infinity;
    this.silentAt = to === 0 ? now + seconds : Infinity;
  }

  schedule(now) {
    if (now > this.silentAt) return;
    const until = now + LOOKAHEAD;
    for (let guard = 0; guard < 2000; guard++) {
      const ev = this.part.events[this.index];
      if (!ev) {
        const end = this.passStart + this.part.beats * this.spb;
        if (end > until) return;
        this.passStart = end;
        this.part = composePass(this.id, ++this.pass);
        this.index = 0;
        continue;
      }
      const t = this.passStart + ev.beat * this.spb;
      if (t > until) return;
      this.index++;
      if (t < now - 0.03) continue;          // fell behind: drop rather than burst
      this.play(ev, Math.max(t, now));
    }
  }

  play(ev, t) {
    const ch = this.channels[ev.ch];
    if (!ch) return;
    if (ev.inst === 'pump') {                // side-chain "breathing" on the kick
      const g = ch.pump.gain;
      g.setTargetAtTime(1 - ev.vel, t, 0.012);
      g.setTargetAtTime(1, t + 0.09, 0.11);
      return;
    }
    const inst = INSTRUMENTS[ev.inst];
    if (inst) inst(this.kit, ch.input, t, ev.midi, ev.dur * this.spb, ev.vel, ev.o);
  }

  dispose() {
    for (const n of this.nodes) n.disconnect();
    this.nodes.length = 0;
  }
}

export class MusicPlayer {
  /** @param dry destination for the direct signal  @param wet reverb input */
  constructor(kit, dry, wet) {
    this.kit = kit;
    this.dry = dry;
    this.wet = wet;
    this.decks = new Map();
    this.current = null;
  }

  play(id, fade = 2.5) {
    if (id && !SONGS[id]) {
      console.warn(`[audio] unknown music id "${id}"`);
      return;
    }
    if (id === this.current) return;
    const anything = this.decks.size > 0;
    this.current = id;
    for (const deck of this.decks.values()) {
      if (deck.id !== id && deck.retireAt === Infinity) deck.fade(0, fade);
    }
    if (!id) return;
    let deck = this.decks.get(id);
    if (!deck) {
      deck = new Deck(this.kit, id, this.dry, this.wet);
      this.decks.set(id, deck);
    } else if (this.kit.ctx.currentTime > deck.silentAt) {
      // it had gone silent: restart cleanly from the top
      deck.dispose();
      deck = new Deck(this.kit, id, this.dry, this.wet);
      this.decks.set(id, deck);
    }
    deck.fade(1, anything ? fade : Math.min(fade, 1.2));
    deck.schedule(this.kit.ctx.currentTime);
  }

  /** Where the song that plays has got to: { bpm, at } with `at` in beats, or null. */
  beat() {
    const deck = this.decks.get(this.current);
    return deck ? { bpm: deck.song.bpm, at: (this.kit.ctx.currentTime - deck.passStart) / deck.spb } : null;
  }

  tick() {
    const now = this.kit.ctx.currentTime;
    for (const [id, deck] of this.decks) {
      if (now > deck.retireAt) {
        deck.dispose();
        this.decks.delete(id);
      } else {
        deck.schedule(now);
      }
    }
  }
}
