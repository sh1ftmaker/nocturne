// Her words: one short line at a time, floating by her head in the world. No box, no name plate. When a
// line waits on an answer, two small marks (nod, shake) sit under it, for the first three such lines of a
// session only. A line that has a recording (talk/voices.js) is spoken from her head as it shows, and stays
// up until she has finished saying it.
import * as THREE from 'three';

const NOD = '<svg viewBox="0 0 24 24"><path d="M12 4v15M6.5 13.5 12 19l5.5-5.5" /></svg>';
const SHAKE = '<svg viewBox="0 0 24 24"><path d="M3 12h18M7 7.5 3 12l4 4.5M17 7.5l4 4.5-4 4.5" /></svg>';
const HINTS = 3;
const VOICE_WAIT = 1.5; // seconds a line waits past its reading time for a recording still loading
const _p = new THREE.Vector3();

/** How long a line stays up, from its length alone. */
export const readTime = (text) => Math.min(6.5, Math.max(1.7, 1.0 + String(text).length * 0.058));

export function createCaption({ root, camera, voices = null }) {
  const box = document.createElement('div');
  box.className = 'nk-caption';
  const words = document.createElement('p');
  const marks = document.createElement('div');
  marks.className = 'nk-caption-marks';
  marks.innerHTML = NOD + SHAKE;
  box.append(words, marks);
  root.append(box);

  let now = null; // { anchor, left, done, ask, soft, voice }
  let hinted = 0;
  let x = 0, y = 0, placed = false;

  function finish() {
    const c = now;
    now = null;
    box.classList.remove('on', 'ask');
    c?.voice?.stop();
    c?.done();
  }

  return {
    /** Her own words are up (a show's or the announcer's line does not count: speech replaces it). */
    get busy() { return !!now && !now.soft; },
    get text() { return now ? words.textContent : ''; },
    /**
     * Show a line by a world point. anchor: () => Vector3 (her head). ask: the line waits on a nod or a
     * shake. who: the speaker's id, for the recording. Resolves when its time is up (and she has finished
     * saying it) or another line replaces it.
     */
    say(anchor, text, { ask = false, seconds, soft = false, who } = {}) {
      if (now) finish();
      if (!text) return Promise.resolve();
      words.textContent = text;
      const hint = ask && hinted < HINTS;
      if (hint) hinted++;
      box.classList.toggle('ask', hint);
      placed = false;
      box.classList.add('on');
      const voice = voices?.say(text, { who, pos: anchor }) || null;
      return new Promise((done) => { now = { anchor, left: seconds ?? readTime(text), done, ask, soft, voice }; });
    },
    /** Keep the current line up while something waits on the guest. */
    hold(seconds) { if (now) now.left = Math.max(now.left, seconds); },
    clear() { if (now) finish(); },
    /** Take down a show or announcer line, if that is still what is up. */
    clearSoft() { if (now?.soft) finish(); },
    update(dt) {
      if (!now) return;
      now.left -= dt;
      if (now.left <= 0) {
        // the words stay up while she is still saying them; a recording that has not started in time is dropped
        const v = now.voice;
        if (!v?.playing || (!v.started && now.left < -VOICE_WAIT)) { finish(); return; }
      }
      const w = window.innerWidth, h = window.innerHeight;
      let tx = w / 2, ty = h * 0.2;
      const at = now.anchor?.();
      if (at) {
        _p.copy(at);
        _p.y += 0.42;
        _p.project(camera);
        if (_p.z < 1 && _p.z > -1) {
          tx = (_p.x * 0.5 + 0.5) * w;
          ty = (-_p.y * 0.5 + 0.5) * h;
        } else {
          // she is behind the view: the line waits at the edge she is nearest
          tx = _p.x > 0 ? w * 0.14 : w * 0.86;
          ty = h * 0.3;
        }
      }
      const half = Math.min(box.offsetWidth / 2 + 16, w / 2);
      tx = Math.min(w - half, Math.max(half, tx));
      ty = Math.min(h * 0.78, Math.max(box.offsetHeight + 18, ty));
      if (!placed) { x = tx; y = ty; placed = true; } else {
        const k = Math.min(1, dt * 10);
        x += (tx - x) * k;
        y += (ty - y) * k;
      }
      box.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px) translate(-50%, -100%)`;
    },
  };
}
