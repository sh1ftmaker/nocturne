// The park clock: a repeating 600 s cycle, which is one night from 6 PM to 4 AM at a park minute a second, with fixed show
// start times. SHOW_TIMES is the programme: a show that is not in it is off everywhere (stage, seat, pause sheet, journal,
// passport, quests, its audience). All of them are since 2026-12-12; what happens at night is up to the mascots. They were
// soundcheck: 60, changing: 150, paperstar: 210, watch: 270, cabaret: 330, parade: 420, fireworks: 540.
export const CYCLE = 600;
export const SHOW_TIMES = {};
const OPENS = 18 * 60; // the park's time at t = 0, in minutes

/** The park's time of night at t seconds into the cycle: '7:30 PM'. */
export function timeOf(t) {
  const m = (OPENS + Math.floor(t)) % 1440, h = Math.floor(m / 60);
  return `${h % 12 || 12}:${String(m % 60).padStart(2, '0')} ${h < 12 ? 'AM' : 'PM'}`;
}

export function createClock() {
  let t = 30;
  let night = 1; // since the guest came in
  return {
    get t() { return t; },
    get night() { return night; },
    cycle: CYCLE,
    shows: SHOW_TIMES,
    /** When a show starts, as the clock on the screen would say it. */
    when: (showId) => timeOf(SHOW_TIMES[showId]),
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
    tick(dt) { t += dt; if (t >= CYCLE) { t %= CYCLE; night++; } },
  };
}
