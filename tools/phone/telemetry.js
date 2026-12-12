// What happens on a real phone: errors, frame times, memory, and a sign of life. A plain script before everything else,
// so that it also sees a start that fails. tools/phone/serve.mjs puts it into the page it serves and takes what it
// sends; the published park has none of it.
(() => {
  const id = Math.random().toString(36).slice(2, 10), EVERY = 4000, now = () => performance.now();
  let n = 0, events = [];
  const texts = new Map(); // the same message is sent once, then counted
  const say = (kind, parts) => {
    const text = [].concat(parts).map((p) => (p instanceof Error ? `${p.message}\n${p.stack || ''}` : typeof p === 'object' ? (() => { try { return JSON.stringify(p); } catch { return String(p); } })() : String(p))).join(' ').slice(0, 900);
    const known = texts.get(text);
    if (known) { known.times++; return; }
    if (texts.size > 200) return;
    texts.set(text, { times: 0 });
    events.push({ at: Math.round(now()), kind, text });
  };
  for (const kind of ['error', 'warn']) { const own = console[kind]; console[kind] = function (...a) { say(kind, a); return own.apply(console, a); }; }
  addEventListener('error', (e) => say('uncaught', e.target && e.target !== window ? `did not load: ${e.target.src || e.target.href}` : [e.message, `${e.filename}:${e.lineno}:${e.colno}`, e.error?.stack || '']), true);
  addEventListener('unhandledrejection', (e) => say('rejected', e.reason));
  addEventListener('webglcontextlost', () => say('graphics', 'context lost'), true);
  addEventListener('webglcontextrestored', () => say('graphics', 'context restored'), true);

  // ---- frames: main.js calls frame() at the start of each, lap(name) after each part, done() at the end
  let gaps = [], steps = [], parts = {}, slow = [], laps = null, from = 0, mark = 0, before = 0, gap = 0;
  const round = (v) => Math.round(v * 100) / 100;
  window.__probe = {
    tell: (kind, what) => say(kind, what),
    frame() { const t = now(); gap = before ? t - before : 0; before = from = mark = t; laps = {}; },
    lap(name) { const t = now(), d = t - mark; mark = t; laps[name] = (laps[name] || 0) + d; },
    done() {
      const step = now() - from;
      if (gap > 0 && gap < 5000) gaps.push(gap);
      steps.push(step);
      for (const k in laps) parts[k] = (parts[k] || 0) + laps[k];
      // the gap before this frame is the last frame's doing: its parts, and what ran between the two
      if (gap > 50 && last) slow.push({ at: Math.round(from), gap: round(gap), step: round(last.step), parts: last.laps, zone: zone() });
      last = { step, laps: Object.fromEntries(Object.entries(laps).filter(([, d]) => d >= 2).map(([k, d]) => [k, round(d)])) };
    },
  };
  let last = null;
  const zone = () => { try { return __nk.world.zoneAt(__nk.player.position); } catch { return null; } };
  const of = (list) => {
    if (!list.length) return null;
    const s = [...list].sort((a, b) => a - b), q = (k) => round(s[Math.min(s.length - 1, Math.floor(s.length * k))]);
    return { n: s.length, mean: round(s.reduce((a, b) => a + b, 0) / s.length), p50: q(0.5), p95: q(0.95), p99: q(0.99), worst: round(s[s.length - 1]), over34: s.filter((g) => g > 34).length, over50: s.filter((g) => g > 50).length, over100: s.filter((g) => g > 100).length };
  };

  const device = () => {
    const c = window.__nk?.renderer, gl = c?.getContext?.(), x = gl?.getExtension?.('WEBGL_debug_renderer_info');
    return { agent: navigator.userAgent, screen: [screen.width, screen.height, devicePixelRatio], cores: navigator.hardwareConcurrency, memory: navigator.deviceMemory, card: gl ? gl.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : gl.RENDERER) : null, largest: gl?.getParameter(gl.MAX_TEXTURE_SIZE), page: location.pathname + location.search };
  };
  const state = () => {
    const nk = window.__nk;
    if (!nk) return { label: document.querySelector('.load-label')?.textContent };
    const out = { started: !!nk.started, ready: !!nk.modules, label: nk.started ? undefined : document.querySelector('.load-label')?.textContent };
    const take = (k, f) => { try { const v = f(); if (v !== undefined && v !== null) out[k] = v; } catch { /* not there yet */ } };
    take('zone', zone);
    take('at', () => nk.player.position.toArray().map((v) => Math.round(v)));
    take('calls', () => nk.renderer.info.render.calls);
    take('triangles', () => nk.renderer.info.render.triangles);
    take('held', () => ({ geometries: nk.renderer.info.memory.geometries, textures: nk.renderer.info.memory.textures, programs: nk.renderer.info.programs?.length }));
    take('pictures', () => nk.pictures && { full: nk.pictures.full, mb: Math.round(nk.pictures.bytes / 1e6), known: nk.pictures.known });
    take('freedMB', () => nk.vertexBytesFreed && Math.round(nk.vertexBytesFreed / 1e6));
    take('heapMB', () => performance.memory && Math.round(performance.memory.usedJSHeapSize / 1e6));
    take('quality', () => [nk.post.quality, round(nk.post.scale), ...nk.post.size]);
    take('gpuMs', () => nk.post.gpuMs && round(nk.post.gpuMs));
    take('mascots', () => nk.scene.children.filter((o) => o.name.startsWith('mascot_')).length);
    take('hold', () => nk.holds?.active?.mode?.kind || nk.holds?.active?.kind);
    return out;
  };

  let told = false;
  function send(why) {
    const body = { id, n: n++, t: Math.round(now()), why, state: state() };
    if (!told) { body.device = device(); told = !!body.device.card; }
    if (events.length) body.events = events.splice(0, 30);
    const again = [...texts].filter(([, v]) => v.times).map(([text, v]) => { const times = v.times; v.times = 0; return { text: text.slice(0, 120), times }; });
    if (again.length) body.again = again.slice(0, 20);
    if (steps.length) {
      const frames = steps.length;
      body.frames = { gap: of(gaps), step: of(steps), parts: Object.fromEntries(Object.entries(parts).map(([k, v]) => [k, round(v / frames)]).filter(([, v]) => v >= 0.05).sort((a, b) => b[1] - a[1])) };
      body.slow = slow.sort((a, b) => b.gap - a.gap).slice(0, 8);
    }
    gaps = []; steps = []; parts = {}; slow = [];
    try { fetch('telemetry', { method: 'POST', keepalive: why !== 'beat', body: JSON.stringify(body) }).catch(() => {}); } catch { /* no net */ }
  }
  send('open');
  setInterval(() => { if (!document.hidden) send('beat'); }, EVERY);
  document.addEventListener('visibilitychange', () => { before = 0; last = null; send(document.hidden ? 'hidden' : 'shown'); });
  addEventListener('pagehide', () => send('closed'));
})();
