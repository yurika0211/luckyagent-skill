---
name: openui
description: Use when a free-chat answer is clearer as a table, chart, list, citation, map, choices, a code diff, or an interactive HTML/WebWidget demo or console widget. Read this skill before calling present_ui so the tree uses allowed node types and props.
version: 1.4.2
license: MIT
---

# openui

## When to use

When a free-chat answer is clearer as a table, chart, list, citation, map, a small set of choices, or an interactive logic/media/story/annotation demo or LuckyAgent console widget, call `present_ui` once with a catalog tree. Skip the tool for a plain sentence.

**Code diff default route (Android/Web):** When the user asks to view or compare code changes, git diff, commit/PR changes, or review a patch, use the N12 diff WebWidget by default (read the relevant [agent runtime patterns](references/agent-runtime-patterns.md), then call `present_ui` with a `WebWidget`). The user need not name OpenUI or N12. Show actual retrieved changes, per-file grouping, added/removed line colors covering the complete row width, wrap/raw toggle, and horizontal scrolling without nesting vertical scroll. Do not copy the same diff into Markdown after successful presentation. If the user specifically requests raw text or the client cannot render OpenUI, provide the complete requested text diff; if rendering fails, preserve the evidence in text instead of silently dropping it. A plain explanation or review summary without a request to see code changes need not open a widget.

## Tree Contract & Non-OpenUI Fallback

On a client that renders OpenUI (Android/Web), a tree the tool accepts is already shown. Keep the Markdown answer to the conclusion and facts the tree does not contain. Do not repeat an accepted `Table`, `Chart`, or `List` as a Markdown table, chart, or list with the same rows. `Citation`, `Map`, `Image`, `Svg`, `Markdown`, `Actions`, `Html`, and `WebWidget` nodes do not replace the prose around them.

**Non-OpenUI channel fallback (Telegram / CLI / TUI / Feishu / QQ / WeChat):** Channels that do not render the catalog never show the tree (including `Html` / `WebWidget`). Always inspect the `present_ui` tool result: when it states the channel has no OpenUI, emit the complete Markdown / Mermaid answer, including any tables, step-by-step summaries, or plain-text status/choices.

The tree is a JSON object: `tree_id`, `state`, optional `patch` (boolean, default `false`), and `nodes`. Each node has `id`, `type`, optional `policy`, and `props`. `state` is `complete`, or `waiting_input` when `Actions` or `Html`/`WebWidget` needs user input. Do not invent `Box`, `Row`, `Carousel`, or `AppBlock` as the tree.

Allowed node types and props:

- `Table`: `columns`, `rows`
- `Chart`: `kind`, `series`. `kind` is `bar|line|area|pie|scatter`. `series[].kind` may differ so one chart mixes those kinds; missing or unknown follows the node kind. `pie` cannot mix with cartesian — the client then draws `pie` only. Optional `series[].yAxis` `"right"`. Optional `range` / `brush` crops already present points; dragging does not call the model. When the user applies, they re-ask via `ui_action` with `values.window`, optional `kind`, and optional `start` (brushed mid-span).
- `List`: `items`
- `Actions`: `items` (choices only; a write still goes through the existing approval flow). Optional `variant` / `style` (`"quick_reply"` | `"chip"` | `"card"`), `prompt`, `selected_id`, `single_use` (defaults to `true` so historical turns converge read-only; set `retriggerable: true` if repeatable). A choice emits `ui_action`.
- `Image`: `src`
- `Svg`: `markup`
- `Citation`: `source`
- `Map`: `points`
- `Markdown`: `text`
- `Html` / `WebWidget`: Interactive sandboxed HTML widget (details below). Use for the code diff default route or when free-form local interactivity or live console RPC is needed; continue using `Table`, `Chart`, `List`, and `Map` for standard structured data.

## `Html` / `WebWidget` Sandbox Contract

