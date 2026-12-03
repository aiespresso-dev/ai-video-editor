import React from "react";
import { AbsoluteFill, useVideoConfig } from "remotion";
import { ChecklistBuild } from "../components/ChecklistBuild";
import { Counter } from "../components/Counter";
import { GiftCard } from "../components/GiftCard";
import { PricingReveal } from "../components/PricingReveal";
import { TypeWriter } from "../components/TypeWriter";
import { Backdrop, BODY, C, Check, DrawBar, Enter, EspProps, Frame, Accent, HEAD, Label, PushImg, useSec } from "./kit";

/**
 * Right-hand 60 % panels (1152x1080) for the split layouts: the avatar keeps the left 40 %.
 * Text is left-aligned on an 80 px margin; captions sit under the avatar, so the panel
 * can use its full height.
 */
const M = 80;
const INNER = 1152 - 2 * M;
const abs = (s: React.CSSProperties): React.CSSProperties => ({ position: "absolute", ...s });

/** Part 3 — "courses charge 200 euros and leave you with theory … you get access to our software". */
export const EspProblemPanel: React.FC<EspProps> = ({ p3 }) => {
  const t = p3.t;
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ fontFamily: HEAD, color: C.white }}>
      <Backdrop />

      {/* A: the 200 euro problem */}
      <Enter at={0.2} out={t.nothow} kind="left" style={abs({ left: M, top: 120 })}>
        <div style={{ fontFamily: BODY, fontSize: 48, color: C.muted }}>Most AI video courses charge</div>
      </Enter>
      <Enter at={t.n200} out={t.nothow} kind="slam" style={abs({ left: M - 8, top: 190 })}>
        <div style={{ position: "relative", display: "inline-block", fontSize: 330, lineHeight: 1.1 }}>
          <Counter from={0} to={200} startFrame={Math.round(t.n200 * fps)} prefix="€" />
          <div style={abs({ left: "-3%", top: "47%", width: "106%", transform: "rotate(-7deg)" })}>
            <DrawBar at={t.leave} color={C.red} height={26} />
          </div>
        </div>
      </Enter>
      <Enter at={t.theory - 0.35} out={t.nothow} kind="up" dist={50} style={abs({ left: M, top: 640 })}>
        <div style={{ fontFamily: BODY, fontSize: 56, color: C.muted }}>…and leave you with</div>
        <Enter at={t.theory} kind="left" dist={60} reserve>
          <div style={{ fontSize: 150, lineHeight: 1.05 }}>theory.</div>
        </Enter>
      </Enter>

      {/* B: the turn */}
      {["That's not", "how we do", "things here."].map((line, i) => (
        <Enter key={line} at={t.nothow + i * 0.13} out={t.inside} kind="up" dist={70} style={abs({ left: M, top: 250 + i * 170 })}>
          <div style={{ fontSize: 150, lineHeight: 1 }}>{i === 0 ? <>That's <span style={{ color: C.red }}>not</span></> : line}</div>
        </Enter>
      ))}

      {/* C: the software */}
      <Enter at={t.inside} out={t.remake} kind="left" style={abs({ left: M, top: 80 })}>
        <Label>Inside AI Espresso</Label>
        <div style={{ fontSize: 66, lineHeight: 1.1, marginTop: 14 }}>
          You get access to{" "}
          <Enter at={t.software} kind="pop" reserve style={{ display: "inline-block" }}>
            <Accent>our software</Accent>
          </Enter>
        </div>
      </Enter>
      <Enter at={t.inside + 0.18} out={t.remake} kind="up" dist={160} style={abs({ left: M, top: 330 })}>
        <Frame width={INNER} height={591}>
          <PushImg src="shot_home.png" at={t.inside + 0.18} to={1.07} origin="18% 45%" />
        </Frame>
      </Enter>

      {/* D: remake a video */}
      <Enter at={t.remake} kind="fade" style={abs({ left: M, top: 80 })}>
        <Label>Use</Label>
        <TypeWriter
          text="Remake a video"
          startFrame={Math.round((t.remake + 0.15) * fps)}
          speed={1}
          style={{ fontFamily: HEAD, fontSize: 96, lineHeight: 1.15, color: C.white, marginTop: 6 }}
        />
      </Enter>
      <Enter at={t.remake + 0.1} kind="pop" style={abs({ left: M, top: 290 })}>
        <Frame width={INNER} height={443} accent>
          <PushImg src="shot_remake.png" at={t.remake + 0.1} to={1.04} origin="0% 50%" />
        </Frame>
      </Enter>
      <Enter at={t.replicate} kind="left" style={abs({ left: M, top: 780 })}>
        <div style={{ display: "flex", alignItems: "center", gap: 22, fontSize: 50 }}>
          <Check size={58} at={t.replicate} />
          Replicate a viral video that works
        </div>
      </Enter>
      <Enter at={t.justadd} kind="slam" style={abs({ left: M, top: 890 })}>
        <div style={{ display: "inline-block", fontSize: 58, color: C.white, background: C.accent, borderRadius: 20, padding: "16px 34px 22px" }}>
          Just add your avatar
        </div>
      </Enter>
    </AbsoluteFill>
  );
};

