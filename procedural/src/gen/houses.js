// The houses of the park as numbers. Each keeps the footprint, the storeys and the place of doors and shops of the
// model it stands in for (data/layout.json, colliders and signs were laid out round those). Two marks with the same
// name give two different houses: the seed (the mark's place) picks curtains, lit rooms, stones and flowers.
import { M } from './geo.js';
const win = (n, sill, o = {}) => ({ n, sill, w: 0.92, h: 1.6, ...o });
const CREAM = '#d8ccb4', OAK = '#3a2a22';
const town = (hw, z0, z1, col, colors, n, { front, shaped, roofMat, h, doorU, shutters, rise }) => ({
  box: { x0: -hw, x1: hw, z0, z1 }, colors: { trim: CREAM, ...colors },
  floors: [
    { h: 3.8, wall: 'plaster', col, ties: 1, front: [{ door: { u: doorU, w: 1.05, v: 0.68, h: 2.55, arch: 1, fan: 1, steps: 0.9, rail: 1 } }, ...front, { lantern: { u: 0, v: 3.1, intensity: 11, range: 9 } }], back: [{ door: { u: -hw * 0.45, w: 0.95, h: 2.15, planks: 1 } }, { door: { u: hw * 0.45, w: 0.9, h: 1.9, hood: 1, planks: 1 } }], right: [], left: [] },
    ...Array.from({ length: n }, (_, i) => ({ h: 2.77, wall: 'plaster', col, ties: 1, band: i === n - 1, front: [win(hw > 2.4 ? 3 : 2, 0.62, { w: hw > 2.4 ? 0.95 : 0.8, shutters, key: 1, lit: 0.5 })], back: [win(2, 0.7, { h: 1.5, w: 0.85, spread: 0.8 })], right: i === 0 ? [{ at: [1.2], sill: 0.7, w: 0.85, h: 1.5 }] : [{ at: [0.3 - i * 0.3, -1.9], sill: 0.7, w: 0.85, h: 1.5, lit: 0.3 }], left: i === 1 ? [{ at: [-1.4], sill: 0.7, w: 0.85, h: 1.5 }] : [] })),
  ],
  roof: { axis: 'z', h, mat: roofMat, shaped, rise, gwin: [0.7, 0.6, 1.05], eave: 0.28, verge: 0.2, rafters: false, dormers: hw > 1.95 ? [{ side: 'right', u: -(z1 - z0) * -0.18, v: 0.9, w: 1.05, h: 1.0 }] : [], chimneys: [{ x: hw * 0.45, z: -0.6, top: 3.8 + 2.77 * n + h + 1.0, w: 0.5, d: 0.9, mat: M.plaster, col }], pipes: [[1, 1], [-1, 1], [1, -1]] },
});
const sash = '#efe4cc';
export const HOUSES = {
  townhouse_rose: town(1.9, -4.2, 3.3, '#cf8a80', { paint: '#5c1a2e', roof: '#a8442c', sash }, 3, { doorU: 0.8, front: [{ at: [-0.85], sill: 1.35, w: 0.95, h: 1.75 }], shaped: 'step', h: 2.7, roofMat: M.pantile, shutters: 1, rise: 0.7 }),
  townhouse_mint: town(2.0, -3.95, 3.05, '#a3bda0', { paint: '#3c2a78', roof: '#a8442c', sash }, 2, { doorU: -0.9, front: [{ at: [0.95], sill: 1.35, w: 1.05, h: 1.85 }], shaped: 'neck', h: 3.1, roofMat: M.pantile, shutters: 1, rise: 1.0 }),
  townhouse_blue: town(2.7, -5.3, 4.35, '#7f82b8', { paint: '#22304a', roof: '#565e70', sash }, 3, { doorU: -1.7, front: [{ at: [0, 1.65], sill: 1.3, w: 1.0, h: 1.95 }], shaped: 'bell', h: 3.6, roofMat: M.slate, rise: 0.9 }),
  shop_keepsakes: {
    box: { x0: -3, x1: 3, z0: -4.05, z1: 3.05 }, colors: { trim: CREAM, paint: '#6e1228', roof: '#7a4434', sash },
    floors: [
      { h: 3.5, wall: 'plaster', col: '#d6c896', quoins: 1, front: [{ shop: { u0: -2.4, u1: 2.45, v1: 3.3, doorAt: 'l', name: 'KEEPSAKES' } }, { lantern: { u: -2.72, v: 2.2, intensity: 7 } }], right: [win(1, 0.9, { at: [-1.2], h: 1.4 })], left: [win(1, 0.9, { at: [0.8], h: 1.4 })], back: [{ door: { u: 1.3, w: 1, h: 2.1, planks: 1, hood: 1 } }, { at: [-1.2], sill: 0.95, w: 0.95, h: 1.3 }] },
      { h: 2.6, wall: 'plaster', col: '#d6c896', quoins: 1, front: [win(2, 0.65, { at: [-1.4, 1.4], box: 1, w: 0.9, h: 1.5, lit: 1 })], right: [win(2, 0.65, { h: 1.4, lit: 0.3 })], left: [win(2, 0.65, { h: 1.4 })], back: [win(2, 0.65, { h: 1.4 })] },
    ],
    roof: { axis: 'x', h: 4.55, mat: M.tile, gwin: [0.85, 1.1, 1.15], dormers: [{ side: 'front', u: -1.35, v: 0.95, w: 1.35, h: 1.3 }, { side: 'front', u: 1.35, v: 0.95, w: 1.35, h: 1.3 }], chimneys: [{ x: -1.8, z: -1.3, top: 11.8 }] },
  },
  tower_house_slate: {
    box: { x0: -2.2, x1: 4.1, z0: -4.2, z1: 2.9 }, colors: { trim: '#b8ab92', paint: '#43307e', roof: '#4e5a70', beam: OAK, sash: '#d8c8a8' },
    floors: [
      { h: 2.95, wall: 'rubble', col: '#75695a', quoins: 1, front: [{ door: { u: -0.45, w: 1.0, v: 0.12, h: 2.2, arch: 1, planks: 1, paint: '#7a5230' } }, { at: [2.0], sill: 1.0, w: 0.9, h: 1.5, arch: 1 }, { lantern: { u: 0.72, v: 2.3, intensity: 16, range: 9 } }], right: [win(1, 1.0, { at: [0], h: 1.4 })], back: [win(1, 1.0, { at: [0.2], h: 1.3 }), { door: { u: 1.8, w: 1, h: 2.1, planks: 1, paint: '#6a5a48' } }] },
      { h: 3.0, wall: 'timber', col: '#d3c9b4', pattern: 'x', jetty: 0.22, front: [win(1, 1.0, { at: [0.9], w: 1.0, h: 1.35, style: 'casement', shutters: 1, lit: 1 })], right: [win(1, 0.95, { style: 'casement', h: 1.4, at: [0] })], back: [win(1, 0.95, { style: 'casement', h: 1.4, at: [0] })], left: [] },
      { h: 3.0, wall: 'timber', col: '#d3c9b4', pattern: 'x', front: [win(1, 0.95, { at: [0.9], w: 1.0, h: 1.45, style: 'casement', lit: 1 })], right: [win(1, 0.95, { style: 'casement', h: 1.4, at: [0] })], back: [win(1, 0.95, { style: 'casement', h: 1.4, at: [0] })], left: [] },
    ],
    roof: { axis: 'x', h: 4.6, mat: M.slate, gable: 'timber', gableCol: '#d3c9b4', pattern: 'stud', gwin: [0.7, 1.0, 1.0], vergeA: -0.4, dormers: [{ side: 'front', u: 0.95, v: 1.2, w: 1.4, h: 1.15 }, { side: 'back', u: 0.9, v: 1.2, w: 1.2, h: 1.0 }], chimneys: [{ x: 2.4, z: -1.6, top: 14.6, mat: M.rubble, col: '#8a7d6c' }], pipes: [[1, 1], [1, -1]] },
    turrets: [{ x: -2.35, z: 2.45, r: 1.68, sides: 8, cone: 4.9, floors: [
      { h: 2.95, wall: 'rubble', col: '#6e6254', win: [0.5, 1.3, 1.1], arch: 1 }, { h: 2.9, wall: 'rubble', col: '#6e6254', win: [0.5, 1.0, 1.1], arch: 1 }, { h: 2.9, wall: 'rubble', col: '#6e6254', win: [0.5, 1.2, 1.1], arch: 1 }, { h: 3.4, k: 1.06, wall: 'rubble', col: '#75695a', win: [0.62, 1.35, 1.35], arch: 1, every: 1 }] }],
  },
  shop_corner_curios: {
    box: { x0: -5.2, x1: 4.7, z0: -4.7, z1: 4.0 }, colors: { trim: '#c4b9a2', paint: '#3a2468', roof: '#4a5468', beam: '#2c221e', sash: '#d8c8a8' },
    floors: [
      { h: 3.6, wall: 'plaster', col: '#b9ad97', quoins: 1, front: [{ shop: { u0: -1.35, u1: 2.9, v1: 3.45, doorAt: 'c', name: 'CURIOS' } }, win(1, 0.95, { at: [-3.3], w: 1.05, h: 1.65 })], right: [{ shop: { u0: -2.6, u1: 1.75, v1: 3.45, doorAt: 'c', name: 'RELICS' } }, win(1, 0.95, { at: [3.1], w: 1.05, h: 1.65 })], back: [{ door: { u: -0.9, w: 1.0, h: 2.2, planks: 1 } }, win(2, 1.0, { at: [1.6, 3.4], h: 1.6 })], left: [win(2, 1.0)] },
      ...[0, 1].map((i) => ({ h: 2.95, wall: 'timber', col: '#b5ab95', pattern: 'stud', jetty: i ? 0 : 0.2, jettySides: 1, front: [win(3, 0.95, { at: [-3.8, -1.2, 1.4], w: 1.1, h: 1.4, style: 'casement', lit: 0.5 })], right: [win(2, 0.95, { at: [0.0, 2.9], w: 1.1, h: 1.4, style: 'casement', lit: 0.5 })], back: [win(3, 0.95, { w: 1.0, h: 1.4, style: 'casement' })], left: [win(2, 0.95, { w: 1.0, h: 1.4, style: 'casement' })] })),
    ],
    roof: { axis: 'x', h: 4.9, mat: M.slate, gable: 'timber', gableCol: '#b5ab95', pattern: 'stud', gwin: [0.75, 1.1, 1.1], dormers: [{ side: 'front', u: -2.7, v: 1.3, w: 1.45, h: 1.15 }, { side: 'front', u: -0.1, v: 1.3, w: 1.45, h: 1.15 }], chimneys: [{ x: -3.1, z: -1.7, top: 15.4, pots: 3, w: 1.0 }], pipes: [[-1, 1], [-1, -1], [1, -1]] },
    turrets: [{ x: 4.35, z: 3.6, r: 1.3, sides: 10, cone: 4.4, mat: M.tile, col: '#8d7d68', floors: [
      { h: 3.6, wall: 'ashlar', col: '#b9ad97', k: 0.92, win: [0.46, 1.0, 1.5], arch: 1 }, { h: 2.95, wall: 'timber', col: '#b5ab95', win: [0.52, 0.8, 1.6], every: 1, style: 'casement' }, { h: 2.95, wall: 'timber', col: '#b5ab95', win: [0.52, 0.8, 1.6], every: 1, style: 'casement' }, { h: 1.2, wall: 'timber', col: '#b5ab95', win: [0.5, 0.28, 0.65], every: 1, style: 'casement' }] }],
  },
  cafe_gallery_default: {
    box: { x0: -5.4, x1: 5.4, z0: -5.0, z1: 2.5 }, colors: { trim: '#b8ab92', paint: '#42287a', roof: '#b0664c', beam: '#3c2a1e', sash: '#d8c8a8' }, flowers: ['#e0588e', '#f29ac6'],
    floors: [
      { h: 3.2, wall: 'rubble', col: '#80705e', quoins: 1, band: false, front: [{ shop: { u0: -4.6, u1: -1.35, v1: 3.0, doorAt: 'c', name: 'COFFEE' } }, { shop: { u0: 1.35, u1: 4.6, v1: 3.0, doorAt: 'c', name: 'PATISSERIE' } }, { door: { u: 0, w: 1.15, v: 0.1, h: 2.35 } }], right: [win(2, 1.0, { w: 1.15, h: 1.3, shutters: 1, style: 'sash' })], left: [win(2, 1.0, { w: 1.15, h: 1.3, shutters: 1 })], back: [win(3, 1.0, { at: [-3.7, -1.2, 1.3], w: 1.15, h: 1.3, shutters: 1 }), { door: { u: 3.9, w: 1.05, h: 2.2, planks: 1 } }] },
      { h: 2.55, wall: 'timber', col: '#cfc6a6', pattern: 'brace', front: [win(3, 0.35, { at: [-3.6, 0, 3.6], w: 1.1, h: 1.75, style: 'casement', lit: 1 })], right: [win(2, 0.8, { w: 1.0, h: 1.2, style: 'casement' })], left: [win(2, 0.8, { w: 1.0, h: 1.2, style: 'casement' })], back: [win(3, 0.8, { w: 1.05, h: 1.2, style: 'casement', shutters: 1 })] },
    ],
    roof: { axis: 'x', h: 5.4, mat: M.tile, gable: 'timber', gableCol: '#cfc6a6', pattern: 'brace', gwin: [0.8, 1.1, 1.1], eave: 0.45, sag: 0.16, front: 2.45, dormers: [{ side: 'front', u: -2.5, v: 1.7, w: 1.4, h: 1.1 }, { side: 'front', u: 2.5, v: 1.7, w: 1.4, h: 1.1 }], chimneys: [{ x: -2.1, z: -1.9, top: 12.6 }], pipes: [[1, -1]] },
    gallery: { z: 5.0, y: 3.2, top: 5.75, bays: 3, flowers: [[1.9, 2.2], [8.9, 2.2]] },
  },
  shop_perfume: {
    box: { x0: -2.65, x1: 2.65, z0: -3.85, z1: 3.55 }, colors: { trim: '#c9bca4', paint: '#3e2a86', roof: '#82452f', beam: '#4a3226', sash: '#d8c8a8' },
    floors: [
      { h: 3.4, wall: 'brick', col: '#93604c', quoins: 1, front: [{ shop: { u0: -2.3, u1: 2.3, v1: 3.2, doorAt: 'r', name: 'PERFUME', awning: '#6a3fb0' } }], right: [win(1, 1.0, { at: [-1.4], h: 1.4 })], left: [win(1, 1.0, { at: [1.2], h: 1.4 })], back: [{ door: { u: -1.1, w: 1.0, h: 2.1, planks: 1 } }, win(1, 1.0, { at: [1.1], h: 1.4 })] },
      ...[0, 1].map((i) => ({ h: 2.65, wall: 'timber', col: '#d8d2c4', pattern: i ? 'stud' : 'stud', jetty: i ? 0 : 0.16, front: [win(2, 0.75, { w: 0.95, h: 1.4, style: 'casement', lit: 0.7 })], right: [win(2, 0.75, { w: 0.95, h: 1.4, style: 'casement' })], left: [win(2, 0.75, { w: 0.95, h: 1.4, style: 'casement' })], back: [win(2, 0.75, { w: 0.95, h: 1.4, style: 'casement' })] })),
    ],
    roof: { axis: 'z', h: 3.6, mat: M.tile, gable: 'timber', gableCol: '#d8d2c4', pattern: 'stud', gwin: [0.8, 0.85, 1.15], dormers: [{ side: 'right', u: -1.0, v: 0.7, w: 1.2, h: 1.15 }, { side: 'left', u: 0.4, v: 0.7, w: 1.2, h: 1.15 }], chimneys: [{ x: 0.9, z: -2.3, top: 13.4 }] },
  },
  house_stone_gable: {
    box: { x0: -3.15, x1: 3.15, z0: -5.3, z1: 4.35 }, colors: { trim: '#cabd9f', paint: '#641830', roof: '#4c566c', sash },
    floors: [
      { h: 3.6, wall: 'ashlar', col: '#b8ac96', quoins: 1, front: [{ door: { u: 1.2, w: 1.1, v: 0.5, h: 2.35, arch: 1, steps: 0.85, rail: 1, planks: 1 } }, win(1, 1.15, { at: [-1.3], h: 1.7, w: 1.0 }), { lantern: { u: 0.05, v: 2.25, intensity: 11, range: 8 } }], right: [win(2, 1.15, { at: [1.6, -2.1], h: 1.4 })], left: [win(2, 1.15, { h: 1.4 })], back: [{ door: { u: 1.2, w: 1.05, h: 2.4, v: 0.2, planks: 1 } }, win(1, 1.15, { at: [-1.3], h: 1.4 })] },
      { h: 2.95, wall: 'brick', col: '#8d7454', quoins: 1, front: [win(2, 0.6, { at: [-1.3, 1.3], w: 1.05, h: 1.85, hood: 1, lit: 1 })], right: [win(2, 0.75, { at: [1.6, -2.1], h: 1.45, lit: 0.4 })], left: [win(2, 0.75, { h: 1.45 })], back: [win(2, 0.75, { h: 1.45 })] },
      { h: 2.85, wall: 'brick', col: '#8d7454', quoins: 1, front: [win(2, 0.7, { at: [-1.3, 1.3], w: 0.95, h: 1.5, lit: 0.5 })], right: [win(2, 0.75, { at: [1.6, -2.1], h: 1.35, lit: 0.4 })], left: [win(2, 0.75, { h: 1.35 })], back: [win(2, 0.75, { h: 1.35 })] },
    ],
    roof: { axis: 'z', h: 4.75, mat: M.slate, coped: 1, gwin: [0.95, 0.65, 1.4], sag: 0.05, dormers: [{ side: 'right', u: 0.8, v: 1.5, w: 1.2, h: 1.1 }], chimneys: [{ x: 0, z: -4.9, top: 16.0, w: 1.0, pots: 3, mat: M.brick, col: '#8d7454' }, { x: -1.0, z: -2.5, top: 15.5, mat: M.brick, col: '#8d7454' }] },
  },
  house_stone_rose: {
    box: { x0: -2.65, x1: 2.65, z0: -3.75, z1: 3.0 }, colors: { trim: '#cabd9f', paint: '#263a8c', roof: '#7c4230', sash },
    floors: [
      { h: 3.6, wall: 'ashlar', col: '#b8ac96', quoins: 1, front: [{ door: { u: -1.1, w: 1.1, v: 0.5, h: 2.35, arch: 1, steps: 0.85, rail: 1, planks: 1 } }, win(1, 1.15, { at: [1.15], h: 1.7, w: 1.0 }), { lantern: { u: 0.1, v: 2.25, intensity: 11, range: 8 } }], right: [win(1, 1.1, { at: [1.2], h: 1.5 })], left: [win(1, 1.1, { at: [1.2], h: 1.5 })], back: [{ door: { u: -1.1, w: 1.05, h: 2.2, planks: 1 } }, win(1, 1.1, { at: [1.1], h: 1.5 })] },
      { h: 2.95, wall: 'plaster', col: '#bb6f7c', quoins: 1, front: [{ at: [-1.1], sill: 0.08, w: 1.05, h: 2.05, hood: 1, lit: 1 }, win(1, 0.6, { at: [1.15], h: 1.75, w: 1.0, hood: 1, lit: 1 }), { balcony: { u: -1.1, v: 0.0, w: 2.0 } }], right: [win(2, 0.75, { h: 1.5, lit: 0.3 }), { flue: { u: 0, w: 1.1 } }], left: [win(2, 0.75, { h: 1.5 })], back: [win(2, 0.75, { h: 1.5 })] },
      { h: 2.75, wall: 'plaster', col: '#bb6f7c', quoins: 1, front: [win(2, 0.7, { at: [-1.1, 1.15], h: 1.4, lit: 0.6 })], right: [win(2, 0.75, { h: 1.35 }), { flue: { u: 0, w: 1.1 } }], left: [win(2, 0.75, { h: 1.35 })], back: [win(2, 0.75, { h: 1.35 })] },
    ],
    roof: { axis: 'x', h: 4.4, mat: M.tile, coped: 1, sag: 0.05, dormers: [{ side: 'front', u: -1.1, v: 1.3, w: 1.25, h: 1.15 }], chimneys: [{ x: 2.35, z: -0.4, top: 15.6, w: 0.6, d: 1.1, pots: 1, mat: M.plaster, col: '#bb6f7c' }] },
  },
  house_timber_herringbone: {
    box: { x0: -2.45, x1: 2.45, z0: -3.5, z1: 3.4 }, colors: { trim: '#b8ab92', paint: '#283a86', roof: '#b0664c', beam: '#4a3024', sash: '#d8c8a8' },
    floors: [
      { h: 2.95, wall: 'rubble', col: '#80705e', quoins: 1, front: [{ door: { u: -0.95, w: 1.0, v: 0.12, h: 2.05, planks: 1, hood: 1 } }, win(1, 0.95, { at: [1.35], w: 0.65, h: 1.3 }), { lantern: { u: 0.3, v: 2.0, intensity: 13, range: 8 } }], right: [win(2, 1.1, { w: 0.8, h: 1.1 })], left: [win(2, 1.1, { w: 0.8, h: 1.1 })], back: [{ door: { u: -0.9, w: 1.0, h: 2.05, planks: 1, hood: 1 } }, win(1, 1.0, { at: [1.1], h: 1.2 })] },
      { h: 2.9, wall: 'timber', col: '#ddd2c8', pattern: 'herring', jetty: 0.2, front: [win(2, 1.0, { w: 1.15, h: 1.3, style: 'casement', box: 1, lit: 0.8 })], right: [win(1, 1.0, { at: [0], w: 1.0, h: 1.25, style: 'casement' })], left: [win(1, 1.0, { at: [1.2], w: 1.0, h: 1.25, style: 'casement' })], back: [win(2, 1.0, { w: 1.0, h: 1.25, style: 'casement' })] },
      { h: 2.75, wall: 'timber', col: '#ddd2c8', pattern: 'herring', front: [win(2, 0.95, { w: 1.15, h: 1.3, style: 'casement', lit: 0.8 })], right: [win(1, 0.95, { at: [2.1], w: 1.0, h: 1.25, style: 'casement' })], left: [win(1, 0.95, { at: [-1.2], w: 1.0, h: 1.25, style: 'casement' })], back: [win(2, 0.95, { w: 1.0, h: 1.25, style: 'casement' })] },
    ],
    roof: { axis: 'z', h: 3.3, mat: M.tile, gable: 'timber', gableCol: '#ddd2c8', pattern: 'herring', gwin: [0.7, 0.6, 1.2], sag: 0.22, dormers: [{ side: 'right', u: -1.7, v: 0.8, w: 1.25, h: 1.0 }, { side: 'left', u: 1.7, v: 0.8, w: 1.25, h: 1.0 }], chimneys: [{ x: -0.7, z: -2.1, top: 13.2, mat: M.rubble, col: '#8a7d6c' }] },
  },
  house_timber_default: {
    box: { x0: -3.45, x1: 3.45, z0: -4.15, z1: 4.05 }, colors: { trim: '#b8ab92', paint: '#42287a', roof: '#b0664c', beam: '#4c3038', sash: '#d8c8a8' },
    floors: [
      { h: 3.35, wall: 'rubble', col: '#80705e', quoins: 1, band: false, front: [{ shop: { u0: -2.8, u1: 2.1, v1: 3.1, doorAt: 'l', name: 'MASQUES' } }], right: [win(1, 1.1, { at: [0.6], h: 1.2 })], left: [win(1, 1.1, { at: [-1.2], h: 1.2 })], back: [{ door: { u: 1.7, w: 1.0, h: 2.2, planks: 1, hood: 1 } }, win(1, 1.1, { at: [-1.2], w: 1.1, h: 1.2, shutters: 1 })] },
      { h: 2.95, wall: 'timber', col: '#d6d0c4', pattern: 'curve', jetty: 0.22, front: [win(3, 0.95, { w: 1.2, h: 1.3, style: 'casement', box: 1, lit: 0.7 })], right: [win(2, 0.95, { w: 1.05, h: 1.25, style: 'casement' })], left: [win(2, 0.95, { w: 1.05, h: 1.25, style: 'casement' })], back: [win(2, 0.95, { w: 1.05, h: 1.25, style: 'casement' })] },
    ],
    roof: { axis: 'z', h: 4.5, mat: M.tile, gable: 'timber', gableCol: '#d6d0c4', pattern: 'brace', gwin: [0.95, 0.8, 1.2], sag: 0.2, eave: 0.42, dormers: [{ side: 'right', u: -2.3, v: 1.0, w: 1.35, h: 1.1 }, { side: 'right', u: 0.8, v: 1.0, w: 1.35, h: 1.1 }, { side: 'left', u: -0.8, v: 1.0, w: 1.35, h: 1.1 }, { side: 'left', u: 2.3, v: 1.0, w: 1.35, h: 1.1 }], chimneys: [{ x: 0.8, z: -2.3, top: 12.6, mat: M.rubble, col: '#8a7d6c' }] },
  },
};
