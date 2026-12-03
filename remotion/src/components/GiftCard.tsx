import React from "react";
import {
  Img,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { brand, rgba, semantic } from "../brand";

interface GiftCardProps {
  /** 1-based gift number */
  index: number;
  name: string;
  description: string;
  /** File in the public dir: .mp4 plays, anything else is shown as a still with a slow push-in */
  media: string;
  startFrame: number;
  endFrame: number;
  width?: number;
  mediaHeight?: number;
  accentColor?: string;
  direction?: "right" | "up";
  headFont?: string;
  bodyFont?: string;
}

/**
 * Gift / product card: media on top, big number + name + one-line description below.
 * Slides in with a spring, the text staggers after the media, leaves just before endFrame.
 */
export const GiftCard: React.FC<GiftCardProps> = ({
  index,
  name,
  description,
  media,
  startFrame,
  endFrame,
  width = 992,
  mediaHeight = 558,
  accentColor = brand.accent,
  direction = "right",
  headFont = "'Segoe UI Black', 'Segoe UI', sans-serif",
  bodyFont = "'Segoe UI Semibold', 'Segoe UI', sans-serif",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  if (frame < startFrame || frame >= endFrame) return null;

  const cfg = { damping: 16, stiffness: 170, mass: 0.7 };
  const p = spring({ frame: frame - startFrame, fps, config: cfg });
  const pText = spring({ frame: frame - startFrame - 4, fps, config: cfg });
  const pDesc = spring({ frame: frame - startFrame - 8, fps, config: cfg });
  const exit = interpolate(frame, [endFrame - 5, endFrame], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const push = interpolate(frame - startFrame, [0, 90], [1, 1.06], {
    extrapolateRight: "clamp",
    easing: (t) => 1 - Math.pow(1 - t, 3),
  });
  const isVideo = media.toLowerCase().endsWith(".mp4");
  const off = direction === "right" ? `translateX(${200 * (1 - p)}px)` : `translateY(${160 * (1 - p)}px)`;

  return (
    <div style={{ width, opacity: exit, transform: `scale(${0.96 + 0.04 * exit})`, transformOrigin: "50% 30%" }}>
      <div
        style={{
          width,
          height: mediaHeight,
          borderRadius: 22,
          overflow: "hidden",
          boxSizing: "border-box",
          border: `5px solid ${accentColor}`,
          background: brand.cards,
          boxShadow: `0 18px 48px ${rgba(semantic.black, 0.55)}`,
          opacity: Math.min(1, Math.max(0, p) * 1.7),
          transform: off,
        }}
      >
        {isVideo ? (
          <Sequence from={startFrame} layout="none">
            <OffthreadVideo src={staticFile(media)} muted style={{ width: "100%", height: "100%", objectFit: "cover", display: "block" }} />
          </Sequence>
        ) : (
          <Img
            src={staticFile(media)}
            style={{
              width: "100%",
              height: "100%",
              objectFit: "cover",
              objectPosition: "left top",
              display: "block",
              transform: `scale(${push})`,
              transformOrigin: "20% 20%",
            }}
          />
        )}
      </div>

      <div style={{ display: "flex", alignItems: "center", gap: 28, marginTop: 30 }}>
        <div
          style={{
            fontFamily: headFont,
            fontSize: 56,
            lineHeight: 1,
            color: brand.text,
            background: accentColor,
            borderRadius: 18,
            padding: "14px 20px 18px",
            transform: `scale(${Math.max(0, pText)})`,
          }}
        >
          {String(index).padStart(2, "0")}
        </div>
        <div>
          <div
            style={{
              fontFamily: headFont,
              fontSize: 70,
              lineHeight: 1.05,
              color: brand.text,
              opacity: Math.min(1, Math.max(0, pText) * 1.7),
              transform: `translateX(${60 * (1 - pText)}px)`,
            }}
          >
            {name}
          </div>
          <div
            style={{
              fontFamily: bodyFont,
              fontSize: 36,
              color: brand.muted,
              marginTop: 6,
              opacity: Math.min(1, Math.max(0, pDesc) * 1.7),
              transform: `translateX(${60 * (1 - pDesc)}px)`,
            }}
          >
            {description}
          </div>
        </div>
      </div>
    </div>
  );
};
