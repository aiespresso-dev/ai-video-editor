/** Motion style gallery: short examples for choosing styles. Separate entry, not part of any video. */
import React from "react";
import { AbsoluteFill, Composition, interpolate, registerRoot, useCurrentFrame } from "remotion";
import { TransitionSeries, linearTiming } from "@remotion/transitions";
import { flip } from "@remotion/transitions/flip";
import { clockWipe } from "@remotion/transitions/clock-wipe";
import { iris } from "@remotion/transitions/iris";
import { AnimatedText, Behavior, Element3D, GradientTransition, MatrixRain, Particles, Scene3D, Spawner, StaggeredMotion, Step } from "remotion-bits";
import {
  CascadingText, CascadingTextDefaults, FloatingStack, FloatingStackDefaults, GrainientBg, GrainientBgDefaults,
  StatsGrid, StatsGridDefaults, TwoDropsBg, TwoDropsBgDefaults,
} from "@curvable/motion";
import PoppingText from "../components/clippkit/popping-text";
import GlitchText from "../components/clippkit/glitch-text";
import CardFlip from "../components/clippkit/card-flip";
import FloatingCard from "../components/clippkit/floating-card";
import { brand, darken, lighten, rgba } from "../brand";

const W = 1080, H = 1920, DUR = 90;
const font = "Inter, 'Segoe UI', sans-serif";
const shades = { primary: brand.accent, color1: brand.accent, color2: darken(brand.accent, 0.55), color3: brand.background };

const Frame: React.FC<{ n: string; title: string; lib: string; children: React.ReactNode }> = ({ n, title, lib, children }) => (
  <AbsoluteFill style={{ background: brand.background, fontFamily: font, color: brand.text, overflow: "hidden" }}>
    {children}
    <div style={{ position: "absolute", left: 40, right: 40, bottom: 60, padding: "20px 28px", borderRadius: 24, background: rgba(brand.background, 0.88), border: `2px solid ${brand.accent}` }}>
      <div style={{ fontSize: 46, fontWeight: 800 }}>{n}. {title}</div>
      <div style={{ fontSize: 30, color: brand.highlight, marginTop: 6 }}>{lib}</div>
    </div>
  </AbsoluteFill>
);
/** Fits a fixed-size library canvas (16:9 or square) into the vertical frame. */
const Fit: React.FC<{ w: number; h: number; cover?: boolean; children: React.ReactNode }> = ({ w, h, cover, children }) => {
  const k = cover ? Math.max(W / w, H / h) : W / w;
  return <div style={{ position: "absolute", width: w, height: h, left: (W - w) / 2, top: (H - h) / 2, transform: `scale(${k})` }}>{children}</div>;
};
const dot = (s: number, c: string) => <div style={{ width: s, height: s, borderRadius: s, background: c, boxShadow: `0 0 ${s * 2}px ${brand.accent}` }} />;

const ParticlesDemo = () => (
  <Frame n="1" title="Particle fountain + fireflies" lib="remotion-bits: Particles, Spawner, Behavior">
    <Particles>
      <Spawner rate={4} position={{ x: 540, y: 1500 }} area={{ width: 80, height: 10 }} velocity={{ x: 0, y: -30, varianceX: 14, varianceY: 8 }} lifespan={70}>
        {dot(18, brand.highlight)}{dot(10, brand.text)}
      </Spawner>
      <Spawner rate={1} burst={40} position={{ x: 540, y: 700 }} area={{ width: 1000, height: 1000 }} velocity={{ x: 0, y: 0, varianceX: 2, varianceY: 2 }} lifespan={90}>
        {dot(8, brand.highlight)}
      </Spawner>
      <Behavior gravity={{ y: 0.5 }} wiggle={{ magnitude: 1.5, frequency: 0.2 }} opacity={[1, 0]} />
    </Particles>
  </Frame>
);

const GradientDemo = () => {
  const g = (deg: number, a: string, b: string) => `linear-gradient(${deg}deg, ${a} 0%, ${b} 100%)`;
  return (
    <Frame n="2" title="Gradient transition (no hard cut)" lib="remotion-bits: GradientTransition">
      <GradientTransition gradient={[g(20, brand.background, brand.cards), g(140, brand.accent, brand.background), g(260, brand.highlight, brand.accent), g(380, brand.background, brand.cards)]} duration={DUR} easing="easeInOut" style={{ position: "absolute", inset: 0 }} />
      <AbsoluteFill style={{ alignItems: "center", justifyContent: "center", fontSize: 100, fontWeight: 900 }}>Scene A to B</AbsoluteFill>
    </Frame>
  );
};

