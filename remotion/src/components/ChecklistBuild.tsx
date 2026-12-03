import {
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { brand, mix, rgba } from "../brand";
import React from "react";

interface ChecklistItem {
  text: string;
  /** Optional secondary text, right-aligned in the row */
  sub?: string;
  checked?: boolean;
}

interface ChecklistBuildProps {
  items: ChecklistItem[];
  title?: string;
  accentColor?: string;
  startFrame?: number;
  /** Frames between each item appearing */
  stagger?: number;
  /** Exact frame for each item (overrides startFrame + stagger) — use to hit spoken words */
  itemFrames?: number[];
  /** Item text size in px (default 24) */
  fontSize?: number;
  /** Render each item as a filled row card */
  card?: boolean;
  cardColor?: string;
  fontFamily?: string;
  gap?: number;
  padding?: number;
}

/**
 * Animated checklist that builds item by item.
 * Each item slides in and the checkmark pops.
 */
export const ChecklistBuild: React.FC<ChecklistBuildProps> = ({
  items,
  title,
  accentColor = brand.accent,
  startFrame = 0,
  stagger = 12,
  itemFrames,
  fontSize = 24,
  card = false,
  cardColor = brand.cards,
  fontFamily = "'Inter', system-ui, sans-serif",
  gap = 16,
  padding = 40,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const box = Math.round(fontSize * 1.33);

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        gap,
        padding,
        fontFamily,
      }}
    >
      {title && (
        <div
          style={{
            fontSize: Math.round(fontSize * 1.5),
            fontWeight: 700,
            color: brand.text,
            marginBottom: 16,
            opacity: spring({
              frame: frame - startFrame,
              fps,
              config: { damping: 15 },
            }),
          }}
        >
          {title}
        </div>
      )}

      {items.map((item, i) => {
        const itemDelay = itemFrames?.[i] ?? startFrame + i * stagger;
        const itemProgress = spring({
          frame: frame - itemDelay,
          fps,
          config: { damping: 14, stiffness: 140, mass: 0.7 },
        });

        const checkProgress = spring({
          frame: frame - itemDelay - 5,
          fps,
          config: { damping: 9, stiffness: 220 },
        });
        const on = item.checked !== false;

        return (
          <div
            key={i}
            style={{
              display: "flex",
              alignItems: "center",
              gap: Math.round(fontSize * 0.6),
              transform: `translateX(${interpolate(itemProgress, [0, 1], [card ? 140 : -100, 0])}px)`,
              opacity: Math.min(1, Math.max(0, itemProgress) * 1.6),
              ...(card
                ? {
                    backgroundColor: cardColor,
                    borderRadius: Math.round(fontSize * 0.42),
                    padding: `${Math.round(fontSize * 0.5)}px ${Math.round(fontSize * 0.65)}px`,
                  }
                : {}),
            }}
          >
            {/* Checkbox */}
            <div
              style={{
                width: box,
                height: box,
                borderRadius: card ? box / 2 : 8,
                border: card ? undefined : `2px solid ${on ? accentColor : brand.border}`,
                backgroundColor: on ? (card ? accentColor : rgba(accentColor, 32 / 255)) : "transparent",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                flexShrink: 0,
                transform: card ? `scale(${checkProgress})` : undefined,
              }}
            >
              {on && (
                <svg
                  viewBox="0 0 24 24"
                  width={box * 0.62}
                  height={box * 0.62}
                  style={{
                    transform: `scale(${checkProgress})`,
                    opacity: Math.min(1, checkProgress),
                  }}
                >
                  <path
                    d="M5 13l4 4L19 7"
                    stroke={card ? brand.text : accentColor}
                    strokeWidth={card ? 3.6 : 3}
                    fill="none"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              )}
            </div>

            {/* Text */}
            <span
              style={{
                fontSize,
                color: card ? brand.text : mix(brand.text, brand.background, 0.13),
                fontWeight: card ? 900 : 500,
                lineHeight: 1.1,
                whiteSpace: "nowrap",
              }}
            >
              {item.text}
            </span>
            {item.sub && (
              <span
                style={{
                  marginLeft: "auto",
                  fontSize: Math.round(fontSize * 0.62),
                  color: brand.muted,
                  fontWeight: 600,
                  whiteSpace: "nowrap",
                }}
              >
                {item.sub}
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
};
