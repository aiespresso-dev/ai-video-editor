// brand.json is optional at build time: a static import would break a fresh clone that has none yet.
// require.context is resolved by webpack and matches nothing when the file is missing.
declare const require: {
  context(dir: string, deep: boolean, filter: RegExp): { keys(): string[]; (key: string): unknown };
};
const brandFiles = require.context("../..", false, /^\.\/brand\.json$/);

/** Same colours as brand.json.example, used until brand.json is created. */
const fallback = { colors: { background: "#0D0F1A", cards: "#1A1D2E", accent: "#6366F1", text: "#FFFFFF" } };

const brandJson: unknown = brandFiles.keys().length ? brandFiles(brandFiles.keys()[0]) : fallback;

/**
 * Single source of truth for colour in every Remotion scene.
 *
 * The four base colours come from video-editing-skill/brand.json (`colors.background`, `colors.cards`,
 * `colors.accent`, `colors.text`). Nothing else in src/ may contain a colour literal: components read
 * `brand.*`, derive shades with `mix` / `lighten` / `darken` / `rgba`, or use the `semantic` block.
 *
 * Derived tokens (pure functions of the base colours; scripts/brand.py must keep the same formulas):
 *
 *   mix(a, b, t)   = per channel  round(a + (b - a) * t),  t in [0, 1]  (t = 0 -> a, t = 1 -> b)
 *   lighten(c, t)  = mix(c, #FFFFFF, t)
 *   darken(c, t)   = mix(c, #000000, t)
 *
 *   border    = mix(cards, text, 0.075)       hairlines / card edges        (today #2B2E3E, was #2A2E45)
 *   muted     = mix(background, text, 0.64)   secondary text               (today #A8A9AD, was #A3A9B5)
 *   highlight = lighten(accent, 0.45)         glowing accent type on dark  (today #A9ABF7, was #A9ABFF)
 *   shadow    = darken(background, 0.6)       vignettes / deep shade       (today #05060A, was rgba(4,5,12))
 *
 * Channels are rounded half-up (Math.round) after mixing; hex output is upper-case #RRGGBB.
 */

export type Hex = string;
type RGB = [number, number, number];

const parse = (hex: Hex): RGB => {
  const m = /^#?([0-9a-f]{3}|[0-9a-f]{6})$/i.exec(hex.trim());
  if (!m) throw new Error(`brand: not a #RGB / #RRGGBB colour: "${hex}"`);
  const h = m[1].length === 3 ? m[1].replace(/./g, (c) => c + c) : m[1];
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16)) as RGB;
};

const toHex = (c: RGB): Hex =>
  "#" + c.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0")).join("").toUpperCase();

/** Linear blend of two colours, `t` = 0 gives `a`, 1 gives `b`. */
export const mix = (a: Hex, b: Hex, t: number): Hex => {
  const A = parse(a);
  const B = parse(b);
  return toHex([0, 1, 2].map((i) => A[i] + (B[i] - A[i]) * t) as RGB);
};

/** CSS rgba() string for a hex colour at the given alpha. */
export const rgba = (hex: Hex, alpha: number): string => {
  const [r, g, b] = parse(hex);
  return `rgba(${r},${g},${b},${alpha})`;
};

export const lighten = (hex: Hex, t: number): Hex => mix(hex, "#FFFFFF", t);
export const darken = (hex: Hex, t: number): Hex => mix(hex, "#000000", t);

const base = (key: "background" | "cards" | "accent" | "text"): Hex => {
  const v = (brandJson as { colors?: Record<string, string> }).colors?.[key];
  if (!v) throw new Error(`brand.json is missing colors.${key}`);
  return toHex(parse(v));
};

const background = base("background");
const cards = base("cards");
const accent = base("accent");
const text = base("text");

export const brand = {
  background,
  cards,
  accent,
  text,
  border: mix(cards, text, 0.075),
  muted: mix(background, text, 0.64),
  highlight: lighten(accent, 0.45),
  shadow: darken(background, 0.6),
} as const;

/**
 * Functional colours that deliberately do NOT follow the brand (they mean the same thing in every brand).
 * Keep every non-brand colour here, nowhere else.
 */
export const semantic = {
  /** Crossed-out / wrong / negative marks (strike bars, "not", cross badges). */
  negative: "#E5484D",
  /** Pure black: phone bezels' screen + notch, video letterbox, drop shadows, alpha masks. */
  black: "#000000",
  /** Specular light: glass top-edge highlights, button rims and sheen sweeps. */
  light: "#FFFFFF",
  /** Plate behind the full-colour logo artwork (the logo file is designed for a white ground). */
  logoPlate: "#FFFFFF",
  /** Stand-in colours for "another brand" when a scene shows the palette being swapped (never used as our own). */
  demoGreen: "#22C55E",
  demoOrange: "#F97316",
} as const;
