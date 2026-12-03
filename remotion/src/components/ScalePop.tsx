import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";
import React from "react";

interface ScalePopProps {
  children: React.ReactNode;
  delay?: number;
  /** Scale range: starts at fromScale, pops to 1.0 */
  fromScale?: number;
}

/**
 * Pops content in with a scale + opacity spring.
 * Great for icons, badges, checkmarks, feature cards.
 */
export const ScalePop: React.FC<ScalePopProps> = ({
  children,
  delay = 0,
  fromScale = 0.3,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const progress = spring({
    frame: frame - delay,
    fps,
    config: { damping: 8, stiffness: 150, mass: 0.8 },
  });

  const scale = interpolate(progress, [0, 1], [fromScale, 1]);

  return (
    <div
      style={{
        transform: `scale(${scale})`,
        opacity: progress,
      }}
    >
      {children}
    </div>
  );
};
