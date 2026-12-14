// Configuration for Nocturne Phase 2: WebGPU + TSL Golden Checkpoint Showcase

export const LANDS = [
  {
    id: 'arrival',
    label: 'Arrival',
    key: '1',
    glb: '../assets/glb/arrival.glb',
    manifest: '../data/manifest/arrival.json',
    accent: '#ffd080',
    spawn: { pos: [0.0, 0.0, 94.0], lookAt: [0.0, 4.5, 42.0] },
    orbit: { pos: [26.0, 22.0, 92.0], target: [-2.0, 4.0, 52.0] },
  },
  {
    id: 'market',
    label: 'Market',
    key: '2',
    glb: '../assets/glb/market.glb',
    manifest: '../data/manifest/market.json',
    accent: '#ff8a48',
    spawn: { pos: [-58.5, 1.68, 54.6], lookAt: [-64.0, 5.0, 46.0] },
    orbit: { pos: [-34.0, 24.0, 82.0], target: [-62.0, 4.0, 52.0] },
  },
  {
    id: 'foundry',
    label: 'Foundry',
    key: '3',
    glb: '../assets/glb/foundry.glb',
    manifest: '../data/manifest/foundry.json',
    accent: '#ffaa44',
    spawn: { pos: [57.6, 1.95, 49.2], lookAt: [64.0, 6.0, 44.0] },
    orbit: { pos: [34.0, 26.0, 82.0], target: [60.0, 6.0, 50.0] },
  },
  {
    id: 'cyber',
    label: 'Cyber',
    key: '4',
    glb: '../assets/glb/cyber.glb',
    manifest: '../data/manifest/cyber.json',
    accent: '#28e4ff',
    spawn: { pos: [-27.3, 5.0, -44.5], lookAt: [-30.0, 12.0, -56.0] },
    orbit: { pos: [4.0, 28.0, -14.0], target: [-30.0, 10.0, -48.0] },
  },
  {
    id: 'garden',
    label: 'Garden',
    key: '5',
    glb: '../assets/glb/garden.glb',
    manifest: '../data/manifest/garden.json',
    accent: '#46efc8',
    spawn: { pos: [69.3, 5.0, -43.0], lookAt: [72.0, 7.5, -54.0] },
    orbit: { pos: [40.0, 24.0, -18.0], target: [70.0, 6.0, -46.0] },
  },
];

// 3D Radiance Probe Grid dimensions (24 x 6 x 24 = 3,456 real-time GPU compute probes)
export const GI_GRID = {
  GX: 24,
  GY: 6,
  GZ: 24,
  get PROBE_COUNT() {
    return this.GX * this.GY * this.GZ;
  },
  // Covers all 5 lands in unified world coordinates
  MIN: [-96, -2, -98],
  SIZE: [192, 42, 206],
};

// Storage-buffer capacities
export const MAX_LIGHTS = 200;    // 40 LIGHT marks x 5 lands
export const CAPSULE_COUNT = 24;  // 1 Player + 6 Hero Mascots + 17 Strolling Guests

// Hero VRM mascot & guest capsule palette (linear-friendly vibrant plush tints)
export const HERO_MASCOTS = [
  { name: 'Player',   pos: [0, 1.0, 94],        radius: 0.65, orbitR: 0.0, speed: 0.0,  color: [0.95, 0.88, 0.72] },
  { name: 'Princess', pos: [-70.0, 2.2, 58.0],  radius: 0.85, orbitR: 6.5, speed: 0.34, color: [0.98, 0.34, 0.56] },
  { name: 'Pirate',   pos: [64.0, 2.2, 58.0],   radius: 0.85, orbitR: 7.0, speed: 0.30, color: [0.98, 0.72, 0.24] },
  { name: 'Knight',   pos: [-27.0, 6.0, -60.0], radius: 0.85, orbitR: 6.0, speed: 0.32, color: [0.82, 0.86, 1.00] },
  { name: 'Valkyrie', pos: [-38.0, 6.0, -41.0], radius: 0.85, orbitR: 7.5, speed: 0.38, color: [0.24, 0.86, 1.00] },
  { name: 'Roxy',     pos: [-23.0, 6.0, -50.0], radius: 0.85, orbitR: 5.5, speed: 0.42, color: [0.98, 0.28, 0.78] },
  { name: 'Witch',    pos: [76.0, 6.0, -48.0],  radius: 0.85, orbitR: 6.8, speed: 0.28, color: [0.68, 0.34, 1.00] },
];

// Strolling guest patrol anchors distributed across all 5 lands
export const GUEST_ANCHORS = [
  { pos: [-6, 1.2, 68],   orbitR: 5.5, speed: 0.36, color: [1.00, 0.68, 0.36] },
  { pos: [7, 1.2, 60],    orbitR: 6.2, speed: 0.31, color: [0.42, 0.84, 0.96] },
  { pos: [0, 2.2, 42],    orbitR: 7.0, speed: 0.29, color: [0.96, 0.52, 0.78] },
  { pos: [-12, 2.2, 34],  orbitR: 4.8, speed: 0.40, color: [0.58, 0.92, 0.62] },
  { pos: [-54, 2.2, 54],  orbitR: 6.5, speed: 0.33, color: [1.00, 0.58, 0.30] },
  { pos: [-64, 2.2, 44],  orbitR: 5.2, speed: 0.38, color: [0.98, 0.82, 0.40] },
  { pos: [-48, 2.2, 36],  orbitR: 5.8, speed: 0.27, color: [0.92, 0.40, 0.52] },
  { pos: [54, 2.2, 54],   orbitR: 6.0, speed: 0.35, color: [1.00, 0.62, 0.26] },
  { pos: [64, 2.2, 42],   orbitR: 5.5, speed: 0.30, color: [0.78, 0.84, 0.95] },
  { pos: [48, 2.2, 34],   orbitR: 6.4, speed: 0.39, color: [0.96, 0.74, 0.36] },
  { pos: [-16, 6.0, -34], orbitR: 6.5, speed: 0.41, color: [0.22, 0.92, 1.00] },
  { pos: [-42, 6.0, -52], orbitR: 7.0, speed: 0.34, color: [1.00, 0.30, 0.76] },
  { pos: [-28, 6.0, -42], orbitR: 5.0, speed: 0.44, color: [0.52, 0.42, 1.00] },
  { pos: [-12, 6.0, -56], orbitR: 6.2, speed: 0.32, color: [0.32, 0.98, 0.74] },
  { pos: [66, 6.0, -40],  orbitR: 5.8, speed: 0.29, color: [0.34, 0.96, 0.82] },
  { pos: [74, 6.0, -58],  orbitR: 6.0, speed: 0.33, color: [0.76, 0.48, 1.00] },
  { pos: [60, 6.0, -52],  orbitR: 5.4, speed: 0.36, color: [1.00, 0.54, 0.78] },
];
