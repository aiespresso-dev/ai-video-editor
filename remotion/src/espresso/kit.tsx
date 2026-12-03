import React from "react";
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { brand, rgba, semantic } from "../brand";

/** AI Espresso brand kit + timing primitives shared by the Esp* scenes. Colours come from brand.json (see ../brand.ts). */
export const C = {
  accent: brand.accent,
  bg: brand.background,
  surface: brand.cards,
  line: brand.border,
  white: brand.text,
  muted: brand.muted,
  red: semantic.negative,
};
export const HEAD = "'Segoe UI Black', 'Segoe UI', sans-serif";
export const BODY = "'Segoe UI Semibold', 'Segoe UI', sans-serif";
export const SHADOW = `0 16px 44px ${rgba(semantic.black, 0.5)}`;

export type Scene = { dur: number; t: Record<string, number> };
export type EspProps = Record<"p1" | "p2" | "p3" | "p4" | "p5" | "p6" | "p7" | "p8", Scene>;

/** Current time in seconds (scenes are timed in seconds, anchored to spoken words). */
export const useSec = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return frame / fps;
};

export const useSpringAt = (
  at: number,
  cfg: { damping?: number; stiffness?: number; mass?: number } = {}
) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  return spring({
    frame: frame - Math.round(at * fps),
    fps,
    config: { damping: 15, stiffness: 170, mass: 0.7, ...cfg },
  });
};

type Kind = "pop" | "slam" | "left" | "right" | "up" | "down" | "fade";

/**
 * Timed entrance: mounts at `at` seconds with a spring (pop / slam / slide), settles,
 * and leaves quickly just before `out`. `reserve` keeps its layout space before it enters.
 */
export const Enter: React.FC<{
  at: number;
  out?: number;
  kind?: Kind;
  dist?: number;
  reserve?: boolean;
  style?: React.CSSProperties;
  children: React.ReactNode;
}> = ({ at, out, kind = "pop", dist = 110, reserve, style, children }) => {
  const sec = useSec();
  const p = useSpringAt(at, kind === "slam" ? { damping: 22, stiffness: 240 } : {});
  if (out !== undefined && sec >= out) return null;
  if (sec < at) return reserve ? <div style={{ ...style, opacity: 0 }}>{children}</div> : null;
  const ex =
    out === undefined
      ? 1
      : interpolate(sec, [out - 0.16, out], [1, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.in(Easing.quad),
        });
  let tf = "";
  if (kind === "pop") tf = `scale(${interpolate(p, [0, 1], [0.6, 1])})`;
  if (kind === "slam") tf = `scale(${interpolate(p, [0, 1], [1.45, 1])})`;
  if (kind === "left") tf = `translateX(${-dist * (1 - p)}px)`;
  if (kind === "right") tf = `translateX(${dist * (1 - p)}px)`;
  if (kind === "up") tf = `translateY(${dist * (1 - p)}px)`;
  if (kind === "down") tf = `translateY(${-dist * (1 - p)}px)`;
  return (
    <div
      style={{
        ...style,
        opacity: Math.min(1, Math.max(0, p) * 1.7) * ex,
        transform: `${tf} scale(${0.95 + 0.05 * ex})`,
      }}
    >
      {children}
    </div>
  );
};

/** Dark backing plate so text stays readable over the avatar footage. */
export const Plate: React.FC<{
  accent?: boolean;
  style?: React.CSSProperties;
  children: React.ReactNode;
}> = ({ accent, style, children }) => (
  <div
    style={{
      background: rgba(C.bg, 0.93),
      borderRadius: 22,
      padding: "22px 32px 26px",
      boxShadow: SHADOW,
      borderLeft: accent ? `10px solid ${C.accent}` : undefined,
      color: C.white,
      fontFamily: HEAD,
      ...style,
    }}
  >
    {children}
  </div>
);

export const Check: React.FC<{ size?: number; at?: number }> = ({ size = 48, at }) => {
  const p = useSpringAt((at ?? -10) + 0.12, { damping: 11, stiffness: 220 });
  return (
    <div
      style={{
        width: size,
        height: size,
        borderRadius: size / 2,
        background: C.accent,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        flexShrink: 0,
        transform: `scale(${at === undefined ? 1 : p})`,
      }}
    >
      <svg viewBox="0 0 24 24" width={size * 0.62} height={size * 0.62}>
        <path d="M5 13l4 4L19 7" stroke={C.white} strokeWidth={3.6} fill="none" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    </div>
  );
};

