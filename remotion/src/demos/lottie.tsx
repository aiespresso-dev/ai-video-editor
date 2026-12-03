// Lottie tests. Own entry point, so Root.tsx stays untouched.
//   npx remotion render src/demos/lottie.tsx rocket <out.mp4>
//   npx remotion still src/demos/lottie.tsx sheet <out.png> --frame=50
import { Lottie } from "@remotion/lottie";
import React, { useMemo } from "react";
import { AbsoluteFill, Composition, registerRoot, useVideoConfig } from "remotion";
import { brand, rgba } from "../brand";
import { brandLottie, LottieName, lottieNames } from "../lottie";

/**
 * Plays the whole animation once over `frames` composition frames.
 * <Lottie> advances one animation frame per composition frame, hence the playbackRate.
 */
const Anim: React.FC<{ name: LottieName; frames: number; size: number }> = ({ name, frames, size }) => {
  const data = useMemo(() => brandLottie(name), [name]);
  const length = (data as unknown as { op: number }).op;
  return <Lottie animationData={data} playbackRate={length / frames} style={{ width: size, height: size }} />;
};

const backdrop: React.CSSProperties = {
  backgroundColor: brand.background,
  backgroundImage: `radial-gradient(circle at 50% 50%, ${rgba(brand.accent, 0.3)}, transparent 55%)`,
  justifyContent: "center",
  alignItems: "center",
};

const Rocket: React.FC = () => {
  const { durationInFrames } = useVideoConfig();
  return (
    <AbsoluteFill style={backdrop}>
      <Anim name="rocket-launch" frames={durationInFrames} size={1080} />
    </AbsoluteFill>
  );
};

const Sheet: React.FC = () => (
  <AbsoluteFill style={{ ...backdrop, flexDirection: "row", flexWrap: "wrap", alignContent: "center" }}>
    {lottieNames.map((n) => (
      <div key={n} style={{ width: 540, height: 620, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center" }}>
        <Anim name={n} frames={90} size={500} />
        <div style={{ color: brand.text, fontSize: 36, fontFamily: "sans-serif" }}>{n}</div>
      </div>
    ))}
  </AbsoluteFill>
);

registerRoot(() => (
  <>
    <Composition id="rocket" component={Rocket} durationInFrames={90} fps={30} width={1080} height={1920} />
    <Composition id="sheet" component={Sheet} durationInFrames={90} fps={30} width={1080} height={1920} />
  </>
));
