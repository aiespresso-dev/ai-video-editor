# Motion library

What is available for Remotion scenes in `remotion/`, and when to use it. Checked 2026-12-02 against `remotion` 4.0.547. All three libraries import and bundle. Short examples of 15 styles are in `remotion/src/demos/index.tsx` (separate entry; rendered to `<project>/Edit/work/motion-gallery/`, `--gl=angle`). Preview any other component before relying on it.

## Seen in the 9:16 gallery (2026-12-02)

- `CascadingText` is **not usable as is** in 9:16: words overlap and run off the canvas.
- `FloatingStack` and `StatsGrid` are square; they leave bands above and below unless the background is extended.
- `StatsGrid` shows built-in demo figures. Never publish them as our own numbers.
- Vary the styles between videos; do not default to slide-in text and cards.

## When to use which

| Need | Use first |
|---|---|
| Text animation, counters, particles, 3D camera moves, code blocks, Ken Burns | `remotion-bits` |
| A finished hero moment: headline reveal, brand background, stats or product tile | `@curvable/motion` |
| Audio waveforms, loaders, toast / floating / flip cards, glitch or popping text | Clippkit |
| Scene-to-scene transitions | `@remotion/transitions` (`TransitionSeries`) |
| Rotating cards, depth, flying objects | `@remotion/three` (`ThreeCanvas`) |
| Smooth icon or character animation | Lottie via `@remotion/lottie` |
| Content from this brand (checklists, gift cards, pricing, logo slam, depth background) | Our own components |

Rules for all of them: colours come from `brand.json` (`import { brand } from "./brand"`), never the library defaults. Check size and layout at the target aspect ratio.

## remotion-bits 0.2.1 (npm, MIT)

`import { AnimatedText, Particles } from "remotion-bits";`

| Component | Purpose | Main props |
|---|---|---|
| `AnimatedText` | Text by word, character or line; glitch and cycling | `split`, `splitStagger`, `glitch`, `cycle`, `transition` |
| `TypeWriter` | Typing with deleting and simulated typos | `text`, `typeSpeed`, `errorRate`, `cursor` |
| `AnimatedCounter` | Interpolated number | `values`, `transition`, `prefix`, `postfix`, `toFixed` |
| `MatrixRain` | Digital rain background | `color`, `speed`, `density`, `charset` |
| `GradientTransition` | Animated CSS gradient | `gradient`, `duration`, `delay`, `easing` |
| `StaggeredMotion` | Staggers its children in | `stagger`, `staggerDirection`, `transition` |
| `ScrollingColumns` | Scrolling image columns | column configs |
| `Particles`, `Spawner`, `Behavior` | Deterministic particle system | spawner and behaviour children |
| `Scene3D`, `Step`, `Element3D`, `StepResponsive` | 3D camera moving between steps | positions, rotations, transitions |
| `CodeBlock` | Syntax-highlighted code reveal | `code`, `language`, `highlight`, `focus` |

Hooks: `useViewportRect`, `useScene3D`, `useCamera`, `useActiveStep`, `useStepResponsive`. Utilities: interpolation, colour, gradient, motion, geometry, random, 3D transforms.

Packaging note: the library needs `culori` but does not declare it, so it is listed in our `package.json`.

### Bits (ready-made examples to copy and adapt)

Search with the MCP tools `find_remotion_bits` / `fetch_remotion_bit`, or `npx remotion-bits find <words>` and `npx remotion-bits fetch <name>` in `remotion/`.

