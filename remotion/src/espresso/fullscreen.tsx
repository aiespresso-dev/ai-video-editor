import React from "react";
import { AbsoluteFill, Img, staticFile, useVideoConfig } from "remotion";
import { BeforeAfterSplit } from "../components/BeforeAfterSplit";
import { Backdrop, BODY, C, Cross, DrawBar, Enter, EspProps, Frame, Accent, HEAD, Label, PushImg } from "./kit";

/**
 * Full-screen scenes (1920x1080) that replace the avatar while the voice continues.
 * Text column on the left, visuals on the right; the bottom ~170 px stays clear for captions.
 */
const abs = (s: React.CSSProperties): React.CSSProperties => ({ position: "absolute", ...s });
const TXT = 110; // left text margin

const StepTitle: React.FC<{ at: number; out: number; label: string; children: React.ReactNode }> = ({ at, out, label, children }) => (
  <Enter at={at} out={out} kind="left" style={abs({ left: TXT, top: 250, width: 600 })}>
    <Label>{label}</Label>
    <div style={{ fontSize: 92, lineHeight: 1.06, marginTop: 18 }}>{children}</div>
  </Enter>
);

/** Part 4 — copy a viral short, add your image, then three before / after pairs. */
export const EspBeforeAfter: React.FC<EspProps> = ({ p4 }) => {
  const t = p4.t;
  const { fps } = useVideoConfig();
  const f = (s: number) => Math.round(s * fps);
  const pairs = [
    { before: "before.mp4", after: "after.mp4", at: t.p1, afterAt: t.swap, out: t.p2, title: <>We <Accent>swap</Accent> the subject</> },
    { before: "before1.mp4", after: "after1.mp4", at: t.p2, afterAt: t.p2 + 0.5, out: t.p3, title: <>Clone an entire <Accent>viral channel</Accent></> },
    { before: "before2.mp4", after: "after2.mp4", at: t.p3, afterAt: t.p3 + 0.5, out: t.all, title: <>Your own avatar, <Accent>new backgrounds</Accent></> },
  ];
  return (
    <AbsoluteFill style={{ fontFamily: HEAD, color: C.white }}>
      <Backdrop glow="0% 0%" />

      <StepTitle at={0.1} out={t.add} label="Step 1">
        Copy a <Accent>viral short</Accent> like this
      </StepTitle>
      <Enter at={0.15} out={t.add} kind="right" dist={220} style={abs({ left: 780, top: 130 })}>
        <Frame width={1040} height={649}>
          <PushImg src="shot_copy.png" at={0.15} to={1.05} origin="55% 45%" />
        </Frame>
      </Enter>

      <StepTitle at={t.add} out={t.p1} label="Step 2">
        Add your own <Accent>image</Accent>
      </StepTitle>
      <Enter at={t.add + 0.05} out={t.p1} kind="up" dist={160} style={abs({ left: 780, top: 136 })}>
        <Frame width={1040} height={636} accent>
          <PushImg src="shot_addimg.png" at={t.add + 0.05} to={1.08} origin="0% 20%" />
        </Frame>
      </Enter>

      {pairs.map((p, i) => (
        <React.Fragment key={i}>
          <StepTitle at={i === 0 ? p.afterAt - 0.25 : p.at + 0.1} out={p.out} label={`Example ${i + 1} of 3`}>
            {p.title}
          </StepTitle>
          <div style={abs({ left: 790, top: 52 })}>
            <BeforeAfterSplit before={p.before} after={p.after} startFrame={f(p.at)} afterFrame={f(p.afterAt)} endFrame={f(p.out)} />
          </div>
        </React.Fragment>
      ))}

      <Enter at={t.all} kind="up" dist={80} style={abs({ left: TXT, top: 210 })}>
        <div style={{ fontFamily: BODY, fontSize: 70, color: C.muted }}>All of this is in</div>
        <div style={{ fontSize: 190, lineHeight: 1.05 }}>the courses,</div>
        <Enter at={t.step} kind="left" dist={80} reserve style={{ display: "inline-block" }}>
          <div style={{ fontSize: 190, lineHeight: 1.05, color: C.accent }}>step by step.</div>
          <DrawBar at={t.step + 0.2} height={14} />
        </Enter>
      </Enter>
    </AbsoluteFill>
  );
};

const FaceIcon = () => (
  <svg viewBox="0 0 64 64" width={130} height={130} fill="none" stroke={C.accent} strokeWidth={4.5} strokeLinecap="round" strokeLinejoin="round">
    <circle cx="32" cy="24" r="13" />
    <path d="M9 58c2-13 11-19 23-19s21 6 23 19" />
  </svg>
);
const ClipIcon = () => (
  <svg viewBox="0 0 64 64" width={130} height={130} fill="none" stroke={C.accent} strokeWidth={4.5} strokeLinecap="round" strokeLinejoin="round">
    <rect x="7" y="13" width="50" height="38" rx="7" />
    <path d="M27 24v16l14-8z" fill={C.accent} />
  </svg>
);

