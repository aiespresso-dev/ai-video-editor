import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useVideoConfig } from "remotion";
import { rgba, semantic } from "../brand";
import { Counter } from "../components/Counter";
import { BODY, C, Enter, EspProps, Accent, HEAD, Pill, Plate, SHADOW, useSec, useSpringAt } from "./kit";

/**
 * Transparent overlays for the full-frame avatar parts (1, 2 and 8).
 * Rendered as ProRes 4444 with alpha and laid over the footage by FFmpeg.
 * The avatar sits in the centre, so graphics live in the left / right columns.
 */
const LEFT = 70;
const RIGHT = 80;
const abs = (s: React.CSSProperties): React.CSSProperties => ({ position: "absolute", ...s });

const LogoChip: React.FC<{ at: number; out: number }> = ({ at, out }) => (
  <Enter at={at} out={out} kind="left" style={abs({ left: LEFT, top: 150 })}>
    <div style={{ background: semantic.logoPlate, borderRadius: 22, padding: "16px 28px", boxShadow: SHADOW }}>
      <Img src={staticFile("logo_aie.png")} style={{ width: 400, display: "block" }} />
    </div>
  </Enter>
);

/** Part 1 — welcome + "made with one of the cheapest AI setups, the prompts do the heavy lifting". */
export const EspHookOverlay: React.FC<EspProps> = ({ p1 }) => {
  const t = p1.t;
  const { fps } = useVideoConfig();
  return (
    <AbsoluteFill style={{ fontFamily: HEAD }}>
      <LogoChip at={0.2} out={t.now} />

      <Enter at={t.n97} out={t.now} kind="slam" style={abs({ right: RIGHT, top: 160 })}>
        <Plate accent>
          <div style={{ fontSize: 190, lineHeight: 1, color: C.accent }}>
            <Counter from={0} to={97} startFrame={Math.round(t.n97 * fps)} suffix="%" />
          </div>
          <Enter at={t.ofpeople} kind="up" dist={30} reserve>
            <div style={{ fontFamily: BODY, fontSize: 40, marginTop: 4 }}>of people never will</div>
          </Enter>
        </Plate>
      </Enter>

      <Enter at={t.cheapest} out={t.why} kind="left" style={abs({ left: LEFT, top: 180, width: 480 })}>
        <Plate accent>
          <div style={{ fontFamily: BODY, fontSize: 32, color: C.muted }}>This video was made with</div>
          <div style={{ fontSize: 58, lineHeight: 1.1, marginTop: 6 }}>
            one of the <Accent>cheapest</Accent> AI video setups
          </div>
        </Plate>
      </Enter>
      <Enter at={t.still} out={t.why} kind="pop" style={abs({ right: RIGHT, top: 250 })}>
        <Pill icon="check" at={t.still}>
          Still looks this good
        </Pill>
      </Enter>

      <Enter at={t.why} out={t.prompts} kind="slam" style={abs({ left: LEFT + 40, top: 190 })}>
        <Plate>
          <div style={{ fontSize: 170, lineHeight: 1.05 }}>Why?</div>
        </Plate>
      </Enter>

      <Enter at={t.prompts} kind="left" style={abs({ left: LEFT, top: 190 })}>
        <Plate accent>
          <div style={{ fontSize: 86, lineHeight: 1.05, color: C.accent }}>The prompts</div>
          <div style={{ fontSize: 46, marginTop: 6 }}>do the heavy lifting</div>
        </Plate>
      </Enter>
      <Enter at={t.nottools} kind="pop" style={abs({ right: RIGHT, top: 250 })}>
        <Pill icon="cross" size={50}>
          Not the tools
        </Pill>
      </Enter>
    </AbsoluteFill>
  );
};

