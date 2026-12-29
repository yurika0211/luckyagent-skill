# WebWidget experience patterns

Select one dominant interaction that serves the user; combine at most one supporting layout when appropriate. Follow the main Skill's quality gate and sandbox/bridge constraints. Use ordinary native nodes when they suffice. Examples are abstract recipes, not product data or authorization. Preserve the user's references and design intent; use labeled sample data only for explicitly requested demonstrations.

## Original experience set (7 recipes)

### E01 · Algorithm walkthrough (teaching)
One step at a time: visual data structure in the center, current operation and short invariant next to it, controls Previous / Next / Reset and clear progress. Highlight only changed cells/edges. Keep local state deterministic; explain the result before offering a follow-up. Do not require an LLM call for each step.

### E02 · Audio interaction (music/entertainment)
Compact, clearly labeled play/pause and parameter controls; use waveform or timing only if useful. No autoplay, stop sound on reset/unmount, honor reduced motion. Use authorized audio or original generic sounds only; no copying protected music. If audio capability fails, show silent visual/text explanation.

### E03 · Strategy mini-game
Board as visual focus, concise legal moves and rule explanation, undo/reset where applicable, explicit result. Keep deterministic game state and local interactions; send only an intentional summary/follow-up to the Agent, never every turn. Use accessible keyboard/button alternative.

### E04 · Branching interactive story
Readable scene first, then a few meaningful choices, optional inventory or clue drawer. Persist branch state and visible consequences; selected actions should be distinct. No fake progress or mandatory confirmation for local fictional choices; separate actual external actions from story.

### E05 · Dynamic rules simulator
Let the user change inputs and reorder/enable rules, then show the ordered rule trace and computed outcome. Distinguish skipped, applied and blocked rules; deterministic recomputation, reset, explain order and edge cases. Clearly label assumptions; do not turn a simulation into an actual transaction.

### E06 · Image/diagram annotation
Image as visual focus, overlay selectable normalized coordinates or boxes, list annotations with edit/remove, export explicitly selected markup. Preserve aspect ratio and coordinate mapping on resize; no raw upload or mutation without permission. Use authorized/local assets; fallback placeholder when image unavailable.

### E07 · Magazine / editorial layout
One strong cover or leading visual, wrap short text around an image where width permits, alternate image/text sections, captions only for informative attribution, compact horizontal storyboard strip with snap and button navigation, linked highlight between passage and image region, before/after comparison slider. On narrow screens stack without clipping; do not force text-wrap around tiny images. Use actual authorized visual references and do not invent imagery, quotes or facts. Never autoplay or trap vertical scrolling. If absent, show a clean text alternative.

## Next design study: direct paper interactions (8 recipes)

### N01 · Live text
Use inline editable numeric chips in a natural sentence; local values update computed answer and highlight only changed text. Drag/scrub is optional; visible tap/keyboard numeric control, range bounds, explicit units and reset. Avoid accidental drag of chat.

### N02 · Two-dimensional compass
Two clearly labeled independent axes, movable point and immediate local preview (e.g. tone and length). Provide accessible discrete or slider alternative, indicate current values, neutral starting point; apply only when user confirms. No promise of actual model behavior from a fake score.

### N03 · Depth and scratch reveal
Progressively reveal explanation, evidence or quiz answer with a simple toggle or optional scratch gesture. Offer Reveal button and textual accessibility alternative. Keep the main concept readable and hide only optional details; never gate essential data behind gestures.

### N04 · Spatial clue shelf
For an explicitly playful exploration, place a few distinct objects and optional hidden clues in a compact illustrated scene. Add focusable hotspots, clue counter derived from state, list alternative and reset. No clutter for ordinary productivity interfaces.

### N05 · Swipe card sorting
Present one meaningful candidate at a time; left/right sorting with clear labeled buttons as alternative, immediate undo, visible remaining count, and recap of choices. Do not intercept outer vertical scrolling; no actual deletion or submission on swipe alone.

### N06 · 3D/physics exploration
Small local Canvas/SVG visualization, explicit parameter controls, drag/rotate/pause/reset, explain model assumptions and offer 2D/text fallback. Use inline code only, capped work/frame rate, pause when hidden and obey reduced motion. No external engine/CDN, remote media, or sensor requirement.

### N07 · Sketch-to-prototype
Blank bounded drawing surface, undo/clear, explicit snapshot and preview. Keep ink strokes local and offer non-drawing alternative. Only send explicitly submitted sketch for actual generation through authorized host workflow; do not pretend a mock transform is an AI result.

### N08 · Interactive curve
Use clear units/axes and one main trend, drag or tap a point/brush to inspect existing data, keyboard alternative and reset. For actual data prefer native Chart where sufficient; simulation distinguished from historical data. Never invent measurements, label assumptions and unavailable values. Do not put a model call on every pointer event.
