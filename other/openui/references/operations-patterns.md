# WebWidget operations, insight and asset patterns

Use actual host data via allowlisted LuckyOpenUi.invoke and explicit, authorized mutations through documented bridge/actions. A preview is not proof of real state. Preserve selection across data patches, bound refresh/work, do not poll background widgets.

### N16 · Usage retrospective
One meaningful primary metric plus trend and concise interpretation; separate cached, uncached, output, request count, cost and estimate labels. Use usage.insights and sessions.list. Do not invent comparisons or equate total cached tokens with billable consumption.

### N17 · Config hot-swap
Read snapshot through config.get; group related fields, show before/after diff and explicit apply, verify result afterwards. Use patchRuntimeConfig and approved extension/channel controls; never reveal secrets or proceed on stale/unknown state. Keep rollback information in details.

### N18 · Memory graph probe
Focus graph around selected node; show relation type, provenance, dates and evidence on demand, accessible list view, bounded graph expansion. Read memory.graph. Pin/forget are only draft choices unless a real authorized operation is available; don't treat semantic scores as truth.

### N19 · Skill/plugin matrix
Use skills.list/plugins.list; group by capabilities, show actual enabled/disabled and permission state, schema sizes only if measured. setSkillEnabled/setPluginEnabled require explicit intent and actual post-check; preserve prior denials and never conflate hidden/internal with disabled.

### N20 · Gateway/device topology
Simple connection diagram with distinct healthy, unknown and failed states; last checked and per-hop latency only when measured. Use gateways.list and actual connections, show an accessible compact list. startGateway/stopGateway require explicit selection and usual approvals. Never equate offline UI with device power-off.

### N21 · Managed tools/downloads and output box
Use tools.downloads.list, deliverables.list; group in progress/ready/error, file type and real artifact size. installToolDownload/deleteToolDownload and downloadDeliverable through documented host operations, separately confirm actual install/deletion when required. Don't fabricate percentages or call a URL ready before checking.

### N22 · File selection/delivery
Choose files using visible selection and total size, primary delivery action with explicit destination, progressive details for metadata and transfer status. Use deliverables.list and validated download/link/bundle operations. Creating or revoking share links follows actual authorization and scope; never expose credentials or unsupported arbitrary paths.

### N23 · Workspace file browser and read-only locks
Breadcrumb/tree with focused preview; restrict to authorized roots, dynamic rows and inline expansion. Use workspace.files, workspace.file and workspace.locks.list. Explicit lock/unlock with actual host response; never silently read unrelated files or imply protection not applied. If adding context is unsupported, send normal user-approved request rather than fake mutation.

### N24 · Runtime log console
Use logs.query with time/source/level filters, meaningful severity colors and actual timestamps. Default to latest bounded slice; expand one selected trace on demand, sanitize as data and hide/redact secrets. Preserve scroll position and avoid repeated entire-log rendering. Do not invent correlation IDs or summarize a failure as confirmed without evidence.
