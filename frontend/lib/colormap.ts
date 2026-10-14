// Same magma-like ramp the backend uses for Grad-CAM overlays (fsv_evidence._MAGMA).
const STOPS: [number, [number, number, number]][] = [
  [0, [0, 0, 4]],
  [0.25, [81, 18, 124]],
  [0.5, [183, 55, 121]],
  [0.75, [252, 137, 97]],
  [1, [252, 253, 191]],
];

export function magma(t: number): [number, number, number] {
  const x = Math.min(Math.max(t, 0), 1);
  for (let i = 1; i < STOPS.length; i++) {
    const [p1, c1] = STOPS[i];
    const [p0, c0] = STOPS[i - 1];
    if (x <= p1) {
      const f = (x - p0) / (p1 - p0);
      return [0, 1, 2].map((k) => Math.round(c0[k] + (c1[k] - c0[k]) * f)) as [number, number, number];
    }
  }
  return STOPS[STOPS.length - 1][1];
}

export const MAGMA_CSS = `linear-gradient(to right, ${STOPS.map(
  ([p, c]) => `rgb(${c[0]} ${c[1]} ${c[2]}) ${p * 100}%`,
).join(", ")})`;

// Diverging ramp for signed evidence: blue = towards REAL, neutral grey = no effect,
// red = towards FAKE. Poles are the CVD-checked pair (#1a7fb0 / #e21f25 light,
// #2f8fc6 / #f2575c dark) used by the backend overlays.
const NEG: [number, number, number] = [26, 127, 176];
const MID: [number, number, number] = [214, 218, 226];
const POS: [number, number, number] = [226, 31, 37];

/** t in [-1, 1] -> rgb */
export function diverging(t: number): [number, number, number] {
  const x = Math.min(Math.max(t, -1), 1);
  const [a, b, f] = x < 0 ? [MID, NEG, -x] : [MID, POS, x];
  return [0, 1, 2].map((k) => Math.round(a[k] + (b[k] - a[k]) * f)) as [number, number, number];
}

export const DIVERGING_CSS = `linear-gradient(to right, rgb(${NEG.join(" ")}) 0%, rgb(${MID.join(" ")}) 50%, rgb(${POS.join(" ")}) 100%)`;
