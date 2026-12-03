import { AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import React from "react";

interface SlideInProps {
  children: React.ReactNode;
  direction?: "left" | "right" | "up" | "down";
  delay?: number;
  damping?: number;
  stiffness?: number;
}

/**
 * Slides content in from any direction with a spring animation.
 * Usage: <SlideIn direction="left" delay={10}><YourContent /></SlideIn>
 */
export const SlideIn: React.FC<SlideInProps> = ({
  children,
  direction = "left",
  delay = 0,
  damping = 12,
  stiffness = 100,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const progress = spring({
    frame: frame - delay,
    fps,
    config: { damping, stiffness },
  });

  const offsets: Record<string, { x: number[]; y: number[] }> = {
    left: { x: [-300, 0], y: [0, 0] },
    right: { x: [300, 0], y: [0, 0] },
    up: { x: [0, 0], y: [-200, 0] },
    down: { x: [0, 0], y: [200, 0] },
  };

  const { x, y } = offsets[direction];
  const translateX = interpolate(progress, [0, 1], x);
  const translateY = interpolate(progress, [0, 1], y);

  return (
    <div
      style={{
        transform: `translate(${translateX}px, ${translateY}px)`,
        opacity: progress,
      }}
    >
      {children}
    </div>
  );
};
