# Pacing and energy arcs

Pacing is not random. Every professional short-form video follows an energy curve — high points and valleys arranged so the viewer never gets bored and never gets exhausted. This file defines the target curves and the algorithm to hit them.

## Energy arc templates

### Short-form (60–90 s) — the primary target

```
Time     Energy  Label
0%       10/10   ██████████  Hook — maximum energy, fastest cuts
10%       8/10   ████████    Setup — still fast, establish topic
30%       6/10   ██████      Core content — first valley, teach/explain
50%       7/10   ███████     Build — energy rising toward payoff
70%       9/10   █████████   Payoff/demo — second peak, show the result
85%       6/10   ██████      Brief settle — let it land
100%      9/10   █████████   CTA spike — close strong
```

A 78-second reel (the optimal Instagram length from our analysis) maps to:
| Segment | Time | Duration | Energy | Avg cut interval |
|---------|------|----------|--------|-----------------|
| Hook | 0:00–0:08 | 8 s | 10 | 2–3 s |
| Setup | 0:08–0:16 | 8 s | 8 | 3–4 s |
| Core 1 | 0:16–0:30 | 14 s | 6 | 4–5 s |
| Core 2 | 0:30–0:42 | 12 s | 7 | 4–5 s |
| Payoff | 0:42–0:58 | 16 s | 9 | 3–5 s |
| Settle | 0:58–1:06 | 8 s | 6 | 4–5 s |
| CTA | 1:06–1:18 | 12 s | 9 | 3–4 s |

### Long-form (10–15 min)

```
Time     Energy  Label
0%       10/10   ██████████  Hook
5%        8/10   ████████    Intro
15%       6/10   ██████      Prerequisites / setup
30%       7/10   ███████     Core teaching
50%       4/10   ████        Deep explanation — lowest valley
60%       8/10   ████████    Demo / proof section
70%      10/10   ██████████  Burst energy peak — rapid cuts
80%       6/10   ██████      Technical detail
90%       8/10   ████████    Closing energy rise
100%     10/10   ██████████  CTA
```

---

## Pacing rules

### Builds and scene changes

Two separate clocks:

| Clock | Target |
|-------|--------|
| **Build:** something new appears (text, icon pop, element sliding in) | every 1.5–2 s |
| **Scene change:** the full scene or layout changes | every 3–5 s |
| **Hold:** a finished build stays up before the cut | up to 2 s |

### Scene change interval by context

| Context | Target interval | Notes |
|---------|----------------|-------|
| Hook (first 10 s) | 2–4 s | Maximum visual changes, every frame counts |
| Opening (10–30 s) | 3–5 s | Establish the topic, still energetic |
| Explanation sections | 4–5 s | The valley: slower end of the range, builds keep going |
| Demo / proof | 3–5 s | Show results, keep interest |
| Emphasis burst | 0.5–1 s clusters (3–5 rapid cuts) | Punctuate a key moment, then return to normal |
| CTA / close | 3–4 s | Re-energise for the ask |

The energy arc keeps its shape: spikes at the hook and CTA, a valley in the middle.

### What counts as a visual change

Any of these resets the viewer's attention clock:
- A hard cut to a different shot or layout
- A new graphic or text element animating in
- A caption colour/style change (keyword highlight)
- A zoom or reframe
- A layout switch (full-frame → split-screen)
- A B-roll or cutaway insertion

---

## AI mode pacing adjustments

AI-generated footage needs faster pacing to mask artifacts and compensate for flat delivery.

| Parameter | Recorded mode | AI mode | Reason |
|-----------|--------------|---------|--------|
| Average shot length | 3–5 s | Face 1–3 s, graphics 3–5 s | Prevent fixation on AI face |
| Max bare face duration | No limit | 3–4 s | AI artifacts become visible with sustained viewing |
| Full scene change | Every 3–5 s | Every 3–5 s | Same rhythm; face shots are also bound by the limit above |
| Caption density | Match reference | Every face shot; headline is the caption on graphic scenes | Captions draw eye from face |
| SFX frequency | 1 every 3–5 s | 1 every 2–3 s | Compensate for flat delivery |
| Music presence | Subtle bed | Stronger presence, more dynamic | Fill the energy gap from AI voice |

---

## Pacing algorithm

Given a video of duration `D` seconds:

### Step 1: Map the energy arc

Divide `D` into segments using the appropriate template (short-form or long-form). Each segment gets an energy level (1–10).

### Step 2: Derive target cut intervals

For each segment, compute the target cut interval:

```python
def target_interval(energy):
    """Energy 1-10 → target seconds between full scene changes (hook may go to 2 s)."""
    return max(3.0, min(5.0, 6.5 - energy * 0.35))
```

Energy 10 → 3.0 s
Energy 6 → 4.4 s
Energy 4 → 5.0 s

AI face shots are cut or covered within 3–4 s regardless. Inside a held scene, add a build every 1.5–2 s.

**Tool support:** `cut_engine.py` (`ENERGY_TO_INTERVAL`) still uses the older, slower intervals. Until it is updated, add the missing scene changes and builds in the graphics and compositing step.

### Step 3: Place cuts at word boundaries

Walk the transcript's word timestamps. For each segment:
1. Start from the segment's beginning.
2. Advance by the target interval.
3. Find the nearest word boundary (end of a word, preferably end of a sentence or clause).
4. Place the cut there.
5. Repeat from that point.

Prefer cuts at:
1. Sentence boundaries (strongest)
2. Clause boundaries (after commas, "and", "but", "so")
3. Phrase boundaries (natural breath points)
4. Any word boundary (weakest — use only for emphasis bursts)

### Step 4: Apply emphasis bursts

Identify the 1–2 most important moments in the script (key claims, big reveals, the main takeaway). At those points, insert a burst: 3–5 rapid cuts within 2–3 seconds, using zoom punch-ins (+8–15%) on alternating cuts.

### Step 5: Verify the arc

Plot the actual cut density over time and compare to the template. Adjust cuts that create unintended energy spikes or valleys.

---

## Silence and dead air

- **Short-form:** no silence gap longer than 0.5 s anywhere in the video.
- **Music fills gaps:** when the voice pauses, the music bed should be audible. Duck music under voice (−12 to −18 dB), bring it back up during pauses.
- **Intentional micro-pauses:** 0.1–0.3 s before a key word can add emphasis. These are deliberate and must have music behind them.
- **AI mode specifically:** AI speech often has no natural pauses. Inject micro-pauses (0.15–0.25 s) at sentence boundaries to humanise the cadence. These injected pauses still need music behind them.
