import React from "react";
import { Composition } from "remotion";
import { defaultEspProps } from "./defaults";
import { EspBeforeAfter, EspPathsScene } from "./fullscreen";
import type { EspProps } from "./kit";
import { EspCloseOverlay, EspHookOverlay, EspSkillOverlay } from "./overlays";
import { EspGiftsPanel, EspPricingPanel, EspProblemPanel } from "./panels";

/** AI Espresso community intro: one composition per part. Duration comes from the props. */
const SCENES: [string, React.FC<EspProps>, keyof EspProps, number][] = [
  ["EspHookOverlay", EspHookOverlay, "p1", 1920],
  ["EspSkillOverlay", EspSkillOverlay, "p2", 1920],
  ["EspProblemPanel", EspProblemPanel, "p3", 1152],
  ["EspBeforeAfter", EspBeforeAfter, "p4", 1920],
  ["EspPricingPanel", EspPricingPanel, "p5", 1152],
  ["EspPathsScene", EspPathsScene, "p6", 1920],
  ["EspGiftsPanel", EspGiftsPanel, "p7", 1152],
  ["EspCloseOverlay", EspCloseOverlay, "p8", 1920],
];

export const EspressoCompositions: React.FC = () => (
  <>
    {SCENES.map(([id, component, key, width]) => (
      <Composition
        key={id}
        id={id}
        component={component}
        width={width}
        height={1080}
        fps={30}
        durationInFrames={300}
        defaultProps={defaultEspProps}
        calculateMetadata={({ props }) => ({ durationInFrames: Math.max(1, Math.round(props[key].dur * 30)) })}
      />
    ))}
  </>
);
