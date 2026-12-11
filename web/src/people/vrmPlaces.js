// Where a VRM mascot takes the guest. She has no corner and no ride of her own, so both are picked from what is
// near her, out of the marks the park was built with.
import * as THREE from 'three';
import { flatDist } from './util.js';

const NEAR = 10, FAR = 75;   // metres a carry should cover
const STEP = 1.0;            // the guest is set down this far in front of her

/**
 * The end of a carry, in the shape of a nook (holds/modes/carry.js): { pos, yaw, stand() }. She stops at
 * stand(), turns her back on pos and sets the guest down in front of her.
 */
export function pickCorner(ctx, m, def, last = null) {
  const world = ctx.world;
  const found = [];
  const mine = (p) => !def.land || world.zoneAt(p) === def.land; // a crew stays in its own land
  const reach = (p) => { const d = flatDist(p, m.pos); return d > NEAR && d < FAR && Math.abs(p.y - m.pos.y) < 14 && mine(p) ? d : 0; };
  if (def.takes.includes('view')) {
    for (const s of world.marks('PHOTO') || []) {
      const d = reach(s.pos);
      if (!d || world.blocked?.(s.pos, 0.5)) continue;
      // facing the way the picture is taken, if there is floor for the guest there
      for (const turn of [0, 0.8, -0.8, 1.6, -1.6, Math.PI]) {
        const yaw = (s.yaw || 0) + turn;
        const f = new THREE.Vector3(Math.sin(yaw), 0, Math.cos(yaw));
        const spot = s.pos.clone().addScaledVector(f, STEP);
        if (world.blocked?.(spot, 0.4) || Math.abs(world.ground(spot.x, spot.z, s.pos.y) - s.pos.y) > 0.3) continue;
        const at = s.pos.clone();
        found.push({ key: s.id, d, pos: at.clone().addScaledVector(f, -2), yaw, stand: () => at.clone() });
        break;
      }
    }
  }
  if (def.takes.includes('nook')) {
    for (const n of ctx.together?.nooks() || []) {
      const d = reach(n.pos);
      // somebody else's corner is free while she is away from it
      const owner = ctx.mascots.get(n.key);
      if (!d || (owner && flatDist(owner.pos, n.pos) < 12)) continue;
      found.push({ key: n.key, d, pos: n.pos, yaw: n.yaw, stand: (r = 1.2) => n.local(0, 0, r).setY(n.pos.y) });
    }
  }
  if (!found.length) return null;
  // one of the nearer ones, and not the same one twice running
  found.sort((a, b) => a.d - b.d);
  const list = found.filter((f) => f.key !== last).slice(0, 4);
  return list[Math.floor(Math.random() * list.length)] || found[0];
}

/** Where a drag goes: { pos, ride }: one of her favourite rides if it is near, else any ride, else a show. */
export function pickRide(ctx, m, def) {
  const near = (kind) => (ctx.world.marks(kind) || [])
    .map((s) => ({ s, d: flatDist(s.pos, m.pos) })).filter((x) => x.d > 6 && x.d < FAR && Math.abs(x.s.pos.y - m.pos.y) < 14)
    .sort((a, b) => a.d - b.d);
  const rides = near('RIDE').filter((x) => { const r = ctx.rides?.get?.(x.s.id); return !r || !r.broken; });
  const ride = (def.rides || []).map((id) => rides.find((x) => x.s.id === id)).find(Boolean) || rides[0];
  if (ride) return { pos: ride.s.pos.clone(), ride: ride.s.id };
  const other = near('SHOW')[0] || near('GAME')[0] || near('PHOTO')[0];
  return other ? { pos: other.s.pos.clone() } : null;
}
