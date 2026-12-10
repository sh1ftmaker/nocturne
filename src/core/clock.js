// The park clock: a repeating 600 s cycle with fixed show start times.
export const CYCLE = 600;
export const SHOW_TIMES = {
  soundcheck: 60, changing: 150, paperstar: 210, watch: 270, cabaret: 330, parade: 420, fireworks: 540,
};

export function createClock() {
  let t = 30;
  return {
    get t() { return t; },
    cycle: CYCLE,
    shows: SHOW_TIMES,
    next(showId) {
      const s = SHOW_TIMES[showId];
      if (s === undefined) return Infinity;
      return (s - t + CYCLE) % CYCLE;
    },
    // Lands a hair before the start so that a "crossed the start time" test fires on the next frame.
    force(showId) {
      const s = SHOW_TIMES[showId];
      if (s !== undefined) t = (s - 0.02 + CYCLE) % CYCLE;
    },
    tick(dt) { t = (t + dt) % CYCLE; },
  };
}
