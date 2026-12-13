// Where the hold camera goes for each of them, on top of what the mode asks for. Hair, hats and skirts are
// different on every mascot, so the side that shows both faces is too: yaw swings the camera round the pair
// (radians, positive = towards her left), back pulls it away by about her silhouette, up raises it, pitch
// tips it.
import { vrmOf } from '../people/vrmCast.js';

const VIEWS = {
  hug: {
    // her face from her right front; the guest's chin is over her left shoulder (hug.js `aside`)
    princess: { yaw: -2.4, back: 0.5, up: 0.15 },
    witch: { yaw: -2.4, back: 0.6, up: 0.1 },
    roxy: { back: 0.9, up: 0.15 },
    valkyrie: { back: 1.4, up: 0.05 },
    pirate: { back: 0.5, up: 0.1 },
  },
  carry: {
    // bridal: from her front quarter, close enough to read both heads
    knight: { back: -0.6, up: 0.1 },
    princess: { back: -0.3, up: 0.15 },
  },
  dance: {
  },
  rise: {},
};

const NONE = { yaw: 0, back: 0, up: 0, pitch: 0 };
// (a VRM mascot's are in her entry, people/vrmCast.js `views`)
export const viewFor = (kind, id) => ({ ...NONE, ...((vrmOf(id)?.views || { [kind]: VIEWS[kind]?.[id] })[kind] || {}) });
