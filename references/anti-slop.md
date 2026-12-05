# Anti-slop model

This is a checklist of common mistakes that make AI-generated videos look like rough drafts. The agent must check against this list during **planning**, **building**, and **review**. Any item found in the video must be fixed before delivery.

## What "slop" means

Slop is the default look an AI agent produces when given minimal instruction. It's the visual equivalent of "lorem ipsum" — filler that reveals the video wasn't designed, it was generated. Viewers recognize it instantly, even if they can't name the specific problems.

## Layout slop

| Problem | What it looks like | Fix |
|---|---|---|
| **Centered everything** | Every text block, every graphic, every element sits dead center | Vary alignment. Use left-aligned text with right-side graphics. Use asymmetric layouts. |
| **Equal spacing** | Every element has the same margin, same padding, same gap | Vary spacing. Group related items tighter, separate sections wider. |
| **Tiny corner labels** | Small text like "AI Generated" or category labels in corners that serve no purpose | Remove them. If the label doesn't help the viewer, it doesn't belong. |
| **Fake timecodes/progress bars** | Decorative timecodes or progress indicators that don't track anything real | Remove them entirely. Only show UI that works. |
| **Unnecessary borders** | Every card, every text block, every image has a visible border or outline | Use borders sparingly — only where they separate truly ambiguous elements. Use space and color instead. |
| **White/light backgrounds** | Default white or light gray backgrounds on cards and text blocks | Use your brand's dark palette. Dark backgrounds with light text read better on mobile and look more professional. |
| **Full-frame text walls** | A shot that's 100% text with no visual relief — no image, no avatar, no graphic | Break text-heavy sections with visuals. Max 3-4 lines of text before a visual element. |
| **Uniform card sizes** | Every info card is exactly the same size regardless of content | Size cards to their content. A stat can be large, a label can be small. |

## Typography slop

| Problem | What it looks like | Fix |
|---|---|---|
| **Default system fonts** | Arial, Helvetica, Times New Roman, or whatever the OS gives you | Use a deliberate font choice. Bold sans-serif for headings (Inter, Montserrat, Poppins), clean sans for body. |
| **Same size everywhere** | All text is the same font size — headings look like body, stats look like labels | Create clear hierarchy: headline (72-96px), subhead (48-60px), body (36-42px), label (24-30px). |
| **Rainbow text colors** | Different colors for different text elements with no system | Stick to 2 text colors max: white for primary, accent color for keywords. |
| **Stroke without shadow** | Text outlined in black/white but no shadow — looks like a sticker | Use shadow (2-4px offset, 50% opacity black) OR stroke, not both. Shadow alone usually looks better. |
| **ALL CAPS EVERYTHING** | Every single text element is uppercase | Uppercase for short labels and keywords. Mixed case for sentences. Never all-caps for more than 4-5 words. |

## Animation slop

| Problem | What it looks like | Fix |
|---|---|---|
| **Fade in/fade out for everything** | Every element appears by fading in and disappears by fading out | Vary animations: pop-in with scale for key items, slide for lists, cut for urgency. Fade only for atmosphere. |
| **Linear easing** | Elements move at constant speed — robotic feel | Use ease-out for entrances (fast start, slow stop) and ease-in for exits. Never linear for UI elements. |
| **Everything animates at once** | Five elements appear simultaneously with no stagger | Stagger by 0.1-0.2s between elements. Build the frame progressively. |
| **Identical transition every cut** | The same transition (usually a dissolve or wipe) between every shot | Vary transitions. Hard cut is default and best for most cases. Use whoosh/slide only for real movement. |
| **Perpetual motion** | Elements that keep rotating, pulsing, or bouncing after they've appeared | Elements should settle. Animate the entrance, then hold still. Constant motion is distracting. |

## Caption slop