### Props
- **Body (one required):** `html`, `markup`, `source`, or `content` (compact inline HTML/CSS/JS; keep under 48,000 chars).
- **State & patches:** `initial_state` (canonical JSON object/value; `state` is accepted as an alias), `data_patch` (JSON object for incremental updates).
- **Capabilities & layout:** `allow_external_images` (boolean, defaults to `false`; set `true` only when remote `https://` raster images are needed), `allow_actions` (boolean, defaults to `true`), `height` (optional explicit height), and optional `base_url`. Optional outer `title` and `caption` are normally omitted because the HTML owns its own typography (avoid duplicating headings or subcaptions that the HTML already renders).
- **Incremental updates:** To update a mounted sandbox without reloading the WebView, call `present_ui` with `patch: true`, matching `tree_id` and node `id`, and updated `props.data_patch`; the widget receives it via `window.LuckyOpenUi.onDataPatch(callback)`.

### CSP & Network Rules
- The sandbox enforces `default-src 'none'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' data:; img-src 'self' data: blob:; font-src 'self' data:; media-src 'self' data: blob:; connect-src 'none'; worker-src 'none'; child-src 'none'; form-action 'none'; object-src 'none'; frame-src 'none'; base-uri 'self'`.
- Zero external JS/CSS/font CDNs; inline CSS/JS/SVG only.
- `connect-src 'none'` **forbids** `fetch()`, `XMLHttpRequest`, `WebSocket`, and `EventSource`. All live host reads and mutations MUST go through `await window.LuckyOpenUi.invoke(op, params)` or `window.LuckyOpenUi.sendAction({ action_id, operation, values, payload })`.
- Images inside `Html` / `WebWidget` support `data:`, `blob:`, inline `<svg>`, and same-origin artifacts by default; remote `https://` raster images require `allow_external_images: true` (proxied safely without auth headers or cookies; no remote `image/svg+xml`).

### Theme & Injected CSS Variables
- Theme polarity is exposed via `<html data-theme="light|dark">` AND `window.LuckyOpenUi.getTheme()` (`{ isDark, bg, surface, surfaceAlt, text, textSecondary, textMuted, border, borderStrong, accent, onAccent, accentSoft, clay, onClay, success, warning, danger, info, series }`).
- Injected `:root` CSS variables (use these directly):
  - `--bg`, `--surface`, `--surface-alt`
  - `--text`, `--text-secondary`, `--text-muted`
  - `--border`, `--border-strong`
  - `--accent`, `--on-accent`, `--accent-soft`
  - `--clay`, `--on-clay`
  - `--success`, `--warning`, `--danger`, `--info`
  - Plus `--lucky-*` equivalents for every token above (`--lucky-bg`, `--lucky-surface`, `--lucky-surface-alt`, `--lucky-text`, `--lucky-text-secondary`, `--lucky-text-muted`, `--lucky-border`, `--lucky-border-strong`, `--lucky-accent`, `--lucky-on-accent`, `--lucky-accent-soft`, `--lucky-clay`, `--lucky-on-clay`, `--lucky-success`, `--lucky-warning`, `--lucky-danger`, `--lucky-info`).

