import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import React from "react";

interface CounterProps {
  from: number;
  to: number;
  startFrame?: number;
  /** Number of decimal places */
  decimals?: number;
  prefix?: string;
  suffix?: string;
  style?: React.CSSProperties;
}

/**
 * Animated number counter with spring physics.
 * Usage: <Counter from={0} to={1250} prefix="$" suffix="+" />
 */
export const Counter: React.FC<CounterProps> = ({
  from,
  to,
  startFrame = 0,
  decimals = 0,
  prefix = "",
  suffix = "",
  style = {},
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const progress = spring({
    frame: frame - startFrame,
    fps,
    config: { damping: 20, stiffness: 60 },
  });

  const value = interpolate(progress, [0, 1], [from, to]);

  return (
    <span style={style}>
      {prefix}
      {value.toFixed(decimals)}
      {suffix}
    </span>
  );
};