const CardStackDemo = () => {
  const frame = useCurrentFrame();
  return (
    <Frame n="3" title="3D card stack, fanning out" lib="remotion-bits: StaggeredMotion + CSS 3D">
      <AbsoluteFill style={{ perspective: 1600, alignItems: "center", justifyContent: "center" }}>
        <div style={{ width: 440, height: 640, position: "relative", transformStyle: "preserve-3d", transform: `rotateY(${interpolate(frame, [0, DUR], [-28, 22])}deg) rotateX(10deg)` }}>
          <StaggeredMotion transition={{ y: [900, 0], frames: [0, 45], stagger: 5, easing: "spring" }} style={{ position: "absolute", inset: 0, transformStyle: "preserve-3d" }}>
            {[0, 1, 2, 3, 4].map((i) => (
              <div key={i} style={{ position: "absolute", inset: 0, transformStyle: "preserve-3d" }}>
                <div style={{ position: "absolute", inset: 0, borderRadius: 36, background: i === 4 ? brand.accent : brand.cards, border: `2px solid ${brand.highlight}`, boxShadow: `0 30px 80px ${brand.shadow}`, transform: `translate3d(${(i - 2) * 90}px, ${(i - 2) * -26}px, ${i * 70}px) rotateZ(${(i - 2) * 6}deg)`, fontSize: 140, fontWeight: 900, display: "flex", alignItems: "center", justifyContent: "center" }}>{i + 1}</div>
              </div>
            ))}
          </StaggeredMotion>
        </div>
      </AbsoluteFill>
    </Frame>
  );
};

const CameraDemo = () => (
  <Frame n="4" title="3D camera flying between cards" lib="remotion-bits: Scene3D, Step, Element3D">
    <Scene3D perspective={1400} stepDuration={30} transitionDuration={22} width={W} height={H}>
      <Step id="a" x={0} y={0} z={0} />
      <Step id="b" x={900} y={0} z={-500} rotateY={-35} />
      <Step id="c" x={0} y={1100} z={-200} rotateX={25} />
      {([["Plan", 0, 0, 0, 0, 0], ["Cut", 900, 0, -500, 0, -35], ["Publish", 0, 1100, -200, 25, 0]] as const).map(([t, x, y, z, rx, ry]) => (
        <Element3D key={t} x={x} y={y} z={z} rotateX={rx} rotateY={ry}>
          <div style={{ width: 640, height: 420, marginLeft: -320, marginTop: -210, borderRadius: 40, background: brand.cards, border: `3px solid ${brand.accent}`, boxShadow: `0 0 90px ${rgba(brand.accent, 0.5)}`, display: "flex", alignItems: "center", justifyContent: "center", fontSize: 110, fontWeight: 900, color: brand.text }}>{t}</div>
        </Element3D>
      ))}
    </Scene3D>
  </Frame>
);

