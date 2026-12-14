// WebGPU-native LanternTown catalogue helper (assets/glb/lt/, modules/buildings.js).
// Preserves the createCatalogue(table, shared) API without WebGL-only onBeforeCompile GLSL hooks.
import { applyNocturneLightNode } from '../core/lighting.js';

// name (after "lt:", up to the next ":") -> [palette slot, land tint, broad variation, foot shade]
const RULES = [
  [/^(ashlar_|stone_smooth|stone_rough|mortar)/, 'stone', 0.55, 1, 1],
  [/^rubble_/, 'rubble', 0.55, 1, 1],
  [/^plaster_/, 'plaster', 0.6, 1, 1],
  [/^brick_/, 'brick', 0.45, 1, 1],
  [/^(wood_oak|wood_weathered|wood_planks|wood_endgrain)/, 'timber', 0.4, 0.8, 0.6],
  [/^wood_painted/, null, 0, 0.7, 0.8],
  [/^(terracotta|roof_tile_)/, 'roof', 0.6, 1, 0],
  [/^(roof_slate|slate)/, 'roof2', 0.6, 1, 0],
  [/^(flagstone_|sett_)/, 'paving', 0.6, 1, 0],
  [/^(leaf|hedge)/, 'foliage', 0.35, 0.8, 0],
  [/^copper_patina/, null, 0, 0.8, 0],
];

export function createCatalogue(_table, _shared) {
  const done = new WeakSet();
  let off = false;
  const stats = { materials: 0, geometries: 0, bytes: 0 };

  function rule(name) {
    if (!name?.startsWith('lt:')) return null;
    const stem = name.slice(3).split(':')[0];
    return RULES.find((r) => r[0].test(stem)) || null;
  }

  function catalogue(material) {
    if (off || !material) return false;
    const r = rule(material?.name);
    if (!r) return false;
    if (done.has(material)) return true;
    done.add(material);
    if (material.isNodeMaterial) {
      applyNocturneLightNode(material);
    }
    stats.materials++;
    return true;
  }

  function disable() {
    off = true;
  }

  return { catalogue, stats, rule, disable };
}
