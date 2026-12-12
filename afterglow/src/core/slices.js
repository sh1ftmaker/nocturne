// Work that looks at everything in the park, a little at a time.

/** Runs a generator a millisecond or so at a time, with the frames in between. */
export async function inSlices(steps, ms = 1) {
  for (;;) {
    const end = performance.now() + ms;
    do { const r = steps.next(); if (r.done) return r.value; } while (performance.now() < end);
    await new Promise((r) => setTimeout(r, 12));
  }
}

/** Everything under root in order, `many` at a time: visit(object, value) gives the value its children get. */
export function* each(root, value, visit, many = 60) {
  const stack = [root, value];
  let n = 0;
  while (stack.length) {
    const v = stack.pop(), o = stack.pop(), next = visit(o, v);
    for (let i = o.children.length - 1; i >= 0; i--) stack.push(o.children[i], next);
    if (++n % many === 0) yield;
  }
}
