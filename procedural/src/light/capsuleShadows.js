// 0-Texture-Unit Analytic Character Capsule Shadows.
// Packs up to 24 nearest actors (player, visible mascots, nearby guests) into a uniform vec4 array
// so every lit surface receives grounded contact occlusion and directional soft shadows from nearby
// streetlamps with ZERO extra texture samplers (Apple Silicon MAX_TEXTURE_IMAGE_UNITS = 16 safe).
import * as THREE from 'three';

export const CAPSULE_MAX = 24;
const MAX_DIST = 35;
const MAX_DIST2 = MAX_DIST * MAX_DIST;

export const capsuleUniforms = {
  uNkCaps: { value: Array.from({ length: CAPSULE_MAX }, () => new THREE.Vector4(0, -1000, 0, 0)) },
  uNkCapOn: { value: 0.0 },
};

export const CAPSULE_PARS = /* glsl */`
uniform vec4 uNkCaps[ ${CAPSULE_MAX} ];
uniform float uNkCapOn;
`;

// Runs inside core/lighting.js BODY right after direct lighting (lamps + dynamic + dusk + moon).
// Expects: nkP (world pos), nkDomVec (luminance-weighted nearby lamp direction sum), geometryPosition (view pos).
// Produces: nkCapAO (contact occlusion factor 0.48..1.0) and attenuates reflectedLight.directDiffuse / directSpecular.
export const CAPSULE_BODY = /* glsl */`
float nkCapAO = 1.0;
#ifndef NK_CHARACTER
if ( uNkCapOn > 0.5 && dot( geometryPosition, geometryPosition ) < 1444.0 ) {
  float nkDomLen = length( nkDomVec );
  vec3 nkCapL = nkDomLen > 0.005 ? ( nkDomVec / nkDomLen ) : vec3( 0.3388, 0.4584, -0.8172 );
  if ( nkCapL.y < 0.22 ) nkCapL = normalize( vec3( nkCapL.x, 0.22, nkCapL.z ) );
  float nkCapDenom = max( 1.0 - nkCapL.y * nkCapL.y, 1e-4 );
  float nkCapDir = 1.0;
  for ( int nkCapI = 0; nkCapI < ${CAPSULE_MAX}; nkCapI ++ ) {
    vec4 nkCap = uNkCaps[ nkCapI ];
    if ( nkCap.w < 0.01 ) break;
    if ( nkP.y > nkCap.y + 1.9 || nkP.y < nkCap.y - 2.5 ) continue;
    vec3 nkCapOff = nkP - nkCap.xyz;
    float nkCapH2 = dot( nkCapOff.xz, nkCapOff.xz );
    if ( nkCapH2 > 36.0 ) continue;
    // 1. Contact occlusion right under & around the character's feet
    if ( nkCapOff.y <= 0.35 && nkCapOff.y >= -0.45 && nkCapH2 < 0.5625 ) {
      float nkCapVF = ( 1.0 - smoothstep( 0.02, 0.35, nkCapOff.y ) ) * smoothstep( -0.45, -0.05, nkCapOff.y );
      float nkCapRF = 1.0 - smoothstep( nkCap.w * 0.45, 0.75, sqrt( nkCapH2 ) );
      nkCapAO = min( nkCapAO, 1.0 - 0.52 * nkCapRF * nkCapVF );
    }
    // 2. Analytic directional soft capsule shadow along dominant nearby streetlamp vector
    vec3 nkCapPA = nkCapOff - vec3( 0.0, 0.25, 0.0 );
    float nkCapDot = dot( nkCapPA, nkCapL );
    float nkCapT = max( 0.0, ( nkCapL.y * nkCapPA.y - nkCapDot ) / nkCapDenom );
    float nkCapU = clamp( nkCapPA.y + nkCapL.y * nkCapT, 0.0, 1.30 );
    nkCapT = max( 0.0, nkCapU * nkCapL.y - nkCapDot );
    nkCapU = clamp( nkCapPA.y + nkCapL.y * nkCapT, 0.0, 1.30 );
    float nkCapDist = length( nkCapPA + nkCapL * nkCapT - vec3( 0.0, nkCapU, 0.0 ) );
    float nkCapPen = 0.08 + 0.14 * nkCapT;
    float nkCapOcc = ( 1.0 - smoothstep( nkCap.w - nkCapPen * 0.35, nkCap.w + nkCapPen, nkCapDist ) )
      * ( 1.0 - smoothstep( 0.6, 5.8, nkCapT ) );
    nkCapDir = min( nkCapDir, 1.0 - nkCapOcc * 0.78 );
  }
  reflectedLight.directDiffuse *= nkCapDir * mix( 1.0, nkCapAO, 0.45 );
  reflectedLight.directSpecular *= nkCapDir * nkCapAO;
}
#endif
`;

