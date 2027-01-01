/** Reads a model packed by pack.mjs. `size` is its rough length in characters, for the loading bar. */
export async function data(url, size = 1, progress = () => {}) {
  const r = await fetch(url); if (!r.ok) throw new Error(url + ' ' + r.status); const rd = r.body.getReader(), parts = []; let got = 0;
  for (; ;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); got += value.length; progress(Math.min(1, got / size)); }
  const list = JSON.parse(await new Blob(parts).text()); parts.length = 0; const bits = []; let rest = performance.now();
  for (const s of list) { const t = atob(s), u = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) u[i] = t.charCodeAt(i); bits.push(u); if (performance.now() - rest > 12) { await new Promise(r => setTimeout(r)); rest = performance.now(); } } // pauses keep the loading bar moving
  const out = new Uint8Array(bits.reduce((n, b) => n + b.length, 0)); let o = 0; for (const b of bits) { out.set(b, o); o += b.length; } return out;
}
