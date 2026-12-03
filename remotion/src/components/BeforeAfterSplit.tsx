import React from "react";
import {
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { brand, rgba, semantic } from "../brand";

interface BeforeAfterSplitProps {
  /** Files in the public dir */
  before: string;
  after: string;
  /** Frame the "before" clip enters / the "after" clip enters / the pair leaves */
  startFrame: number;
  afterFrame: number;
  endFrame: number;
  /** Size of each clip card */
  clipWidth?: number;
  clipHeight?: number;
  gap?: number;
  accentColor?: string;
  fontFamily?: string;
}

/**
 * Side-by-side before / after video pair. The "before" card slides in first,
 * then the arrow pops and the "after" card (accent border) slides in from the right.
 */
export const BeforeAfterSplit: React.FC<BeforeAfterSplitProps> = ({
  before,
  after,
  startFrame,
  afterFrame,
  endFrame,
  clipWidth = 470,
  clipHeight = 836,
  gap = 90,
  accentColor = brand.accent,
  fontFamily = "'Segoe UI Black', 'Segoe UI', sans-serif",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (frame < startFrame || frame >= endFrame) return null;

  const cfg = { damping: 16, stiffness: 170, mass: 0.7 };
  const a = spring({ frame: frame - startFrame, fps, config: cfg });
  const b = spring({ frame: frame - afterFrame, fps, config: cfg });
  const arrow = spring({ frame: frame - afterFrame + 3, fps, config: { damping: 10, stiffness: 220 } });
  const exit = interpolate(frame, [endFrame - 5, endFrame], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const card = (src: string, label: string, isAfter: boolean, p: number, from: number) => (
    <div
      style={{
        position: "relative",
        width: clipWidth,
        height: clipHeight,
        borderRadius: 22,
        overflow: "hidden",
        boxSizing: "border-box",
        border: `${isAfter ? 6 : 2}px solid ${isAfter ? accentColor : brand.border}`,
        background: brand.cards,
        boxShadow: `0 16px 44px ${rgba(semantic.black, 0.5)}`,
        opacity: Math.min(1, Math.max(0, p) * 1.7),
        transform: `translateX(${(isAfter ? 160 : -120) * (1 - p)}px) scale(${interpolate(p, [0, 1], [0.92, 1])})`,
      }}
    >
      {frame >= from && (
        <Sequence from={from} layout="none">
          <OffthreadVideo
            src={staticFile(src)}
            muted
            style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }}
          />
        </Sequence>
      )}
      <div
        style={{
          position: "absolute",
          left: 18,
          top: 18,
          padding: "8px 20px 10px",
          borderRadius: 999,
          fontFamily,
          fontSize: 30,
          letterSpacing: "0.06em",
          background: isAfter ? accentColor : rgba(brand.background, 0.9),
          color: brand.text,
        }}
      >
        {label}
      </div>
    </div>
  );

  return (
    <div style={{ display: "flex", alignItems: "center", gap, opacity: exit, position: "relative" }}>
      {card(before, "BEFORE", false, a, startFrame)}
      {card(after, "AFTER", true, b, afterFrame)}
      <div
        style={{
          position: "absolute",
          left: clipWidth + gap / 2 - 52,
          top: clipHeight / 2 - 52,
          width: 104,
          height: 104,
          borderRadius: 52,
          background: accentColor,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          boxShadow: `0 10px 30px ${rgba(semantic.black, 0.55)}`,
          transform: `scale(${Math.max(0, arrow)})`,
        }}
      >
        <svg viewBox="0 0 24 24" width={60} height={60}>
          <path d="M4 12h15M13 6l6 6-6 6" stroke={brand.text} strokeWidth={3.4} fill="none" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
    </div>
  );
};