const FloatingStackDemo = () => (
  <Frame n="5" title="Floating 3D slabs" lib="@curvable/motion: FloatingStack">
    <Fit w={1080} h={1080}>
      <FloatingStack {...FloatingStackDefaults} {...shades} glowTop={brand.highlight} glowSide={brand.accent} glowBottom={darken(brand.accent, 0.4)} cursorTop={brand.highlight} cursorBot={darken(brand.accent, 0.4)} />
    </Fit>
  </Frame>
);
const StatsDemo = () => (
  <Frame n="6" title="Hero number splits into four cards" lib="@curvable/motion: StatsGrid (demo data built in)">
    <Fit w={1080} h={1080}><StatsGrid {...StatsGridDefaults} {...shades} /></Fit>
  </Frame>
);
const GrainientDemo = () => (
  <Frame n="7" title="Living gradient background" lib="@curvable/motion: GrainientBg">
    <Fit w={1920} h={1080} cover><GrainientBg {...GrainientBgDefaults} {...shades} /></Fit>
  </Frame>
);
const DropsDemo = () => (
  <Frame n="8" title="Gliding light drops background" lib="@curvable/motion: TwoDropsBg">
    <TwoDropsBg {...TwoDropsBgDefaults} primary={brand.accent} lapPeriod={3} />
  </Frame>
);
const CascadeDemo = () => (
  <Frame n="9" title="Cascading words with camera zoom-out" lib="@curvable/motion: CascadingText (16:9 canvas)">
    <Fit w={1080} h={1080}><CascadingText {...CascadingTextDefaults} primary={brand.highlight} text="Footage goes in video comes out" padding={90} /></Fit>
  </Frame>
);
const PoppingDemo = () => (
  <Frame n="10" title="Letters popping in on springs" lib="Clippkit: PoppingText">
    <PoppingText text="IT EDITS" colors={[brand.text, brand.highlight]} fontSize="170px" delayPerChar={4} fontWeight="900" />
  </Frame>
);
const GlitchDemo = () => (
  <Frame n="11" title="RGB glitch title" lib="Clippkit: GlitchText">
    <GlitchText text="NO TEMPLATES" textColor={brand.text} glitchTextColor1={brand.accent} glitchTextColor2={brand.highlight} fontSize="112px" fontFamily={font} fontWeight="900" glitchStrength={18} glitchSpeed={3} />
  </Frame>
);
const DecodeDemo = () => (
  <Frame n="12" title="Scramble-to-text over digital rain" lib="remotion-bits: AnimatedText glitch, MatrixRain">
    <AbsoluteFill style={{ opacity: 0.35 }}><MatrixRain color={brand.accent} fontSize={30} /></AbsoluteFill>
    <AbsoluteFill style={{ alignItems: "center", justifyContent: "center" }}>
      <AnimatedText style={{ fontSize: 120, fontWeight: 900, color: brand.text }} transition={{ split: "character", splitStagger: 3, glitch: [1, 0], opacity: [0, 1], duration: 30 }}>DECODED</AnimatedText>
    </AbsoluteFill>
  </Frame>
);
const FlipDemo = () => (
  <Frame n="13" title="Card flip" lib="Clippkit: CardFlip">
    <AbsoluteFill style={{ perspective: 1600 }}>
      <CardFlip frontText="BEFORE" backText="AFTER" frontTextColor={brand.text} backTextColor={brand.text} frontBackgroundColor={brand.cards} backBackgroundColor={brand.accent} borderColor={brand.highlight} borderWidth="3px" width="620px" height="860px" borderRadius="48px" fontSize="110px" durationInFrames={70} boxShadow={`0 30px 90px ${brand.shadow}`} />
    </AbsoluteFill>
  </Frame>
);
const FloatDemo = () => (
  <Frame n="14" title="Floating card" lib="Clippkit: FloatingCard">
    <FloatingCard text="Your brand" textColor={brand.text} backgroundColor={brand.cards} borderColor={brand.accent} borderWidth="3px" width="700px" height="900px" borderRadius="56px" fontSize="90px" floatAmplitude={34} floatSpeed={12} boxShadow={`0 60px 120px ${brand.shadow}, 0 0 90px ${rgba(brand.accent, 0.5)}`} />
  </Frame>
);
const Panel: React.FC<{ c: string; t: string }> = ({ c, t }) => <AbsoluteFill style={{ background: c, alignItems: "center", justifyContent: "center", fontSize: 150, fontWeight: 900, color: brand.text, fontFamily: font }}>{t}</AbsoluteFill>;
const TransitionsDemo = () => (
  <Frame n="15" title="Flip, clock wipe, iris" lib="@remotion/transitions">
    <TransitionSeries>
      <TransitionSeries.Sequence durationInFrames={34}><Panel c={brand.cards} t="ONE" /></TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={flip()} timing={linearTiming({ durationInFrames: 15 })} />
      <TransitionSeries.Sequence durationInFrames={34}><Panel c={brand.accent} t="TWO" /></TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={clockWipe({ width: W, height: H })} timing={linearTiming({ durationInFrames: 15 })} />
      <TransitionSeries.Sequence durationInFrames={34}><Panel c={darken(brand.accent, 0.5)} t="THREE" /></TransitionSeries.Sequence>
      <TransitionSeries.Transition presentation={iris({ width: W, height: H })} timing={linearTiming({ durationInFrames: 15 })} />
      <TransitionSeries.Sequence durationInFrames={33}><Panel c={lighten(brand.cards, 0.1)} t="FOUR" /></TransitionSeries.Sequence>
    </TransitionSeries>
  </Frame>
);

const DEMOS: [string, React.FC][] = [
  ["particles", ParticlesDemo], ["gradient", GradientDemo], ["cardstack", CardStackDemo], ["camera3d", CameraDemo],
  ["floatingstack", FloatingStackDemo], ["statsgrid", StatsDemo], ["grainient", GrainientDemo], ["twodrops", DropsDemo],
  ["cascading", CascadeDemo], ["popping", PoppingDemo], ["glitch", GlitchDemo], ["decode", DecodeDemo],
  ["cardflip", FlipDemo], ["floatingcard", FloatDemo], ["transitions", TransitionsDemo],
];
const Root = () => (
  <>
    {DEMOS.map(([id, C]) => <Composition key={id} id={id} component={C} durationInFrames={DUR} fps={30} width={W} height={H} />)}
  </>
);
registerRoot(Root);