export function createCapsuleShadows(initialCtx = null) {
  let enabled = true;
  let activeCount = 0;

  // Pre-allocated top-K buffers (sorted ascending by squared distance to camera) for zero per-frame allocations.
  const topX = new Float32Array(CAPSULE_MAX);
  const topY = new Float32Array(CAPSULE_MAX);
  const topZ = new Float32Array(CAPSULE_MAX);
  const topR = new Float32Array(CAPSULE_MAX);
  const topD2 = new Float32Array(CAPSULE_MAX);

  let n = 0;
  function insert(x, y, z, r, d2) {
    if (d2 > MAX_DIST2) return;
    let i;
    if (n < CAPSULE_MAX) {
      i = n++;
    } else if (d2 < topD2[CAPSULE_MAX - 1]) {
      i = CAPSULE_MAX - 1;
    } else {
      return;
    }
    while (i > 0 && d2 < topD2[i - 1]) {
      topX[i] = topX[i - 1];
      topY[i] = topY[i - 1];
      topZ[i] = topZ[i - 1];
      topR[i] = topR[i - 1];
      topD2[i] = topD2[i - 1];
      i--;
    }
    topX[i] = x;
    topY[i] = y;
    topZ[i] = z;
    topR[i] = r;
    topD2[i] = d2;
  }

  function update(ctx) {
    const c = ctx || initialCtx || (typeof window !== 'undefined' ? window.__nk : null);
    if (c && !c.capsuleShadows) c.capsuleShadows = api;
    if (!enabled) {
      activeCount = 0;
      return;
    }
    const camPos = c?.camera?.position;
    const slots = capsuleUniforms.uNkCaps.value;
    if (!camPos) {
      for (let i = 0; i < CAPSULE_MAX; i++) slots[i].set(0, -1000, 0, 0);
      activeCount = 0;
      return;
    }

    const cx = camPos.x;
    const cy = camPos.y;
    const cz = camPos.z;
    n = 0;

    // 1. Player
    const p = c.player?.position;
    if (p) {
      const dx = p.x - cx, dy = p.y - cy, dz = p.z - cz;
      insert(p.x, p.y, p.z, 0.28, dx * dx + dy * dy + dz * dz);
    }

    // 2. Visible mascots (ctx.mascots.list is a function in modules/mascots.js)
    const mascots = typeof c.mascots?.list === 'function' ? c.mascots.list() : c.mascots?.list;
    if (Array.isArray(mascots)) {
      for (let i = 0; i < mascots.length; i++) {
        const m = mascots[i];
        if (!m || (m.root && !m.root.visible)) continue;
        const mp = m.pos || m.position || m.root?.position;
        if (!mp) continue;
        const dx = mp.x - cx, dy = mp.y - cy, dz = mp.z - cz;
        insert(mp.x, mp.y, mp.z, 0.28, dx * dx + dy * dy + dz * dz);
      }
    }

    // 3. Nearby guests (ctx.guests.list is an array in modules/guests.js)
    const guests = c.guests?.list;
    if (Array.isArray(guests)) {
      for (let i = 0; i < guests.length; i++) {
        const g = guests[i];
        if (!g) continue;
        let gx, gy, gz;
        if (g.phys) {
          gx = g.phys.px;
          gy = g.phys.ground;
          gz = g.phys.pz;
        } else {
          gx = g.x + (g.ox || 0);
          gy = g.y + (g.lift || 0);
          gz = g.z + (g.oz || 0);
        }
        const dx = gx - cx, dy = gy - cy, dz = gz - cz;
        const d2 = dx * dx + dy * dy + dz * dz;
        if (d2 <= MAX_DIST2) {
          const r = (g.role === 'sit' ? 0.28 : 0.26) * (g.scale || 1.0);
          insert(gx, gy, gz, r, d2);
        }
      }
    }

    for (let i = 0; i < n; i++) {
      slots[i].set(topX[i], topY[i], topZ[i], topR[i]);
    }
    for (let i = n; i < CAPSULE_MAX; i++) {
      slots[i].set(0, -1000, 0, 0);
    }
    activeCount = n;
  }

  const api = {
    uniforms: capsuleUniforms,
    get enabled() { return enabled; },
    setEnabled(on) {
      enabled = !!on;
      capsuleUniforms.uNkCapOn.value = enabled ? 1.0 : 0.0;
      return enabled;
    },
    get count() { return activeCount; },
    update,
  };

  if (initialCtx && !initialCtx.capsuleShadows) {
    initialCtx.capsuleShadows = api;
  } else if (typeof queueMicrotask === 'function') {
    queueMicrotask(() => {
      if (typeof window !== 'undefined' && window.__nk && !window.__nk.capsuleShadows) {
        window.__nk.capsuleShadows = api;
      }
    });
  }

  return api;
}
