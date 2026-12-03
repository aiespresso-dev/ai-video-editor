import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { brand, rgba } from "./brand";

// A type alias, not an interface: <Composition> needs props assignable to Record<string, unknown>.
type SceneProps = {
  title: string;
  subtitle: string;
  accentColor: string;
  backgroundColor: string;
};

/**
 * Example motion graphics scene demonstrating Remotion capabilities.
 * Claude Code will create scene-specific components following this pattern.
 */
export const MotionGraphicsScene: React.FC<SceneProps> = ({
  title,
  subtitle,
  accentColor,
  backgroundColor,
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();

  // Spring animation for the title entrance
  const titleSpring = spring({
    frame,
    fps,
    config: { damping: 12, stiffness: 100 },
  });

  // Delayed spring for subtitle
  const subtitleSpring = spring({
    frame: frame - 10,
    fps,
    config: { damping: 15, stiffness: 80 },
  });

  // Accent bar width animation
  const barWidth = interpolate(
    spring({ frame: frame - 5, fps, config: { damping: 10 } }),
    [0, 1],
    [0, 200]
  );

  // Background glow pulse
  const glowOpacity = interpolate(
    frame,
    [0, 30, 60, 90],
    [0, 0.3, 0.2, 0.3],
    { extrapolateRight: "clamp" }
  );

  return (
    <AbsoluteFill
      style={{
        backgroundColor,
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        alignItems: "center",
        fontFamily: "'Inter', 'SF Pro Display', system-ui, sans-serif",
      }}
    >
      {/* Background glow */}
      <div
        style={{
          position: "absolute",
          width: 400,
          height: 400,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${rgba(accentColor, 64 / 255)} 0%, transparent 70%)`,
          opacity: glowOpacity,
          top: "30%",
          left: "50%",
          transform: "translate(-50%, -50%)",
        }}
      />

      {/* Title */}
      <div
        style={{
          transform: `translateY(${interpolate(titleSpring, [0, 1], [60, 0])}px)`,
          opacity: titleSpring,
          fontSize: 64,
          fontWeight: 800,
          color: brand.text,
          textAlign: "center",
          letterSpacing: "-0.02em",
          lineHeight: 1.1,
          padding: "0 60px",
        }}
      >
        {title}
      </div>

      {/* Accent bar */}
      <div
        style={{
          width: barWidth,
          height: 4,
          backgroundColor: accentColor,
          borderRadius: 2,
          marginTop: 24,
          marginBottom: 24,
        }}
      />

      {/* Subtitle */}
      <div
        style={{
          transform: `translateY(${interpolate(subtitleSpring, [0, 1], [40, 0])}px)`,
          opacity: Math.max(0, subtitleSpring),
          fontSize: 28,
          fontWeight: 400,
          color: rgba(brand.text, 153 / 255),
          textAlign: "center",
          padding: "0 80px",
        }}
      >
        {subtitle}
      </div>
    </AbsoluteFill>
  );
};
