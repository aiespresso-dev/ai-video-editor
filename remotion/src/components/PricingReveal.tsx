import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import { brand } from "../brand";

interface PricingRevealProps {
  /** e.g. "€5" */
  price: string;
  /** e.g. "a month" */
  per: string;
  /** Frame the price slams in */
  startFrame: number;
  /** Frame the price shrinks into a header (omit to keep it large) */
  shrinkFrame?: number;
  shrinkTo?: number;
  fontSize?: number;
  accentColor?: string;
  headFont?: string;
  bodyFont?: string;
}

/**
 * Hero price: slams in large, the unit slides in beside it, then the whole lockup
 * scales down toward its top-left corner to make room for the content below.
 */
export const PricingReveal: React.FC<PricingRevealProps> = ({
  price,
  per,
  startFrame,
  shrinkFrame,
  shrinkTo = 0.5,
  fontSize = 330,
  accentColor = brand.accent,
  headFont = "'Segoe UI Black', 'Segoe UI', sans-serif",
  bodyFont = "'Segoe UI Semibold', 'Segoe UI', sans-serif",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (frame < startFrame) return null;

  const slam = spring({ frame: frame - startFrame, fps, config: { damping: 22, stiffness: 240, mass: 0.7 } });
  const unit = spring({ frame: frame - startFrame - 6, fps, config: { damping: 16, stiffness: 170, mass: 0.7 } });
  const shrink =
    shrinkFrame === undefined
      ? 0
      : spring({ frame: frame - shrinkFrame, fps, config: { damping: 20, stiffness: 150, mass: 0.8 } });
  const scale = interpolate(slam, [0, 1], [1.4, 1]) * interpolate(shrink, [0, 1], [1, shrinkTo]);

  return (
    <div
      style={{
        display: "flex",
        alignItems: "baseline",
        gap: fontSize * 0.1,
        transform: `scale(${scale})`,
        transformOrigin: "left top",
        opacity: Math.min(1, slam * 1.8),
        whiteSpace: "nowrap",
      }}
    >
      <span style={{ fontFamily: headFont, fontSize, lineHeight: 0.95, color: accentColor }}>{price}</span>
      <span
        style={{
          fontFamily: bodyFont,
          fontSize: fontSize * 0.3,
          color: brand.text,
          opacity: Math.min(1, Math.max(0, unit) * 1.7),
          transform: `translateX(${50 * (1 - unit)}px)`,
          display: "inline-block",
        }}
      >
        {per}
      </span>
    </div>
  );
};
