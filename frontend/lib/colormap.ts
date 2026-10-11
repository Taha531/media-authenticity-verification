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