const PathCard: React.FC<{ icon: React.ReactNode; title: string; sub: string }> = ({ icon, title, sub }) => (
  <div style={{ width: 770, height: 470, background: C.surface, borderRadius: 34, padding: "50px 56px", boxSizing: "border-box", borderBottom: `10px solid ${C.accent}` }}>
    {icon}
    <div style={{ fontSize: 104, lineHeight: 1.05, marginTop: 26 }}>{title}</div>
    <div style={{ fontFamily: BODY, fontSize: 48, color: C.muted, marginTop: 8 }}>{sub}</div>
  </div>
);

const FEATURES = [
  { key: "live", title: "Live breakdowns", sub: "weekly" },
  { key: "prompts", title: "New prompts", sub: "every Monday" },
  { key: "pitch", title: "Client pitch templates", sub: "" },
  { key: "lxv", title: "LX Viral", sub: "exclusive access" },
];

/** Part 6 — no camera / editing / experience, the two paths, and what's coming. */
export const EspPathsScene: React.FC<EspProps> = ({ p6 }) => {
  const t = p6.t;
  const nos = [
    ["No camera", 0.12],
    ["No editing skills", t.noedit],
    ["No experience needed", t.noexp],
  ] as const;
  return (
    <AbsoluteFill style={{ fontFamily: HEAD, color: C.white }}>
      <Backdrop glow="100% 100%" />

      {/* A */}
      {nos.map(([txt, at], i) => (
        <Enter key={txt} at={at} out={t.two} kind="left" dist={160} style={abs({ left: TXT + i * 70, top: 130 + i * 240 })}>
          <div style={{ display: "flex", alignItems: "center", gap: 36, fontSize: 140, lineHeight: 1 }}>
            <Cross size={116} />
            <span style={{ paddingBottom: 14 }}>{txt}</span>
          </div>
        </Enter>
      ))}

      {/* B */}
      <Enter at={t.two} out={t.started} kind="left" style={abs({ left: TXT, top: 70 })}>
        <div style={{ fontSize: 120, lineHeight: 1.1 }}>
          We give you <Accent>two paths</Accent>
        </div>
      </Enter>
      <Enter at={t.face} out={t.started} kind="up" dist={140} style={abs({ left: TXT, top: 300 })}>
        <PathCard icon={<FaceIcon />} title="Face-based" sub="AI characters" />
      </Enter>
      <Enter at={t.faceless - 0.45} out={t.started} kind="pop" style={abs({ left: 912, top: 490 })}>
        <div style={{ fontFamily: BODY, fontSize: 54, color: C.muted, width: 96, textAlign: "center" }}>or</div>
      </Enter>
      <Enter at={t.faceless} out={t.started} kind="up" dist={140} style={abs({ left: 1040, top: 300 })}>
        <PathCard icon={<ClipIcon />} title="Faceless" sub="content" />
      </Enter>

      {/* C */}
      <Enter at={t.started} kind="left" style={abs({ left: TXT, top: 250 })}>
        <div style={{ fontSize: 108, lineHeight: 1.08 }}>
          And we're
          <br />
          just getting
          <br />
          <Accent>started.</Accent>
        </div>
      </Enter>
      {FEATURES.map((ft, i) => {
        const hero = ft.key === "lxv";
        return (
          <Enter key={ft.key} at={t[ft.key]} kind="right" dist={200} style={abs({ left: 900, top: 70 + i * 205 })}>
            <div
              style={{
                width: 910,
                height: 180,
                boxSizing: "border-box",
                background: hero ? C.accent : C.surface,
                color: C.white,
                borderRadius: 26,
                padding: "0 40px",
                display: "flex",
                alignItems: "center",
                gap: 34,
              }}
            >
              <div style={{ fontSize: 60, color: hero ? C.white : C.accent, width: 90 }}>{String(i + 1).padStart(2, "0")}</div>
              <div>
                <div style={{ fontSize: hero ? 76 : 62, lineHeight: 1.05, whiteSpace: "nowrap" }}>{ft.title}</div>
                {ft.sub && <div style={{ fontFamily: BODY, fontSize: 38, color: hero ? C.white : C.muted, marginTop: 2 }}>{ft.sub}</div>}
              </div>
              {hero && (
                <Img src={staticFile("logo_lxv.png")} style={{ marginLeft: "auto", height: 104, borderRadius: 16, display: "block", flexShrink: 0 }} />
              )}
            </div>
          </Enter>
        );
      })}
    </AbsoluteFill>
  );
};
