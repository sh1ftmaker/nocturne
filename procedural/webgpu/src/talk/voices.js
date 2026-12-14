// The recorded voices: which spoken lines have a file in assets/audio/voice/ and how to play one.
// assets/audio/voice/index.json maps a line id to [character, seconds, text]; lines are found by their
// exact words and the speaker, so a line whose text has changed since it was recorded stays silent. Only the index is fetched up front; each file is fetched when its
// line is first said (core/audio.js keeps the last few decoded).
import { webURL } from '../people/util.js';
import { personaOf } from '../people/vrmCast.js';
import { mouthOf } from './mouths.js';

export function createVoices(ctx) {
  const byText = new Map(); // text -> [{ id, who, file, seconds }]
  const byId = new Map();

  fetch(webURL('assets/audio/voice/index.json')).then((r) => (r.ok ? r.json() : null)).then((index) => {
    for (const [id, [who, seconds, text]] of Object.entries(index || {})) {
      const v = { id, who, file: `${who}/${id}.m4a`, seconds, text };
      byId.set(id, v);
      if (!byText.has(text)) byText.set(text, []);
      byText.get(text).push(v);
    }
  }).catch(() => {});

  function find(text, who) {
    // her persona: two bodies of one character share a voice, and the one who has a post is not who had it before
    who = who && personaOf(who);
    if (who === 'darkness') who = 'wanderer'; // Lunalia's recordings were made under that name
    const list = byText.get(text);
    if (!list) return null;
    // never in someone else's voice
    return who ? list.find((v) => v.who === who) || null : list[0];
  }

  /**
   * Speak a recorded line if there is one: { playing, started, seconds, text, heard, mouth, stop() } or null.
   * playing stays true while the file loads and sounds; from started on, heard() is how far into it the ears are.
   * mouth: what her lips do (talk/mouths.js), once that is there.
   */
  function start(v, pos) {
    if (!v || !ctx.audio?.voice) return null;
    const line = { playing: true, started: false, seconds: v.seconds, text: v.text, heard: null, mouth: null, stop: () => ctx.audio.stopVoice() };
    let mine = true;
    ctx.audio.voice(v.file, { pos, onStart: (_, heard) => { line.started = true; line.heard = heard; } }).then(() => {
      line.playing = false;
      mine = false;
    });
    line.stop = () => { if (mine && line.playing) ctx.audio.stopVoice(); };
    return line;
  }

  /** And the mouth of whoever says it goes with it (people/vrmActor.js lips). */
  function speak(v, pos, speaker) {
    const line = start(v, pos);
    if (line && speaker?.actor?.lips) {
      mouthOf(v).then((track) => { line.mouth = track; });
      speaker.actor.lips(line);
    }
    return line;
  }

  /** Who is on a show's stage, or near it, when it is her line. */
  function onStage(v, pos) {
    const m = pos && ctx.mascots?.get(v.who);
    return m && Math.hypot(m.pos.x - pos.x, m.pos.z - pos.z) < 12 ? m : null;
  }

  return {
    find,
    /** The words of a recording, by its id. */
    text: (id) => byId.get(id)?.text || null,
    /** A mascot's (or Lunalia's) line by its words; pos: () => her head. */
    say: (text, { who, pos } = {}) => speak(find(text, who), pos, who && ctx.mascots?.get(who)),
    /** A show or announcer line by its id and current words, from a point (or everywhere, without one). */
    play: (id, text, pos) => { const v = byId.get(id); return v && v.text === text ? speak(v, pos, onStage(v, pos)) : null; },
  };
}
