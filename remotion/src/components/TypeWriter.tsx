import { interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { brand } from "../brand";
import React from "react";

interface TypeWriterProps {
  text: string;
  startFrame?: number;
  /** Frames per character */
  speed?: number;
  style?: React.CSSProperties;
  cursorColor?: string;
}

/**
 * Typewriter text reveal with blinking cursor.
 * Good for code snippets, terminal text, feature descriptions.
 */
export const TypeWriter: React.FC<TypeWriterProps> = ({
  text,
  startFrame = 0,
  speed = 2,
  style = {},
  cursorColor = brand.accent,
}) => {
  const frame = useCurrentFrame();
  const elapsed = Math.max(0, frame - startFrame);

  const charsVisible = Math.min(
    Math.floor(elapsed / speed),
    text.length
  );
  const visibleText = text.slice(0, charsVisible);
  const isDone = charsVisible >= text.length;

  // Blinking cursor
  const cursorOpacity = isDone
    ? Math.round(frame / 15) % 2 === 0
      ? 1
      : 0
    : 1;

  return (
    <div style={{ display: "inline-flex", ...style }}>
      <span>{visibleText}</span>
      <span
        style={{
          display: "inline-block",
          width: 3,
          height: "1em",
          backgroundColor: cursorColor,
          marginLeft: 2,
          opacity: cursorOpacity,
          verticalAlign: "text-bottom",
        }}
      />
    </div>
  );
};