### Bridge API (`window.LuckyOpenUi`)
- `getTheme()` — returns current theme token object.
- `canSendAction()` — returns whether `sendAction` is permitted (respects `policy: "readonly"` and `allow_actions`).
- `saveState(state)` / `restoreState()` — client-side JSON persistence (64 KB cap) for local sliders, tabs, filters, and steppers.
- `onDataPatch(callback)` — subscribes to `props.data_patch` updates (replays the latest patch immediately if already delivered).
- `await window.LuckyOpenUi.invoke(op, params)` — allowlisted host RPC for live reads and deterministic console mutations (never blocked by `connect-src 'none'`).
- `window.LuckyOpenUi.sendAction({ action_id, operation, values, payload })` — emits a structured `ui_action` turn (only when user explicitly submits or triggers a deterministic host action; set `policy: "readonly"` or `allow_actions: false` on read-only demos).
- **Executable button contract:** Never generate an unexplained bare `sendAction(...)`, `onclick="sendAction(...)"`, fake link or invented host helper. Always use the fully-qualified `window.LuckyOpenUi.sendAction(...)` API. For a simple set of choices, prefer a native `Actions` node instead of custom HTML. For a button in a genuine WebWidget, use a stable nonempty `action_id`, a `widget_id` that exactly matches the current WebWidget node id (or omit it and let the host bind the current node), and a meaningful `label` or `values`. An omitted `operation` requests a normal model turn; only exact allowlisted deterministic operations may use the existing host operation route. It is not an execution receipt or approval.
- **Tap feedback:** Check `window.LuckyOpenUi.canSendAction()` when present and handle the boolean result of `sendAction`. Show `发送中…` only after true, prevent repeat taps while pending, and on false show a concise retry/read-only status; never pretend a mutation succeeded. Historical, streaming, disconnected, readonly, and in-flight cards may reject actions. Respect that boundary; refresh in a current turn rather than recreating the request or bypassing approval. For example (synthetic node id `demo_card`):

  ```html
  <button type="button" id="choose" onclick="choose()">查看详情</button>
  <p id="status" role="status" aria-live="polite"></p>
  <script>
    function choose(){
      const ui=window.LuckyOpenUi, button=document.getElementById('choose'),
        status=document.getElementById('status');
      if(button.disabled)return;
      if(!ui || typeof ui.sendAction!=='function' ||
         (typeof ui.canSendAction==='function' && !ui.canSendAction())){
        status.textContent='当前卡片无法提交';return;
      }
      const accepted=ui.sendAction({widget_id:'demo_card',action_id:'view_details',label:'查看详情'});
      if(accepted){button.disabled=true;status.textContent='已提交，等待回复';}
      else status.textContent='未提交，请检查连接或重新打开当前卡片';
    }
  </script>
  ```

## Allowlisted `LuckyOpenUi.invoke` & Deterministic `sendAction` Ops

### Read Ops (`await window.LuckyOpenUi.invoke(op, params)`)
- **Terminal / Shell:** `terminal.tasks.list`, `terminal.tasks.output`
- **Logs & Usage:** `logs.query`, `usage.insights`, `sessions.list`
- **Workspace & Deliverables:** `workspace.files`, `workspace.file`, `workspace.locks.list`, `deliverables.list`
- **Tools & Runtime:** `tools.downloads.list`, `models.list`, `config.get`, `skills.list`, `plugins.list`, `gateways.list`, `approvals.list`, `memory.graph`

### Mutation Ops (Allowlisted RPC / Deterministic `sendAction` Operations)
- **Model & Session:** `switchModel`, `setModelEffort`, `compactSession`
- **Runtime Config & Extensions:** `patchRuntimeConfig`, `setPluginEnabled`, `setSkillEnabled`, `startGateway`, `stopGateway`, `resolveApproval`
- **Deliverables:** `downloadDeliverable`, `createDeliverableLink`, `revokeDeliverableLink`, `downloadDeliverableBundle`
- **Terminal & Workspace:** `terminalInput`, `terminalKill`, `lockWorkspacePath`, `unlockWorkspacePath`
- **Managed Tools:** `installToolDownload`, `deleteToolDownload`

## 极简克制与零杂字铁律

