# WebWidget agent runtime patterns

All live reads must use the Skill's actual allowlisted host bridge. Local preview may use clearly labeled synthetic examples only when requested. Unsupported operations remain read-only or become an explicit ordinary Agent request under normal authorization; never fake an API or permission. No polling when hidden/unmounted; coalesce data patches and preserve chat scroll.

### N09 · Multi-session monitoring
Lead with active/blocked sessions and last updated status; list sessions compactly, expand relevant task evidence on demand. Use sessions.list and actual terminal tasks where relevant; if child-agent state is not exposed, say unknown. Do not claim a task finished from elapsed time.

### N10 · Context organization
Show a budget breakdown as a simple timeline or list, protected items and selected scope. Use usage.insights, sessions.list, workspace.locks.list and approved lockWorkspacePath/unlockWorkspacePath; compactSession only after explicit user intent/normal confirmation. Distinguish tool shaping from conversation compaction, estimates from billing. Preserve pending instructions and no fake percentage.

### N11 · Circular schedule / Cron
Clock or timeline gives visual schedule; text fields for time, days, zone, next-run preview; accessible input alternatives. Compute draft schedule locally. Scheduling is not in the default widget mutation allowlist: request normal Agent workflow on explicit submit, or remain a preview. Do not claim automatic creation before host confirmation.

### N12 · Diff, hold-to-confirm and memory conflict
Per-file unified diff, full-width red/green rows even in raw horizontal mode, wrap toggle, accessible explicit confirmation for irreversible operations. A long-press is only a visual control, never a replacement for approval. Show conflicting memory claims with provenance/time side by side; use memory.graph for read-only evidence, request normal authorized pin/forget or mutation rather than fabricated RPC. Preserve unresolved conflict if no decision.

### N13 · Background shell monitor
Terminal tasks list/output as primary view, bounded output and refresh; show actual task state and pending input. Existing terminal.tasks.list and terminal.tasks.output reads, terminalInput/terminalKill only for the selected task and clearly confirmed operations. Avoid uncontrolled polling, render plain text safely and preserve selection.

### N14 · Model router
Show current provider/model separately from candidate options. Use models.list; explicit selection via switchModel, setModelEffort, then refresh to verify actual applied state. Show errors and unknown availability; no fake benchmark or hidden costs.

### N15 · Model effort and autonomy throttle
Two-dimensional control with accessible individual selectors, explicit explanation of discrete effort values and approval policy. Draft selection first and verify allowed settings after apply via documented model/config APIs. UI movement does not change permissions; never grant autonomy, weaken approval or claim a setting not supported by the host. Use ordinary approved workflow for unavailable actions.