| Problem | What it looks like | Fix |
|---|---|---|
| **Full sentences as captions** | Captions show 10+ words at a time, the whole sentence | One thought chunk per caption. `phrase_build` builds one short phrase word by word; `impact` shows 1-3 words. |
| **Static captions** | Captions just appear and disappear — no animation, no rhythm | Word-by-word or chunk-by-chunk pop-in. Each word appears on its beat. |
| **Captions over faces** | Text blocks covering the speaker's eyes or mouth | Position follows the layout: below the chin, on the split divider or above the head. Never over the face. |
| **No keyword highlighting** | Every word is the same color — nothing stands out | One keyword per phrase in accent color (gradient or italic). Prices, names, action words. |
| **Captions outside safe area** | Text too close to screen edges where platform UI overlaps | Respect safe areas: top 200px, bottom 350px, right 140px clear for social platform buttons. |
| **Duplicate text** | Caption repeats the words of the graphic headline | Hide the caption; the headline is the caption. |
| **Mismatched timing** | Caption appears before or after the word is spoken | Caption must appear on the exact frame the word starts. ±2 frames tolerance max. |

## Sound slop

| Problem | What it looks like | Fix |
|---|---|---|
| **No sound effects** | Voice plays over silence — no clicks, no impacts, no transitions | Add SFX on every visual event: clicks on captions, pops on graphics, impacts on keywords. |
| **Same sound repeated** | The same click or whoosh plays every time | Rotate through 2-3 variants. No same file within 2 seconds. |
| **No background music** | Dead silence between sentences — feels like a voicemail | AI mode: music bed runs continuously, ducked under voice, fills every gap (required). Recorded mode: recommended. |
| **Music too loud** | Background music competes with the voice | Music at -20 to -25 dB under voice. Voice must always dominate clearly. |
| **SFX on wrong moment** | A whoosh sound on a hard cut (nothing moved) or a click when nothing appeared | Whooshes only on real movement. Clicks only when something appears. Align to the exact frame. |
| **No sound on the hook** | The first 3-5 seconds have no impact sound — the hook feels flat | The hook needs an impact hit or stinger. It's the most important sound in the video. |

## Pacing slop

| Problem | What it looks like | Fix |
|---|---|---|
| **Same shot length** | Every shot is the same 3-4 seconds — metronomic feel | Vary shot lengths: 1s, 3s, 2s, 4s, 1.5s. Follow the energy arc. |
| **Long holds on AI face** (AI mode only) | The AI avatar face is visible for 5+ seconds with no visual change | Max 3-4 seconds of bare AI face. Add overlay, caption motion, or cutaway. Does not apply to recorded footage. |
| **No visual change on screen** | 2+ seconds pass with nothing new, other than a finished build being held | Something new builds every 1.5-2 seconds. A finished build may hold up to 2 seconds. |
| **Abrupt ending** | Video just stops — no closing graphic, no final moment | End with a clear CTA card or closing graphic. Hold for 1-2 seconds after last word. |
| **Dead air** | Silence gaps longer than 0.5 seconds | Music fills every gap. Max pause 0.45s. Only exception: one deliberate dramatic beat. |

## Graphics slop

| Problem | What it looks like | Fix |
|---|---|---|
| **Text card instead of product** | A plain card listing features | Show the product doing the action: app window, timeline, progress bar, typing prompt. |

## Content slop

| Problem | What it looks like | Fix |
|---|---|---|
| **Invented statistics** | "Studies show 87% of..." with no source | Never invent numbers. Use real data or don't use numbers. |
| **Generic stock phrases** | "In today's fast-paced world" / "Let's dive in" / "Without further ado" | Cut every phrase you've heard a hundred times. Be specific and direct. |
| **Decorative elements** | Circles, lines, dots, or shapes that don't convey information | Every visual element must carry meaning. If it's decoration, remove it. |
| **Logo watermarks** | AI tool watermarks or "made with X" badges visible | Remove all tool watermarks before delivery. |

## Review process

### During planning (before building)
Read through the brief/storyboard and check every planned shot against this list. Flag any item that matches. Fix in the plan before building.

### During building
After generating each graphic, overlay, or segment, check it against the layout, typography, and animation sections. Fix immediately — don't accumulate slop.

### During self-review (before showing user)
1. Generate contact sheet
2. Check every frame against this full list
3. Listen to the audio and check sound section
4. Fix everything found
5. Only then show to user

### Items that BLOCK delivery
These must be fixed before the video is shown to anyone:
- Captions outside safe area
- No sound effects at all
- Dead air > 0.5 seconds
- AI mode only: AI face held > 5 seconds without visual change
- AI mode only: no background music
- Invented statistics
- Fake timecodes or decorative UI
- Full-frame text walls with no visual relief
