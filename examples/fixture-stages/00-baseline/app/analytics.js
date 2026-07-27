// Minimal in-page analytics queue. A real deployment would forward
// window.__q to a collector; the fixture just needs calls to be traceable.
export function track(name, props = {}) {
  window.__q = window.__q || [];
  window.__q.push([name, props, Date.now()]);
}