- **字号下限**：正文推荐 `14px`，交互按钮与徽标 `>= 13px`，次级说明 `>= 12.5px`；禁止 `9px`–`11px` 蚂蚁小字（SVG 紧凑刻度除外）。
- **零装饰眉标与废话副标题**：禁止无信息量的英文大写眉标（如 `DELIVERABLE`、`LIVE · 500ms`、`LAN · TLS`）和凑数的右侧角标/「请点击下方按钮」类废话提示。
- **零技术噪音外露**：正文与列表禁止裸露内部 ID（`ID dlv-1`、`tr-94b`、`PID 18420`）、Git SHA、原始 MIME、内部配置键名（`runtime.max_tool_steps`、`aestus.auto_commit`）、本机路径或哈希套话（`SHA256 已校验`）；文件类型统一用简明徽标（`PDF`/`APK`/`MD`/`文件`），技术载荷留给状态 JSON 或按需展开的详情抽屉。
- **禁止双重标题与外框套娃**：`Html`/`WebWidget` 自行排版标题时，不要在外层 `props` 重复填 `title`/`caption`；内部使用 `body{margin:0;padding:0;background:transparent}` 避免双层边框与多余边距。
- **图片零 URL/Alt 噪音**：`Image` 节点仅在确实需要人类图注时填 `caption`，禁止把 URL 或 `alt` 铺成图下灰字。

## Clover Editorial Design Rules

- **Warm paper/ink tokens:** Build surfaces with `--bg`, `--surface`, and `--surface-alt`; render copy in `--text`, `--text-secondary`, and `--text-muted`; highlight primary actions with `--accent`/`--on-accent`/`--accent-soft` or `--clay`/`--on-clay`, and states with `--success`, `--warning`, `--danger`, `--info`.
- **Hairline borders:** Prefer `1px solid var(--border)` (`var(--border-strong)` for focus/active dividers) over heavy shadows or nested outer card frames.
- **Tabular numerals:** Set `font-variant-numeric: tabular-nums` on all counters, metrics, costs, durations, timestamps, and IDs.
- **Accessible tap targets:** Ensure every interactive button, chip, toggle, and row control has `min-height: 40px` (and `min-width: 40px` for icon buttons).
- **No cartoon emojis:** Never use cartoon/Unicode emojis in UI chrome; use clean inline `<svg>` icons (`stroke="currentColor"`, `1.5px` stroke) or concise text badges.
- **Inline-first compact height:** Never wrap widgets in `100vh`/`100dvh` containers or heavy outer borders; keep initial layout compact so it embeds cleanly on narrow mobile screens (use `height` prop only when a fixed viewport is explicitly required).
- **No nested vertical scroll boxes:** Inside inline `Html` / `WebWidget` cards, never create fixed-height `overflow-y: auto` / `overflow-y: scroll` / `max-height` internal vertical scroll containers; let the widget expand to its natural height so it flows seamlessly with the chat history (use tabs, pagination, or inline expand/collapse for long lists; horizontal `overflow-x: auto` for wide tables/code remains allowed).

## WebWidget UI quality gate (apply before emitting)

- **One focus per viewport.** Identify the user's decision or action, show its primary result or affordance first, and keep supporting facts secondary. Do not turn every metric into a same-size card. Use content-driven sections, meaningful whitespace (small within a group, larger between groups), and natural alignment to make relationships obvious.
- **Let layout and visuals carry meaning.** Use comparisons, timelines, opposing columns, proper charts, diagrams, inline SVG, or selected controls only when they communicate the relationship faster than text. Do not add illustration, badges, icons, or charts just for decoration. Keep concise text labels for unfamiliar icons, accessible names and non-color status cues.
- **Visible choices and honest states.** Prefer a small set of selectable rows/cards or controls with a clearly visible selected/disabled/loading state and a single primary action; avoid a redundant explanation of what the controls already show. Use contextual, factual copy. Never invent percentages, counts, testimonials, health status, timestamps, or sources; user-requested synthetic/demo data must be clearly labeled. Show unavailable values as unavailable.
- **Clover style, not a generic dashboard.** Use injected theme tokens, purposeful typography and surface grouping; use modest corner radii for panels (about 6–12 px where appropriate), flat surfaces, hairlines and meaningful color. Avoid decorative gradients, glow, box shadows, and repetitive badges. Semantic chart fills or state/selection colors are valid; preserve branded/reference-specific styling when requested.
- **Compact and mobile-first.** Avoid duplicate titles/captions and container-within-container cards. Use flexible widths, wrapping for normal text, and deliberate horizontal overflow for data or raw code (including full-width diff row backgrounds). Preserve inline chat vertical scrolling, 40 px minimum tap targets, and meaningful details the user explicitly asks for; use an expandable details section instead of hiding necessary evidence.
- **Use references intelligently.** If the user supplies a UI reference, derive its spacing, type scale, hierarchy, and color roles, not its unrelated content. If no reference exists, follow the existing Clover style. Before calling present_ui, silently check: primary focus, no repeated explanatory copy, no decorative chrome, no invented facts, narrow-screen layout, exact bridge API calls, explicit submit feedback, and usable/authorized interactions. Fix failures in the widget; do not add a checklist to the visible UI. Prefer native catalog nodes for ordinary structured data; use WebWidget for the code diff default route or when custom layout or local interaction adds value.