| Bit | What it does |
|---|---|
| `basic-typewriter` | Simple typing animation with cursor |
| `bit-3d-basic` | 3D camera transitions between positioned steps, impress.js style |
| `bit-3d-elements` | 3D Scene allows placing arbitrary elements in 3D space |
| `bit-3d-step-timing-context` | Demonstrates useMotionTiming context awareness in Scene3D Steps |
| `bit-bar-chart` | Horizontal bar chart growing in with staggered bars and counting values. |
| `bit-basic-code-block` | Syntax highlighted code with line-by-line reveal |
| `bit-basic-counter` | Animated counter that interpolates between values. |
| `bit-blur-slide-word` | Text that fades, unblurs and slides up word by word |
| `bit-card-stack` | A stack of cards that spreads out in 3D space. |
| `bit-carousel-3d` | Rotating carousel of cards in 3D space |
| `bit-char-by-char` | Text that appears character by character with staggered timing |
| `bit-chat-conversation` | Messaging-app style conversation with bubbles arriving one after another. |
| `bit-conic-gradient` | Colorful conic gradient rotation |
| `bit-counter-confetti` | Counter reaching 1000 with confetti particles bursting from the sides. |
| `bit-cursor-flyover` | Camera flies over an app screenshot while a cursor highlights different areas |
| `bit-easings-visualizer` | Visualizes different easing functions with sliding squares. |
| `bit-fade-in` | Simple fade-in text animation from transparent to opaque |
| `bit-fireflies` | Wandering particles with glow effect simulating fireflies |
| `bit-flying-through-words` | Words spawning and flying past the camera |
| `bit-fracture-reassemble` | Grid of tiles shatters into 3D space and reassembles with abstract symbol accents |
| `bit-glitch-cycle` | Cycling text with glitch transitions |
| `bit-glitch-in` | Text effect that glitches into existence |
| `bit-grid-stagger` | A grid of elements staggering in from the center using scale and opacity. |
| `bit-ken-burns` | Slow camera movement over images using Scene3D steps with Ken Burns effect. |
| `bit-linear-gradient` | Smooth transition between linear gradients |
| `bit-list-reveal` | A vertical list of items scaling and finding their place. |
| `bit-lower-third` | Broadcast-style name and title card that slides in, holds, and slides out. |
| `bit-matrix-rain` | Digital rain animation inspired by The Matrix |
| `bit-mosaic-reframe` | Twelve image tiles transition from a grid to a feature mosaic, then into a diagonal cascade |
| `bit-particles-fountain` | Bursting fountain particles effect |
| `bit-particles-grid` | Particles snapping to a grid |
| `bit-particles-snow` | Falling snow particles effect |
| `bit-radial-gradient` | Smooth transition between radial gradients |
| `bit-remotion-bits-promo` | A promotional showcase highlighting RemotionBits library capabilities. |
| `bit-scene-3d-cube-nav` | Navigate through faces of a 3D Cube using Scene3D steps |
| `bit-scrolling-columns` | Four columns of images scrolling with different speeds in a panning 3D scene |
| `bit-slide-from-left` | Text that slides in from the left with fade-in effect |
| `bit-staggered-fade-in` | Elements fading in sequentially |
| `bit-stat-rings` | Circular progress rings filling up with percentage counters in the center. |
| `bit-terminal-3d` | A 3D scene with multiple terminal windows executing commands. |
| `bit-transform3d-showcase` | Demonstrates chainable Transform3D API with matrix-based interpolation |
| `bit-typing-code-block` | Syntax highlighted code with typing effect |
| `bit-word-by-word` | Animated text that appears word by word with staggered timing |
| `cli-simulation` | Simulates a command-line interface with user typing and system output. |
| `multitext-typewriter` | Typing multiple sentences in sequence with deleting phase |
| `variable-speed-typewriter` | Advanced typewriter with variable speed curves and error simulation |

## @curvable/motion 0.1.0 (GitHub, MIT)

Not on npm. Installed from `github:Curvable/motion`, pinned to commit `48aa412`. A young repository (2 commits when added): review the diff before moving the pin.

`import { Typewriter, TypewriterDefaults, TypewriterMeta, computeTypewriterDuration } from "@curvable/motion";`

Each scene exports the component, its props type, `<Name>Defaults`, `<Name>Meta` (width, height, fps) and, for variable-length scenes, `compute<Name>Duration`. Spread the defaults and override. Scenes are designed for 16:9 or square canvases, so check them in 9:16.

| Scene | Type | What it does | Main props |
|---|---|---|---|
| `Typewriter` | Text | Typing with accent-born characters and caret | `text`, `primary`, `framesPerChar` |
| `SlideReveal` | Text | Sentence slides off left, words lift in | `text`, `primary`, `fontSize` |
| `CascadingText` | Text | Words enter from the right, camera zooms out in beats | `text`, `primary`, `fadeDuration` |
| `TextSwap` | Text | Two-word swap | `text1`, `text2`, `primary` |
| `TextHover` | Text | Light sweep over outline text | `text`, `variant`, `color1`-`color5` |
| `PastePill` | Text | Gradient pill on one word, 3D cursor click | `text`, `pillWord`, `activeLabel` |
| `CurvableTypes` | Text | First word zooms in, others slide in | `text`, `perWordReveal` |
| `BulbBg` | Background | Rising dome with halo | `primary`, `peakRise`, `loops` |
| `TwoDropsBg` | Background | Two gliding teardrops | `primary`, `opacity`, `lapPeriod` |
| `EllipseBloom` | Background | Ellipse blooms to fill the frame | `primary` |
| `GrainientBg` | Background | Drifting three-colour gradient (needs `ogl`) | `primary`, `color1`-`color3` |
| `FloatingStack` | Composite | Three floating 3D slabs (needs `ogl`) | `primary`, glow and cursor colours |
| `PromptInput` | Composite | 3D dashboard, cursor types and clicks Send (needs `ogl`) | `primary`, accent colours |
| `StatsGrid` | Composite | Hero metric becomes four cards (needs `ogl`) | `primary`, `color1`-`color3` |

