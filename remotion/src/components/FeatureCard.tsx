import {
  AbsoluteFill,
  Img,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { brand } from "../brand";
import React from "react";

interface FeatureCardProps {
  title: string;
  description?: string;
  iconSrc?: string;
  accentColor?: string;
  delay?: number;
  position?: { x: number; y: number };
  width?: number;
}

/**
 * Animated feature/benefit card — slides up with spring,
 * accent bar draws in, text fades.
 */
export const FeatureCard: React.FC<FeatureCardProps> = ({
  title,
  description,
  iconSrc,
  accentColor = brand.accent,
  delay = 0,
  position = { x: 0, y: 0 },
  width = 400,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const cardSpring = spring({
    frame: frame - delay,
    fps,
    config: { damping: 12, stiffness: 100 },
  });

  const barSpring = spring({
    frame: frame - delay - 8,
    fps,
    config: { damping: 15, stiffness: 120 },
  });

  const textOpacity = interpolate(
    frame - delay,
    [8, 20],
    [0, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );

  return (
    <div
      style={{
        position: "absolute",
        left: position.x,
        top: position.y,
        width,
        transform: `translateY(${interpolate(cardSpring, [0, 1], [80, 0])}px)`,
        opacity: cardSpring,
      }}
    >
      {/* Card body */}
      <div
        style={{
          backgroundColor: brand.cards,
          borderRadius: 16,
          padding: 32,
          border: `1px solid ${brand.border}`,
          backdropFilter: "blur(20px)",
        }}
      >
        {/* Accent bar */}
        <div
          style={{
            width: interpolate(barSpring, [0, 1], [0, 60]),
            height: 3,
            backgroundColor: accentColor,
            borderRadius: 2,
            marginBottom: 20,
          }}
        />

        {/* Icon */}
        {iconSrc && (
          <div style={{ marginBottom: 16 }}>
            <Img
              src={iconSrc}
              style={{
                width: 48,
                height: 48,
                objectFit: "contain",
              }}
            />
          </div>
        )}

        {/* Title */}
        <div
          style={{
            fontSize: 28,
            fontWeight: 700,
            color: brand.text,
            opacity: textOpacity,
            lineHeight: 1.2,
            fontFamily: "'Inter', system-ui, sans-serif",
          }}
        >
          {title}
        </div>

        {/* Description */}
        {description && (
          <div
            style={{
              fontSize: 18,
              color: brand.muted,
              marginTop: 12,
              opacity: textOpacity,
              lineHeight: 1.5,
              fontFamily: "'Inter', system-ui, sans-serif",
            }}
          >
            {description}
          </div>
        )}
      </div>
    </div>
  );
};