## Choose a reusable WebWidget pattern
For requests to view code changes, select N12 by the code diff default route above; otherwise use the appropriate native catalog node first. A custom widget is justified by meaningful composition, direct manipulation, local simulation or host-backed interaction. Match the user's job and read **only the relevant reference** using the normal file-reading tool, relative to this installed Skill directory (not the user's working directory):
- [Experience and editorial patterns](references/experience-patterns.md): E01–E07, N01–N08; teaching, audio interaction, games/story, rule simulation, annotation, magazine wrapping + linked highlights, live text, compass, reveal, spatial search, swipe sorting, physics, sketch and curves.
- [Agent runtime patterns](references/agent-runtime-patterns.md): N09–N15; sessions, context, Cron, diff/conflict/confirmation, shell, model router, effort/autonomy.
- [Operations and asset patterns](references/operations-patterns.md): N16–N24; usage, config, memory graph, extensions, gateways, downloads, file delivery, workspace, logs.
If references cannot be read, use the quality gate and the current sandbox contract rather than inventing a capability. Pick one primary pattern, optionally one supporting layout, and avoid loading all three references for a simple task. Preserve real data/authorization boundaries, label explicit synthetic examples and apply the visual quality gate before emitting.

## Console Widget Pattern Recipes

1. **Shell Monitor:** Poll or refresh with `terminal.tasks.list` + `terminal.tasks.output`; send stdin via `terminalInput` and terminate hung processes via `terminalKill` with inline confirmation.
2. **Runtime Logs:** Query structured entries via `logs.query` with level/source chips and monospace `tabular-nums` timestamps; keep filtering client-side via `saveState()` where possible.
3. **Usage Review:** Fetch token/cost breakdown via `usage.insights` and active threads via `sessions.list`; offer `compactSession` with clear confirmation when context nears limit.
4. **Config Hot-Swap:** Load snapshot via `config.get`, `plugins.list`, `skills.list`, `gateways.list`; apply diffs via `patchRuntimeConfig`, toggle extensions via `setPluginEnabled` / `setSkillEnabled`, and manage channels via `startGateway` / `stopGateway`.
5. **Model Router:** List available providers/models via `models.list`; switch active model with `switchModel` and reasoning level with `setModelEffort`.
6. **Managed Tool Downloads:** Inspect binaries/runtimes via `tools.downloads.list`; trigger `installToolDownload` or cleanup via `deleteToolDownload` with progress/status badges.
7. **Interactive File Delivery:** List artifacts via `deliverables.list`; trigger `downloadDeliverable` / `downloadDeliverableBundle`, or mint/expire share URLs with `createDeliverableLink` and `revokeDeliverableLink`.
8. **Workspace Browser & Read-Only Locks:** Browse trees/previews via `workspace.files` and `workspace.file`; inspect protected paths via `workspace.locks.list` and toggle protection with `lockWorkspacePath` / `unlockWorkspacePath`.