Limits:
- `PromptInput` also loads `/canvaskit.js` and `/canvaskit.wasm` for its glow. These are **not set up**; copy them from `canvaskit-wasm` into the public folder before using it.
- The WebGL scenes (`ogl`) may need `--gl=angle` when rendering. Untested here.
- `PromptInput` shows Curvable's own demo dashboard, so it is rarely right for our videos.

## Clippkit (copied source, MIT)

Not an npm package. Files are in `remotion/src/components/clippkit/` (licence and source noted there). Each is a default export: `import PoppingText from "./components/clippkit/popping-text";`

Many default to CSS variables such as `var(--foreground)`, which are not defined here: **always pass the colour props**.

| File | What it does | Main props |
|---|---|---|
| `popping-text` | Characters pop in on springs | `text`, `colors`, `delayPerChar` |
| `sliding-text` | Text slides in | `text`, `slideDirection`, `textColor` |
| `typing-text` | Typing with cursor | `text`, `durationInFramesToType`, `cursorColor` |
| `glitch-text` | RGB glitch | `text`, `glitchStrength`, `glitchSpeed` |
| `card-flip` | Two-sided card flip | `frontText`, `backText` |
| `floating-card` | Card that springs in and floats | `text`, `floatAmplitude` |
| `toast-card` | Notification toast, enter / hold / exit | `title`, `message`, `positionPreset` |
| `bar-loader` | Progress bar | `loadingText`, `barColor` |
| `circular-loader` | Progress ring | `progress`, `durationInFrames` |
| `screen-loader` | Full-screen loader | `variant`, `loaderColor` |
| `bar-waveform` | Bar audio waveform | `audioData`, `numberOfSamples`, `barColor` |
| `circular-waveform` | Radial audio waveform | `audioData`, `barCount`, `radius` |
| `linear-waveform` | Line audio waveform | `audioData`, `strokeColor` |

Waveforms take audio data from `@remotion/media-utils` (installed). Not copied: `ide-view` (needs `shiki`), the generic UI dialogs, and the demo blocks (they load a remote MP3).

## @remotion/three 4.0.547 (3D)

Installed with `three` 0.187, `@react-three/fiber` 9 and `@types/three`. Render with `--gl=angle`. Working example: `remotion/src/demos/folder3d.tsx` (a folder opens, a document flies in), rendered on Windows 2026-12-02:

`npx remotion render src/demos/folder3d.tsx folder3d <project>/Edit/work/motion-gallery/3d-folder-test.mp4 --gl=angle`

| Capability | How | Status here |
|---|---|---|
| Canvas | `<ThreeCanvas width height>` plus `ambientLight` / `directionalLight` / `pointLight` | tested |
| 3D cards, panels, folders | `boxGeometry`, or `extrudeGeometry` from a `Shape` | tested |
| Rotating and flying objects | `position` / `rotation` computed from `useCurrentFrame()` | tested |
| 3D text | `TextGeometry` from `three/examples/jsm`, needs a typeface JSON font | not tried |
| Particle systems | `points` or `instancedMesh`, positions from the frame and a seeded `random()` | not tried |

Rules: never `useFrame()`; nothing may animate by itself; `<Sequence>` inside the canvas needs `layout="none"`; colours from `brand.ts`. Full rule: `remotion-markup/3d.md`.

`remotion-bits` keeps its own nested `three` 0.182. Do not pass three.js objects between it and our 0.187 scenes.

## @remotion/lottie 4.0.547