export const Cross: React.FC<{ size?: number }> = ({ size = 48 }) => (
  <div
    style={{
      width: size,
      height: size,
      borderRadius: size / 2,
      background: C.red,
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      flexShrink: 0,
    }}
  >
    <svg viewBox="0 0 24 24" width={size * 0.56} height={size * 0.56}>
      <path d="M5 5l14 14M19 5L5 19" stroke={C.white} strokeWidth={4} fill="none" strokeLinecap="round" />
    </svg>
  </div>
);

/** Icon + text pill on a dark plate (used over footage). */
export const Pill: React.FC<{
  icon?: "check" | "cross";
  size?: number;
  at?: number;
  children: React.ReactNode;
}> = ({ icon, size = 46, at, children }) => (
  <Plate style={{ borderRadius: 999, padding: `${size * 0.36}px ${size * 0.7}px ${size * 0.42}px ${size * 0.5}px` }}>
    <div style={{ display: "flex", alignItems: "center", gap: size * 0.4, fontSize: size, lineHeight: 1.1, whiteSpace: "nowrap" }}>
      {icon === "check" && <Check size={size * 1.05} at={at} />}
      {icon === "cross" && <Cross size={size * 1.05} />}
      {children}
    </div>
  </Plate>
);

/** Screenshot / clip in a clean rounded frame. */
export const Frame: React.FC<{
  width: number;
  height: number;
  accent?: boolean;
  children: React.ReactNode;
}> = ({ width, height, accent, children }) => (
  <div
    style={{
      width,
      height,
      borderRadius: 20,
      overflow: "hidden",
      boxShadow: SHADOW,
      border: `${accent ? 5 : 2}px solid ${accent ? C.accent : C.line}`,
      background: C.surface,
      boxSizing: "border-box",
    }}
  >
    {children}
  </div>
);

/** Still image that keeps easing slowly toward the viewer and then rests. */
export const PushImg: React.FC<{ src: string; at: number; to?: number; origin?: string }> = ({
  src,
  at,
  to = 1.05,
  origin = "50% 40%",
}) => {
  const sec = useSec();
  const s = interpolate(sec, [at, at + 2.5], [1, to], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.out(Easing.cubic),
  });
  return (
    <Img
      src={staticFile(src)}
      style={{ width: "100%", height: "100%", objectFit: "cover", transform: `scale(${s})`, transformOrigin: origin, display: "block" }}
    />
  );
};

/** Navy background with one soft accent light source. */
export const Backdrop: React.FC<{ glow?: string }> = ({ glow = "85% 0%" }) => (
  <AbsoluteFill
    style={{
      backgroundColor: C.bg,
      backgroundImage: `radial-gradient(900px 700px at ${glow}, ${rgba(C.accent, 0.13)}, ${rgba(C.accent, 0)} 70%)`,
    }}
  />
);

/** Small section label (short, so uppercase is fine). */
export const Label: React.FC<{ children: React.ReactNode; color?: string }> = ({ children, color = C.accent }) => (
  <div style={{ fontFamily: HEAD, fontSize: 34, letterSpacing: "0.08em", textTransform: "uppercase", color }}>{children}</div>
);

export const Accent: React.FC<{ children: React.ReactNode }> = ({ children }) => (
  <span style={{ color: C.accent }}>{children}</span>
);

/** Bar that draws itself from the left (underline / strike-through). */
export const DrawBar: React.FC<{
  at: number;
  color?: string;
  height?: number;
  style?: React.CSSProperties;
}> = ({ at, color = C.accent, height = 10, style }) => {
  const p = useSpringAt(at, { damping: 22, stiffness: 200 });
  return (
    <div
      style={{
        height,
        borderRadius: height / 2,
        background: color,
        width: `${Math.min(1, Math.max(0, p)) * 100}%`,
        ...style,
      }}
    />
  );
};