/** Part 2 — "editing, captions, sound design, graphics — made entirely by AI … for the price of an extra espresso". */
export const EspSkillOverlay: React.FC<EspProps> = ({ p2 }) => {
  const t = p2.t;
  const made = [
    ["Editing", t.editing],
    ["Captions", t.captions],
    ["Sound design", t.sound],
    ["Graphics", t.graphics],
  ] as const;
  const no = [
    ["No camera", t.nocam],
    ["No editor", t.noeditor],
    ["No studio", t.nostudio],
  ] as const;
  return (
    <AbsoluteFill style={{ fontFamily: HEAD }}>
      <div style={abs({ left: LEFT, top: 130, display: "flex", flexDirection: "column", gap: 18, alignItems: "flex-start" })}>
        {made.map(([txt, at], i) => (
          <Enter key={txt} at={at} out={t.nocam} kind="left" reserve style={{ marginLeft: i * 22 }}>
            <Pill icon="check" at={at} size={50}>
              {txt}
            </Pill>
          </Enter>
        ))}
      </div>
      <Enter at={t.made} out={t.nocam} kind="slam" style={abs({ right: RIGHT, top: 170 })}>
        <Plate accent>
          <div style={{ fontSize: 52 }}>Made entirely</div>
          <div style={{ fontSize: 130, lineHeight: 1, color: C.accent }}>by AI</div>
        </Plate>
      </Enter>

      <div style={abs({ right: RIGHT, top: 150, display: "flex", flexDirection: "column", gap: 18, alignItems: "flex-end" })}>
        {no.map(([txt, at]) => (
          <Enter key={txt} at={at} out={t.smarter} kind="right" reserve>
            <Pill icon="cross" size={54}>
              {txt}
            </Pill>
          </Enter>
        ))}
      </div>

      <Enter at={t.smarter + 0.25} out={t.inside} kind="left" style={abs({ left: LEFT, top: 190 })}>
        <Plate accent>
          <div style={{ fontSize: 76, lineHeight: 1.05, color: C.accent }}>Gets smarter</div>
          <div style={{ fontSize: 46, marginTop: 6 }}>with every video</div>
        </Plate>
      </Enter>

      <div style={abs({ left: LEFT, top: 180, display: "flex", flexDirection: "column", gap: 14, alignItems: "flex-start" })}>
        <Enter at={t.inside} out={t.price} kind="left">
          <Plate accent>
            <div style={{ fontFamily: BODY, fontSize: 40, color: C.accent }}>Inside the community</div>
          </Plate>
        </Enter>
        <Enter at={t.whydiff} out={t.price} kind="left">
          <Plate>
            <div style={{ fontSize: 62, lineHeight: 1.1 }}>
              why this is
              <br />
              different
            </div>
          </Plate>
        </Enter>
      </div>

      <div style={abs({ right: RIGHT, top: 160, display: "flex", flexDirection: "column", gap: 14, alignItems: "flex-end" })}>
        <Enter at={t.price} kind="right">
          <Plate>
            <div style={{ fontFamily: BODY, fontSize: 44 }}>For the price of</div>
          </Plate>
        </Enter>
        <Enter at={t.extra} kind="slam">
          <Plate accent>
            <div style={{ fontSize: 88, lineHeight: 1.06, color: C.accent }}>
              an extra
              <br />
              espresso ☕
            </div>
          </Plate>
        </Enter>
      </div>
    </AbsoluteFill>
  );
};

const GIFTS = ["LX Comment", "Video Downloader", "Transcriber", "LX Lite"];

