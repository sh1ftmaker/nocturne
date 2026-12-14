// Reverb impulse and a light-weight stereo spatialiser shared by sfx, voice and ambience.

/** Generated stereo impulse response: pre-delay, exponential decay, darkening tail. */
export function makeImpulse(ctx, seconds, decay = 3, preDelay = 0.018) {
  const sr = ctx.sampleRate;
  const len = Math.floor(sr * seconds);
  const buf = ctx.createBuffer(2, len, sr);
  const skip = Math.floor(sr * preDelay);
  for (let c = 0; c < 2; c++) {
    const d = buf.getChannelData(c);
    let y = 0;
    for (let i = skip; i < len; i++) {
      const x = (i - skip) / (len - skip);
      const a = 0.85 - 0.7 * x;
      y += a * (Math.random() * 2 - 1 - y);
      d[i] = y * Math.pow(1 - x, decay) * Math.min(1, (i - skip) / (sr * 0.008));
    }
    for (let n = 0; n < 7; n++) {                    // a few early reflections
      const at = skip + Math.floor(sr * (0.006 + Math.random() * 0.06));
      if (at < len) d[at] += (Math.random() < 0.5 ? -1 : 1) * (0.5 - n * 0.05);
    }
  }
  return buf;
}

export function toXYZ(pos) {
  if (!pos) return null;
  const p = Array.isArray(pos) ? { x: pos[0], y: pos[1], z: pos[2] } : pos;
  return Number.isFinite(p.x) && Number.isFinite(p.y) && Number.isFinite(p.z) ? p : null;
}

/**
 * listener: {x,y,z,rx,rz} where (rx,rz) is the camera's right vector.
 * With `max`, gain fades to zero at max; without it, it falls off like 1/distance.
 */
export function spatialise(listener, pos, ref = 8, max = 0) {
  const dx = pos.x - listener.x;
  const dy = pos.y - listener.y;
  const dz = pos.z - listener.z;
  const distance = Math.hypot(dx, dy, dz);
  let gain;
  if (max) gain = distance <= ref ? 1 : Math.max(0, 1 - (distance - ref) / (max - ref)) ** 2;
  else gain = distance <= ref ? 1 : ref / (ref + 1.2 * (distance - ref));
  const flat = Math.hypot(dx, dz);
  const side = flat > 0.001 ? (dx * listener.rx + dz * listener.rz) / flat : 0;
  const pan = Math.max(-1, Math.min(1, side * 0.75 * Math.min(1, flat / Math.max(1, ref * 0.6))));
  return { gain, pan, distance };
}
