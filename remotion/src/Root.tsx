import { Composition } from "remotion";
import { MotionGraphicsScene } from "./MotionGraphicsScene";
import { EspressoCompositions } from "./espresso";
import { LogoSlam } from "./components/LogoSlam";
import { brand } from "./brand";

/**
 * Root composition for the video editing skill.
 *
 * Claude Code will add new compositions here for each edit.
 * Each composition defines a scene (intro card, feature callout,
 * pricing table, logo reveal, etc.) that gets rendered to a video
 * clip and composited into the final edit via FFmpeg.
 *
 * Workflow:
 * 1. Claude Code writes a new scene component in src/components/
 * 2. Registers it as a Composition here
 * 3. Renders it: npx remotion render src/index.ts SceneName out/scene.mp4
 * 4. FFmpeg composites the rendered clip into the timeline
 */

export const RemotionRoot: React.FC = () => {
  return (
    <>
      {/* Example: 1080x1920 vertical scene at 30fps, 3 seconds */}
      <Composition
        id="MotionGraphicsScene"
        component={MotionGraphicsScene}
        durationInFrames={90}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          title: "Your Title Here",
          subtitle: "Subtitle text",
          accentColor: brand.accent,
          backgroundColor: brand.background,
        }}
      />

      {/*
        Claude Code adds new compositions below this line.
        Each edit generates scene-specific compositions like:

        <Composition id="IntroCard" component={IntroCard} ... />
        <Composition id="FeatureCallout" component={FeatureCallout} ... />
        <Composition id="PricingTable" component={PricingTable} ... />
      */}

      {/* AI Espresso community intro (16:9, Skool): EspHookOverlay, EspSkillOverlay, EspProblemPanel,
          EspBeforeAfter, EspPricingPanel, EspPathsScene, EspGiftsPanel, EspCloseOverlay */}
      <EspressoCompositions />

      {/* Logo slam, 9:16, 3 seconds */}
      <Composition
        id="LogoSlam"
        component={LogoSlam}
        durationInFrames={90}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          accentWord: "AI",
          title: "ESPRESSO",
          tagline: "by LocalX",
          accentColor: brand.accent,
          backgroundColor: brand.background,
          cardColor: brand.cards,
          taglineFrame: 16,
        }}
      />
    </>
  );
};
