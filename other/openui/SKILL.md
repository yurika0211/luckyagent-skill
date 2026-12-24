---
name: openui
description: Use when a free-chat answer is clearer as a table, chart, list, citation, map, choices, or an interactive HTML/WebWidget demo. Read this skill before calling present_ui so the tree uses allowed node types and props.
version: 1.1.0
license: MIT
---

# openui

## When to use

When a free-chat answer is clearer as a table, chart, list, citation, map, a small set of choices, or an interactive logic/media/story/annotation demo, call `present_ui` once with a catalog tree. Skip the tool for a plain sentence.

## Rules

On a client that renders OpenUI, a tree the tool accepts is already shown. Keep the Markdown answer to the conclusion and facts the tree does not contain. Do not repeat an accepted `Table`, `Chart`, or `List` as a Markdown table, chart, or list with the same rows. `Citation`, `Map`, `Image`, `Svg`, `Markdown`, `Actions`, `Html`, and `WebWidget` nodes do not replace the prose around them.

Telegram, CLI, TUI, and any channel that does not render the catalog never shows the tree (including `Html` / `WebWidget`). Those channels still need the full Markdown / Mermaid answer, including any tables or step-by-step summaries. The tool result says which case this call is.

The tree is a JSON object: `tree_id`, `state`, optional `patch` (boolean, default `false`), and `nodes`. Each node has `id`, `type`, optional `policy`, and `props`. Allowed types and props:

- `Table`: `columns`, `rows`
- `Chart`: `kind`, `series`. `kind` is `bar|line|area|pie|scatter`. `series[].kind` may differ so one chart mixes those kinds; missing or Chinese/unknown follows the node kind. `pie` cannot mix with cartesian — the client then draws `pie` only. Optional `series[].yAxis` `"right"`. Optional `range` / `brush` crops already present points; dragging does not call the model. When the user applies, they re-ask via `ui_action` with `values.window`, optional `kind`, and optional `start` (brushed mid-span).
- `List`: `items`
- `Actions`: `items` (choices only; a write still goes through the existing approval flow). Optional `variant` / `style` (`"quick_reply"` | `"chip"` | `"card"`), `prompt`, `selected_id`, `single_use` (defaults to `true` so historical turns converge read-only; set `retriggerable: true` if repeatable). A choice emits `ui_action`.
- `Image`: `src`
- `Svg`: `markup`
- `Citation`: `source`
- `Map`: `points`
- `Markdown`: `text`
- `Html` / `WebWidget`: `html` (or `markup` / `source` / `content`), optional `title`, `caption`, `base_url`, `allow_external_images` (defaults to `true`), `state` (initial JSON state), and `data_patch` (JSON object for incremental updates).
  - **Self-contained only**: Zero external JS/CSS/font CDNs (`connect-src 'none'`; inline CSS/JS/SVG only). Keep source compact (under 48,000 chars for inline rendering).
  - **Images inside `Html`/`WebWidget`**: Supports `data:`, `blob:`, inline `<svg>`, same-origin artifacts, and public `https://` raster images (proxied safely without auth headers or cookies; no `image/svg+xml` over remote `https://`).
  - **Editorial layout & theme**: Use injected CSS variables (`--clover-bg`, `--clover-surface`, `--clover-text`, `--clover-accent`, `--ion-surface`, `--ion-raised`, `--ion-header`, `--ion-line`, `--ion-text`, `--ion-clay`, etc.) and `[data-theme="light|dark"]`. Avoid fixed `100vh` wrappers or heavy redundant outer card borders so the widget integrates cleanly on narrow mobile screens.
  - **Local interaction & bridge**: Keep step-by-step/slider/game/local inspection interactions purely client-side using `window.LuckyOpenUi.saveState(jsonOrObj)` and `window.LuckyOpenUi.restoreState()`. Only emit a server turn when the user explicitly submits via `window.LuckyOpenUi.sendAction({ action_id, operation, values, payload })` (triggers `ui_action`; set `policy: "readonly"` on read-only demos).
  - **Incremental updates**: To update an existing mounted sandbox without reloading the WebView, call `present_ui` with `patch: true`, matching `tree_id` and node `id`, and updated `props.data_patch`; the widget receives it via `window.LuckyOpenUi.onDataPatch(callback)`.
  - Use `Html` / `WebWidget` only when free-form local interactivity is needed (teaching steppers, audio pads, mini-games, branching fiction, dynamic rule pipelines, image region annotation); continue using `Table`, `Chart`, `List`, and `Map` for standard structured data.

`state` is `complete`, or `waiting_input` when `Actions` or `Html`/`WebWidget` needs user input. Do not invent `Box`, `Row`, `Carousel`, or `AppBlock` as the tree.
