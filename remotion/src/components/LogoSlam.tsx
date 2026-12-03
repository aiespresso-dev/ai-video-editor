import React from "react";
import {
  AbsoluteFill,
  Easing,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { brand, rgba, semantic } from "../brand";

export type LogoSlamProps = {
  title: string;
  accentWord: string;
  tagline: string;
  accentColor: string;
  backgroundColor: string;
  cardColor: string;
  /** Frame the tagline starts fading in. */
  taglineFrame: number;
};

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const FONT = "'Segoe UI Black', 'Segoe UI', sans-serif";

/** First frame at which the spring reaches its target: align the impact SFX here. */
export const LOGO_IMPACT_FRAME = 4;

/** Two-line logo that slams in with spring overshoot, then a tagline underneath. */
export const LogoSlam: React.FC<LogoSlamProps> = ({
  title,
  accentWord,
  tagline,
  accentColor,
  backgroundColor,
  cardColor,
  taglineFrame,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const slam = spring({ frame, fps, config: { damping: 11, stiffness: 220, mass: 0.8 } });
  // Starts oversized, overshoots below 1 and settles; a slow push keeps the hold alive.
  const push = interpolate(frame, [15, 90], [1, 1.04], clamp);
  const scale = interpolate(slam, [0, 1], [2.4, 1]) * push;
  const logoOpacity = interpolate(frame, [0, 3], [0, 1], clamp);
  const blur = interpolate(frame, [0, LOGO_IMPACT_FRAME], [18, 0], clamp);

  const since = frame - LOGO_IMPACT_FRAME;
  const shake = since >= 0 ? Math.sin(since * 2.4) * 22 * Math.exp(-since / 3) : 0;
  const flash = interpolate(since, [-1, 0, 8], [0, 0.55, 0], clamp);
  const ring = interpolate(since, [0, 18], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });
  const ringOpacity = since < 0 ? 0 : interpolate(since, [0, 18], [0.9, 0], clamp);

  const bar = spring({ frame: frame - 9, fps, config: { damping: 16, stiffness: 160 } });
  const tag = interpolate(frame, [taglineFrame, taglineFrame + 12], [0, 1], {
    ...clamp,
    easing: Easing.out(Easing.cubic),
  });

  return (
    <AbsoluteFill style={{ backgroundColor }}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 46%, ${cardColor} 0%, ${backgroundColor} 62%)`,
        }}
      />
      <AbsoluteFill
        style={{
          alignItems: "center",
          justifyContent: "center",
          transform: `translateY(${shake}px)`,
        }}
      >
        <div
          style={{
            position: "absolute",
            width: 300 + ring * 1500,
            height: 300 + ring * 1500,
            borderRadius: "50%",
            border: `${10 - ring * 8}px solid ${accentColor}`,
            opacity: ringOpacity,
          }}
        />
        <div
          style={{
            opacity: logoOpacity,
            transform: `scale(${scale})`,
            filter: `blur(${blur}px)`,
            textAlign: "center",
            fontFamily: FONT,
            fontWeight: 900,
            lineHeight: 0.98,
            color: brand.text,
            textShadow: `0 24px 60px ${rgba(semantic.black, 0.65)}`,
          }}
        >
          <div style={{ fontSize: 300, color: accentColor }}>{accentWord}</div>
          <div style={{ fontSize: 150, letterSpacing: 2, whiteSpace: "nowrap" }}>{title}</div>
        </div>
        <div
          style={{
            marginTop: 46,
            width: 520 * bar,
            height: 12,
            borderRadius: 6,
            backgroundColor: accentColor,
          }}
        />
        <div
          style={{
            marginTop: 44,
            opacity: tag,
            transform: `translateY(${(1 - tag) * 28}px)`,
            fontFamily: "'Segoe UI Semibold', 'Segoe UI', sans-serif",
            fontSize: 68,
            letterSpacing: 4,
            color: brand.text,
          }}
        >
          {tagline}
        </div>
      </AbsoluteFill>
      <AbsoluteFill style={{ backgroundColor: accentColor, opacity: flash }} />
    </AbsoluteFill>
  );
};