/** Part 5 — "everything for €5 a month": price reveal + checklist built on the spoken items. */
export const EspPricingPanel: React.FC<EspProps> = ({ p5 }) => {
  const t = p5.t;
  const { fps } = useVideoConfig();
  const f = (s: number) => Math.round(s * fps);
  return (
    <AbsoluteFill style={{ fontFamily: HEAD, color: C.white }}>
      <Backdrop glow="15% 0%" />
      <Enter at={0.2} kind="left" style={abs({ left: M, top: 64 })}>
        <div style={{ fontFamily: BODY, fontSize: 44, color: C.muted }}>
          AI Espresso gives you <span style={{ color: C.white }}>everything</span> for
        </div>
      </Enter>
      <div style={abs({ left: M - 6, top: 130 })}>
        <PricingReveal price="€5" per="a month" startFrame={f(t.e5)} shrinkFrame={f(t.k18 - 0.3)} shrinkTo={0.52} fontSize={330} />
      </div>

      <div style={abs({ left: M, top: 330, width: INNER })}>
        <ChecklistBuild
          card
          padding={0}
          gap={12}
          fontSize={46}
          fontFamily={HEAD}
          itemFrames={[t.k18, t.setup, t.hooks, t.ebooks, t.paths].map(f)}
          items={[
            { text: "18 production-tested prompts" },
            { text: "Channel setup", sub: "TikTok · Reels · Shorts" },
            { text: "10 hook formulas" },
            { text: "3 ebooks" },
            { text: "6 monetization paths" },
          ]}
        />
      </div>

      <div style={abs({ left: M, top: 950, width: INNER, display: "flex", alignItems: "center", gap: 18, fontSize: 40 })}>
        <Enter at={t.selling} kind="up" dist={50} reserve>
          <div style={{ background: C.surface, borderRadius: 18, padding: "18px 26px 22px", borderBottom: `6px solid ${C.accent}`, whiteSpace: "nowrap" }}>
            Selling videos{" "}
            <Enter at={t.e500} kind="pop" reserve style={{ display: "inline-block" }}>
              <Accent>€500 each</Accent>
            </Enter>
          </div>
        </Enter>
        <Enter at={t.building - 0.15} kind="fade" reserve>
          <svg viewBox="0 0 24 24" width={54} height={54}>
            <path d="M3 12h16M13 6l6 6-6 6" stroke={C.accent} strokeWidth={3} fill="none" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </Enter>
        <Enter at={t.building} kind="up" dist={50} reserve>
          <div style={{ background: C.surface, borderRadius: 18, padding: "18px 26px 22px", borderBottom: `6px solid ${C.accent}`, whiteSpace: "nowrap" }}>
            Your own channel
          </div>
        </Enter>
      </div>
    </AbsoluteFill>
  );
};

const GIFTS = [
  { name: "LX Comment", desc: "Plugin for social media commenting & DMs", media: "lxcomment_demo.mp4", key: "g1" },
  { name: "Video Downloader", desc: "Download videos from online", media: "gift_downloader.png", key: "g2" },
  { name: "Transcriber", desc: "Audio to text via the OpenAI API", media: "gift_transcriber.png", key: "g3" },
  { name: "LX Lite", desc: "Generate videos with Grok + faceless content", media: "gift_lxlite.png", key: "g4" },
];

/** Part 7 — gifts for the first 100 members: one animated card per tool. */
export const EspGiftsPanel: React.FC<EspProps> = ({ p7 }) => {
  const t = p7.t;
  const sec = useSec();
  const { fps } = useVideoConfig();
  const f = (s: number) => Math.round(s * fps);
  const starts = GIFTS.map((g) => t[g.key]);
  return (
    <AbsoluteFill style={{ fontFamily: HEAD, color: C.white }}>
      <Backdrop glow="90% 100%" />

      <div style={abs({ left: M, top: 56, display: "flex", alignItems: "center", gap: 26 })}>
        <Enter at={0.12} kind="slam">
          <div style={{ fontSize: 58, color: C.white, background: C.accent, borderRadius: 18, padding: "12px 28px 18px", whiteSpace: "nowrap" }}>
            First 100 members
          </div>
        </Enter>
        <Enter at={t.four - 0.3} kind="left" dist={50}>
          <div style={{ fontFamily: BODY, fontSize: 44, whiteSpace: "nowrap" }}>get 4 exclusive tools</div>
        </Enter>
      </div>

      {/* Progress: which gift we're on */}
      <div style={abs({ left: M, top: 178, display: "flex", gap: 14 })}>
        {GIFTS.map((g, i) => {
          const done = sec >= (starts[i + 1] ?? t.once);
          return (
            <Enter key={g.name} at={starts[i]} kind="up" dist={30} reserve>
              <div
                style={{
                  fontFamily: BODY,
                  fontSize: 30,
                  padding: "8px 20px 11px",
                  borderRadius: 999,
                  whiteSpace: "nowrap",
                  color: done ? C.muted : C.white,
                  background: done ? C.surface : C.accent,
                }}
              >
                {done ? "✓ " : ""}
                {g.name}
              </div>
            </Enter>
          );
        })}
      </div>

      <div style={abs({ left: M, top: 262 })}>
        {GIFTS.map((g, i) => (
          <div key={g.name} style={abs({ left: 0, top: 0 })}>
            <GiftCard
              index={i + 1}
              name={g.name}
              description={g.desc}
              media={g.media}
              startFrame={f(starts[i])}
              endFrame={f(starts[i + 1] ?? t.once)}
              direction={i % 2 === 0 ? "right" : "up"}
              width={INNER}
              mediaHeight={540}
            />
          </div>
        ))}
      </div>

      <Enter at={t.once} kind="up" dist={70} style={abs({ left: M, top: 360 })}>
        <div style={{ fontSize: 100, lineHeight: 1.05 }}>Once they're gone,</div>
        <Enter at={t.gone} kind="slam" reserve style={{ transformOrigin: "left center" }}>
          <div style={{ fontSize: 150, lineHeight: 1.1, color: C.accent }}>they're gone.</div>
        </Enter>
      </Enter>
    </AbsoluteFill>
  );
};
