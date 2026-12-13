// What the mouth does in each recorded line: assets/audio/mouth/<character>.json, made from the recordings by
// voice/lipsync.py (which says how to run it again). A character's file, some 4 to 20 KB, is fetched when she first speaks.
// people/vrmActor.js plays the track by the clock of the sound.
import { webURL } from '../people/util.js';

// the shapes of a key, as voice/lipsync.py numbers them (0, a pause, and 7, an M, B or P, are shut lips: open is 0)
export const AA = 1, IH = 2, OU = 3, EE = 4, OH = 5, FV = 6;
const HEAD = 8, BASE = 91; // digits of the recording's hash; printable characters from # to ~ without the backslash
const files = new Map();   // character -> promise of { line id: string }

const digit = (s, i) => { const c = s.charCodeAt(i); return c > 92 ? c - 36 : c - 35; };

/** -> { n, at: seconds, shape, open: 0 to 1 } of its keys, or null if it was made for another take. */
function read(s, seconds) {
  if (!s || Math.abs((digit(s, HEAD) * BASE + digit(s, HEAD + 1)) / 100 - seconds) > 0.03) return null;
  const n = (s.length - HEAD - 2) / 2;
  const track = { n, at: new Float32Array(n), shape: new Uint8Array(n), open: new Float32Array(n) };
  for (let i = 0, t = 0; i < n; i++) {
    const p = HEAD + 2 + i * 2, v = digit(s, p + 1);
    track.at[i] = (t += digit(s, p)) / 100;
    track.shape[i] = Math.floor(v / 11);
    track.open[i] = (v % 11) / 10;
  }
  return n ? track : null;
}

/** The track of a recording of talk/voices.js ({ id, who, seconds }), or null. */
export function mouthOf({ id, who, seconds }) {
  if (!files.has(who)) {
    files.set(who, fetch(webURL(`assets/audio/mouth/${who}.json`)).then((r) => (r.ok ? r.json() : {})).catch(() => ({})));
  }
  return files.get(who).then((all) => read(all[id], seconds));
}
