// Local Lottie files, recoloured to the brand at render time. The downloaded JSON stays untouched;
// assets/lottie/colour-roles.json says which brand token replaces each original colour.
// Sources and licences: ../../references/motion-library.md
import type { LottieAnimationData } from "@remotion/lottie";
import clockTimer from "./assets/lottie/clock-timer.json";
import roles from "./assets/lottie/colour-roles.json";
import documentAnim from "./assets/lottie/document.json";
import folderOpening from "./assets/lottie/folder-opening.json";
import loadingGears from "./assets/lottie/loading-gears.json";
import rocketLaunch from "./assets/lottie/rocket-launch.json";
import successCheck from "./assets/lottie/success-check.json";
import { brand } from "./brand";

const files = {
  "clock-timer": clockTimer,
  document: documentAnim,
  "folder-opening": folderOpening,
  "loading-gears": loadingGears,
  "rocket-launch": rocketLaunch,
  "success-check": successCheck,
};

export type LottieName = keyof typeof files;
export const lottieNames = Object.keys(files) as LottieName[];

const toHex = (c: number[]) =>
  "#" + c.slice(0, 3).map((v) => Math.round(v * 255).toString(16).padStart(2, "0")).join("").toUpperCase();
const channels = (hex: string) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255);

// Files whose artwork is tiny on its canvas: shrink the canvas around it by this factor.
const ZOOM: Partial<Record<LottieName, number>> = { document: 4 };

/** Crops the canvas around the layers' first position. Only for flat files (no parented layers). */
const zoomIn = (data: any, factor: number) => {
  const positions = data.layers.map((layer: any) => layer.ks.p);
  const first = positions[0].a ? positions[0].k[0].s : positions[0].k;
  const [w, h] = [data.w / factor, data.h / factor];
  const [dx, dy] = [first[0] - w / 2, first[1] - h / 2];
  const move = (v?: number[]) => {
    if (v) {
      v[0] -= dx;
      v[1] -= dy;
    }
  };
  positions.forEach((p: any) => {
    if (p.a) p.k.forEach((key: any) => [key.s, key.e].forEach(move));
    else move(p.k);
  });
  data.w = w;
  data.h = h;
};

/** A fresh copy of the animation, zoomed if listed in ZOOM, with colours mapped to brand tokens. */
export const brandLottie = (name: LottieName): LottieAnimationData => {
  const data = JSON.parse(JSON.stringify(files[name]));
  const map = (roles as unknown as Record<string, Record<string, keyof typeof brand>>)[name];
  const walk = (o: any): void => {
    if (!o || typeof o !== "object") return;
    if ((o.ty === "fl" || o.ty === "st") && typeof o.c?.k?.[0] === "number") {
      const role = map[toHex(o.c.k)];
      if (role) channels(brand[role] as string).forEach((v, i) => (o.c.k[i] = v));
    }
    Object.values(o).forEach(walk);
  };
  walk(data);
  const factor = ZOOM[name];
  if (factor) zoomIn(data, factor);
  return data;
};