Installed with `lottie-web` 5. `import { Lottie } from "@remotion/lottie";` then `<Lottie animationData={json} />`. Keep files local in `remotion/src/assets/lottie/` and import the JSON; do not fetch from a URL at render time. Tested 2026-12-02 (`src/demos/lottie.tsx`). Recolour fills to brand colours before use. `.lottie` (dotLottie) files are not read by this component: download **Lottie JSON**. Full rule: `remotion-markup/lottie.md`.

### Lottie files available

In `remotion/src/assets/lottie/`, downloaded 2026-12-02 with the owner's approval. Each page showed the [Lottie Simple License](https://lottiefiles.com/page/license) (commercial use allowed, credit optional).

Use `brandLottie("<name>")` from `src/lottie.ts`: it recolours a copy to brand tokens according to `colour-roles.json`; the downloaded files are unchanged. `<Lottie>` advances one animation frame per composition frame, so set `playbackRate` (see `src/demos/lottie.tsx`).

| File | Source (creator) | Canvas, length | Seen in test render |
|---|---|---|---|
| `clock-timer` | [developing_ code](https://lottiefiles.com/free-animation/clock-time-0jZLDxBENl) | 720x720, 1.0 s | good, but it is an **hourglass, not a clock**; find a real clock if one is needed |
| `success-check` | [Victor Winnhed](https://lottiefiles.com/free-animation/check-mark-success-animation-mXuKRByCaH) | 100x100, 1.2 s | good |
| `loading-gears` | [creator not shown](https://lottiefiles.com/free-animation/loading-gears-OEiMdcGTd9) | 150x150, 3.0 s | good |
| `rocket-launch` | [JNTKWRKS](https://lottiefiles.com/free-animation/rocket-launch-line-animation-PdQ90ndSRb) | 1000x1000, 1.9 s | good; hovers with exhaust, does not lift off |
| `document` | [LottieFiles](https://lottiefiles.com/free-animation/document-euWGOW6pRV) | 800x800, 4.0 s | good; `brandLottie` zooms it 4x (`ZOOM` in `src/lottie.ts`); blank at the very end |
| `folder-opening` | [Thayse Duarte](https://lottiefiles.com/free-animation/folder-opening-vHdjdwjT3S) | 1080x1920, 4.0 s | **do not use**: draws only a plain rectangle. No replacement: use the 3D folder (`src/demos/folder3d.tsx`) |

When adding one, get approval first and record source, creator and licence here.

## Remotion Agent Skills

Official skills from `remotion-dev/skills`, in `<project root>/.claude/skills/` (14 skills, version 4.0.548, refreshed 2026-12-02; update with `npx skills add remotion-dev/skills`). `remotion-markup` holds 33 rule files:

| Topic | Files |
|---|---|
| 3D and animation assets | `3d`, `lottie`, `gifs`, `images` |
| Effects and transitions | `effects`, `light-leaks`, `transitions`, `motion-blur`, `html-in-canvas`, `color-correction` |
| Text | `text-highlights`, `measuring-text`, `google-fonts`, `local-fonts`, `arabic-text` |
| Timing and structure | `timing`, `timing-props`, `sequencing`, `compositions`, `connected-compositions`, `multi-scene-video`, `calculate-metadata`, `parameters` |
| Video and audio | `video-editing`, `embedding-videos`, `video-matting`, `cropping`, `audio`, `audio-visualization`, `sfx`, `silence-detection`, `ffmpeg`, `measuring-dom-nodes` |

Other skills cover captions, maps, rendering, studio, docs, upgrades and licensing. Chart advice is not a separate rule file here.

The skills describe 4.0.548 and we run 4.0.547: check an API exists before relying on it. `light-leaks` uses `@remotion/effects` 4.0.547 (installed; no light leak rendered here yet). Render with `--gl=angle`.

## Our components

### Shared: `remotion/src/components/`

| Component | What it does |
|---|---|
| `SlideIn` | Spring slide from any direction |
| `ScalePop` | Spring pop-in |
| `TypeWriter` | Typewriter with cursor |
| `Counter` | Animated number |
| `FeatureCard` | Card with accent bar and icon |
| `ChecklistBuild` | Checklist timed to spoken words |
| `GiftCard` | Numbered product card with media |
| `BeforeAfterSplit` | Before / after video pair |
| `PricingReveal` | Price slams in, shrinks into a header |
| `LogoSlam` | Brand title slam with tagline |

### Also useful: `remotion/src/espresso/kit.tsx`

`PushImg` (Ken Burns on a still), `Frame`, `Pill`, `Plate`, `Backdrop`, `DrawBar`, `Label`, `Accent`.