/** Part 8 — "one more thing … edited by AI … one extra espresso. See you inside." + end card. */
export const EspCloseOverlay: React.FC<EspProps> = ({ p8 }) => {
  const t = p8.t;
  const sec = useSec();
  const every = [
    ["Every cut", t.every],
    ["Every caption", t.caption],
    ["Every sound effect", t.sound],
  ] as const;
  const end = t.endcard;
  const cover = interpolate(sec, [end, end + 0.3], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const logo = useSpringAt(end + 0.08, { damping: 16, stiffness: 150 });
  return (
    <AbsoluteFill style={{ fontFamily: HEAD }}>
      <LogoChip at={0.12} out={t.one} />

      <Enter at={t.one} out={t.rem} kind="slam" style={abs({ right: RIGHT, top: 210 })}>
        <Plate accent>
          <div style={{ fontSize: 74 }}>One more thing</div>
        </Plate>
      </Enter>

      <Enter at={t.edited} out={t.inside} kind="slam" style={abs({ left: LEFT, top: 180 })}>
        <Plate accent>
          <div style={{ fontSize: 52 }}>This video was</div>
          <div style={{ fontSize: 96, lineHeight: 1.02, color: C.accent }}>edited by AI</div>
        </Plate>
      </Enter>
      <div style={abs({ right: RIGHT, top: 160, display: "flex", flexDirection: "column", gap: 18, alignItems: "flex-end" })}>
        {every.map(([txt, at]) => (
          <Enter key={txt} at={at} out={t.inside} kind="right" reserve>
            <Pill icon="check" at={at} size={48}>
              {txt}
            </Pill>
          </Enter>
        ))}
      </div>

      <div style={abs({ left: LEFT, top: 180, display: "flex", flexDirection: "column", gap: 14, alignItems: "flex-start" })}>
        <Enter at={t.inside} out={t.others} kind="left">
          <Plate accent>
            <div style={{ fontFamily: BODY, fontSize: 40, color: C.accent }}>Inside the community</div>
          </Plate>
        </Enter>
        <Enter at={t.whydiff} out={t.others} kind="left">
          <Plate>
            <div style={{ fontSize: 62, lineHeight: 1.1 }}>
              why this is
              <br />
              different
            </div>
          </Plate>
        </Enter>
      </div>

      <Enter at={t.hundreds - 0.25} out={end} kind="right" style={abs({ right: RIGHT, top: 250 })}>
        <Pill icon="cross" size={44}>
          Others charge hundreds
        </Pill>
      </Enter>
      <div style={abs({ left: LEFT, top: 170, display: "flex", flexDirection: "column", gap: 14, alignItems: "flex-start" })}>
        <Enter at={t.espresso - 0.5} out={end} kind="left">
          <Plate>
            <div style={{ fontFamily: BODY, fontSize: 44 }}>You get it for</div>
          </Plate>
        </Enter>
        <Enter at={t.espresso} out={end} kind="slam">
          <Plate accent>
            <div style={{ fontSize: 84, lineHeight: 1.06, color: C.accent }}>
              one extra
              <br />
              espresso ☕
            </div>
          </Plate>
        </Enter>
      </div>

      {/* End card */}
      {sec >= end && (
        <AbsoluteFill
          style={{
            backgroundColor: rgba(C.bg, cover),
            backgroundImage: `radial-gradient(1100px 800px at 20% 10%, ${rgba(C.accent, 0.14 * cover)}, ${rgba(C.accent, 0)} 70%)`,
          }}
        >
          <div style={abs({ left: 150, top: 150, opacity: Math.min(1, logo * 1.7), transform: `translateY(${60 * (1 - logo)}px)` })}>
            <div style={{ background: semantic.logoPlate, borderRadius: 30, padding: "26px 44px", boxShadow: SHADOW, display: "inline-block" }}>
              <Img src={staticFile("logo_aie.png")} style={{ width: 640, display: "block" }} />
            </div>
          </div>
          <Enter at={end + 0.55} kind="left" style={abs({ left: 150, top: 470 })}>
            <div style={{ fontSize: 170, lineHeight: 1, color: C.white }}>
              Join <Accent>today</Accent>
            </div>
          </Enter>
          <Enter at={end + 0.9} kind="up" dist={40} style={abs({ left: 156, top: 680 })}>
            <div style={{ fontFamily: BODY, fontSize: 48, color: C.muted }}>
              Don't miss the gifts for the <span style={{ color: C.white }}>first 100 members</span>
            </div>
          </Enter>
          <div style={abs({ left: 150, top: 790, display: "flex", gap: 20 })}>
            {GIFTS.map((g, i) => (
              <Enter key={g} at={end + 1.1 + i * 0.12} kind="up" dist={50} reserve>
                <div
                  style={{
                    fontSize: 40,
                    color: C.white,
                    background: C.surface,
                    borderRadius: 18,
                    padding: "18px 30px 22px",
                    borderBottom: `6px solid ${C.accent}`,
                  }}
                >
                  {g}
                </div>
              </Enter>
            ))}
          </div>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};
