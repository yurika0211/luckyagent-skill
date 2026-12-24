# luckyagent-skill

Community skills and reusable workflows for [LuckyAgent](https://github.com/yurika0211/lucky-agent) users.

## What this project is

Focused, reusable `SKILL.md` workflows that help LuckyAgent complete practical tasks more reliably. Each skill is self-contained and MIT-licensed unless a skill directory says otherwise.

## Skills

### Herdr

Three skills, three roles. Do not install `herdr/` as one skill. Herdr's own terminal skill comes from `herdr --skill`, not this repo.

- [`orchestrator-herdr`](./herdr/orchestrator-herdr) — Personal agent only. Owns `plan pool`, starts `xp-plan-*`, relays the planner report. Does not start workers.
- [`planner-herdr`](./herdr/planner-herdr) — A planner (`xp-plan-*`) only. Owns `dev pool`, `review pool`, and `docs pool`.
- [`herdr-dispatch`](./herdr/herdr-dispatch) — Fixed product roster (LuckyAgent w6: pi / grok). Not the expert pool.

### Figma (Figma Developer Terms)
Source: [openai/skills](https://github.com/openai/skills) curated set. Requires Figma MCP / `use_figma`. Each skill directory has its own `LICENSE.TXT` (not MIT).
- [`figma`](./figma/figma) — Figma MCP entry: design context, screenshots, assets → code
- [`figma-use`](./figma/figma-use) — Mandatory prep before every `use_figma` call
- [`figma-implement-design`](./figma/figma-implement-design) — Figma → production UI with visual parity
- [`figma-generate-design`](./figma/figma-generate-design) — App/page layout → Figma
- [`figma-generate-library`](./figma/figma-generate-library) — Codebase → Figma design system / library
- [`figma-create-new-file`](./figma/figma-create-new-file) — Create a blank Figma/FigJam file
- [`figma-create-design-system-rules`](./figma/figma-create-design-system-rules) — Generate project design-system rules
- [`figma-code-connect-components`](./figma/figma-code-connect-components) — Map Figma components to code (Code Connect)

### Design / UI
- [`better-ui`](./better-ui/better-ui) — Visual polish, motion, icons, surfaces
- [`better-layout`](./better-ui/better-layout) — Spacing, grouping, responsive structure
- [`better-colors`](./better-ui/better-colors) — Tokens, contrast, palettes
- [`better-typography`](./better-ui/better-typography) — Type scale and readability
- [`better-accessibility`](./better-ui/better-accessibility) — Keyboard, focus, ARIA minima
- [`better-writing`](./better-ui/better-writing) — UX microcopy
- [`better-interface`](./better-ui/better-interface) — Full interface review orchestrator

### Office documents
- [`docx`](./office/docx) — Word documents
- [`pdf`](./office/pdf) — PDF read/create/merge/split
- [`pptx`](./office/pptx) — Slides / decks
- [`xlsx`](./office/xlsx) — Spreadsheets and CSV cleanup

### Knowledge & notes
- [`obsidian-markdown`](./obsidian/obsidian-markdown) — Obsidian Flavored Markdown (wikilinks, embeds, callouts, properties) + references
- [`obsidian-cli`](./obsidian/obsidian-cli) — Official Obsidian CLI workflows, including plugin and theme development
- [`obsidian-bases`](./obsidian/obsidian-bases) — Obsidian Bases (`.base`) with functions reference
- [`obsidian-headless`](./obsidian/obsidian-headless) — Obsidian Sync and Publish from the CLI (`ob`), no desktop app
- [`json-canvas`](./obsidian/json-canvas) — JSON Canvas (`.canvas`) nodes, edges, groups + examples
- [`knap`](./obsidian/knap) — Render Markdown templates from JSON/CSV data, batch generation

Source: [obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills) (official Obsidian plugin, synced 2026-11-20)
- [`find-docs`](./knowledge/find-docs) — Current library/framework docs before coding
- [`defuddle`](./knowledge/defuddle) — Clean URL → Markdown extraction
- [`plain-speak`](./knowledge/plain-speak) — Plain Chinese, locked glossary translations, explain new terms from local SQLite frequency

### Engineering loop
Source: [mattpocock/skills](https://github.com/mattpocock/skills) (MIT, synced 2026-11-20). Only the portable skills are vendored; the issue-tracker flow (`to-spec`, `to-tickets`, `triage`, `wayfinder`, ...) needs `setup-matt-pocock-skills` and is omitted.
- [`tdd`](./engineering/tdd) — Red → green loop, seams, what a good test is, mocking rules
- [`pr`](./engineering/pr) — PR body template: summary, evidence, review guide
- [`research`](./engineering/research) — Delegate primary-source research to a background agent, write cited notes
- [`handoff`](./engineering/handoff) — Compact a session into a handoff doc for the next agent
- [`writing-for-agents`](./engineering/writing-for-agents) — Writing skills, `AGENTS.md`, `CLAUDE.md`; context pointers and skill mechanics

### Practice & self-improvement
- [`practice-rsi`](./engineering/practice-rsi) — Turn the user's corrections, confirmed practices, and cross-task patterns into verifiable rules, write them back to the right skill, and keep the loop closed (capture → distill → evolve → verify → audit)

### LuckyAgent plugin development
- [`luckyagent-plugin`](./engineering/luckyagent-plugin) — Build a plugin end to end: pick the payload shape, write `plugin.json`, implement a zero-dependency stdio MCP server, wire OAuth or API keys, add an offline test harness, validate → install → ship. Includes the manifest schema, server skeleton, credential flows and the pitfalls (`--path` does not exist, `command: "node"` fails, install needs a restart).

### Review
- [`review-agent`](./review/review-agent) — Read-only, defect-first review of a code change
- [`security-review`](./review/security-review) — Auth, JWT, OAuth, IDOR, and secret-handling audit
- [`owasp`](./review/owasp) — OWASP 2021 Top 10 audit with file-level findings
- [`secure`](./review/secure) — Full-stack security posture score
- [`preflight`](./review/preflight) — Read-only pre-deploy gate: build, tests, secrets, status
- [`bug-triage`](./review/bug-triage) — Rank bugs and issues with reproduction evidence
- [`root-cause`](./review/root-cause) — Hypothesis-driven debugging to a proven cause

### Other
- [`find-nearby`](./other/find-nearby) — Nearby places via OpenStreetMap
- [`karpathy-ponytail`](./other/karpathy-ponytail) — Coding behavior guidelines
- [`imagegen`](./other/imagegen) — Raster image generation/editing via LuckyAgent
- [`aoci-code`](./other/aoci-code) — AOCI-CODE CLI/MCP workflows: init+scan, Overview, maintain Whole-Index
- [`plan-me`](./other/plan-me) — Structure and stress-test a plan across eight decision dimensions before implementation
- [`openui`](./other/openui) — Intelligent UI / present_ui 的节点规则。调用 present_ui 前先读这个 skill。
- [`qqnt-chat-extract`](./other/qqnt-chat-extract) — Read QQNT (Windows QQ 9.x) local chat history offline: locate `nt_msg.db`, recover the SQLCipher key from `QQ.exe` memory, decrypt, export one chat to txt. Authorized/own-account use only.

## Skill layout

Group folders (`herdr/`, `figma/`, `better-ui/`, `office/`, `obsidian/`, `review/`, `knowledge/`, `other/`) are repo organization only. LuckyAgent still expects `<skillsDir>/<skill-name>/SKILL.md` at install time (flatten or copy the inner skill dir).

```text
skill-name/
├── SKILL.md          # required
├── agents/           # optional UI metadata
├── references/       # optional deep docs
├── scripts/          # optional helpers
└── assets/           # optional assets
```

## Contributing

1. Keep one coherent capability per skill.
2. Document when to use / when not to use.
3. No secrets, credentials, or machine-specific paths.
4. Prefer concise `SKILL.md`; put long reference material in `references/`.
5. Open a PR with a short rationale.

## License

MIT for this repository’s original content. See [LICENSE](LICENSE).

Individual skill directories may carry a different license (for example the Figma set uses the [Figma Developer Terms](https://www.figma.com/legal/developer-terms/)). Always check the skill’s own `LICENSE` / `LICENSE.TXT` before redistributing.
