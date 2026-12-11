// The recorded voices: which spoken lines have a file in assets/audio/voice/ and how to play one.
// assets/audio/voice/index.json maps a line id to [character, seconds, text]; lines are found by their
// exact words (and the speaker, where two of them share the words), so a line whose text has changed
// since it was recorded stays silent. Only the index is fetched up front; each file is fetched when its
// line is first said (core/audio.js keeps the last few decoded).
import { webURL } from '../people/util.js';

export function createVoices(ctx) {
  const byText = new Map(); // text -> [{ id, who, file, seconds }]
  const byId = new Map();

  fetch(webURL('assets/audio/voice/index.json')).then((r) => (r.ok ? r.json() : null)).then((index) => {
    for (const [id, [who, seconds, text]] of Object.entries(index || {})) {
      const v = { id, who, file: `${who}/${id}.m4a`, seconds };
      byId.set(id, v);
      if (!byText.has(text)) byText.set(text, []);
      byText.get(text).push(v);
    }
  }).catch(() => {});

  function find(text, who) {
    const list = byText.get(text);
    if (!list) return null;
    return list.find((v) => v.who === who) || list[0];
  }

  /**
   * Speak a recorded line if there is one: { playing, started, seconds, stop() } or null.
   * playing stays true while the file loads and sounds.
   */
  function start(v, pos) {
    if (!v || !ctx.audio?.voice) return null;
    const line = { playing: true, started: false, seconds: v.seconds, stop: () => ctx.audio.stopVoice() };
    let mine = true;
    ctx.audio.voice(v.file, { pos, onStart: () => { line.started = true; } }).then(() => {
      line.playing = false;
      mine = false;
    });
    line.stop = () => { if (mine && line.playing) ctx.audio.stopVoice(); };
    return line;
  }

  return {
    find,
    /** A mascot's (or Orla's) line by its words; pos: () => her head. */
    say: (text, { who, pos } = {}) => start(find(text, who), pos),
    /** A show or announcer line by its id, from a point (or everywhere, without one). */
    play: (id, pos) => start(byId.get(id), pos),
  };
}
