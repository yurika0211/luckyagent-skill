---
name: disciplined-delivery
description: >-
  Anti-drift engineering delivery loop combining explainability-first alignment,
  strict scope/worktree isolation, read-only source verification, and real
  end-to-end acceptance gates.
---

# Disciplined Delivery

A practical delivery workflow for single-repo iterations and multi-repo consolidation. It prevents branch drift, unverified assumptions, and fake green checks by enforcing read-only alignment before edits, strict negative constraints during execution, and real runtime evidence at completion.

## When to Use

- Multi-repo or multi-PR consolidation where duplicate implementations or dependency drift exist.
- Daily feature/bugfix loops that move from status check → issue → checklist → runnable local build/E2E verification.
- Re-aligning an implementation that drifted from the intended user experience.
- Delegating scoped tasks to subagents or isolated git worktrees.

## When Not to Use

- Trivial one-line edits or pure Q&A with no repo/runtime side effects.
- Initial greenfield brainstorming before any codebase or architecture exists (use `plan-me` instead).

---

## Core Red Lines

1. **Real acceptance over vanity metrics**: Never treat PR counts, closed issues, or written reports as completion. Require runnable artifacts and observed runtime evidence (logs, API responses, resource/token budgets, UI/client behavior).
2. **No lowered bars**: Never skip failing tests, relax assertions, mock away the target under test during E2E, or raise budget/timeout caps to hide a defect.
3. **Incremental forward progress**: When resuming from prior audits or handoffs, verify against current remote/worktree state and continue—do not repeat full audits from scratch.
4. **Explicit authorization boundaries**: Never close PRs, merge to default branches, or force-push without explicit user authorization.

---

## Three Operating Modes

### Mode 1: Explainability-First Alignment (Read-Only)

Use before modifying unfamiliar or drifted systems, or when the user asks to audit direction.

- **Strict read-only**: Do not edit code, open PRs, or close issues.
- **Trace the user path**: Start from the target end-user experience and trace the actual call chain, state transitions, and ownership in source code.
- **Cite exact evidence**: Every finding or conflict must reference exact `file:line` locations.
- **Visualize before coding**: Output a concise Mermaid state/sequence diagram or step-by-step flow to confirm shared understanding before switching to implementation.

### Mode 2: Short-Loop Daily Delivery

Use for focused bugfixes, wiring, and local verification.

1. **Inspect runtime**: Check active processes, listening ports, tunnels/proxies, and current build/version.
2. **Locate & file**: Confirm the gap in code, open an issue if requested, and echo the issue body for review.
3. **Checklist gate**: Present a `- [ ]` task checklist; wait for confirmation before editing when scope is non-trivial.
4. **Build & deploy locally**: Apply minimal diffs, rebuild the runnable artifact (binary, server, or debug client package), and restart the local service/tunnel.
5. **Reproducible test guide**: Provide concrete, step-by-step E2E verification instructions and observed results.

### Mode 3: Isolated Delegation & Multi-Repo Consolidation

Use when orchestrating parallel work or converging multiple PRs/repos.

- **Scope lock & negative constraints**: Every delegated task must state:
  - *Allowed scope*: exact directory or `git worktree`.
  - *Forbidden actions*: do not touch other directories, switch branches, commit, push, or invent unrequested features; report `"not found"` if a defect does not exist.
- **Role separation**:
  - *Planner*: reads source and writes the plan/checklist; does not edit product code.
  - *Reviewer*: read-only; returns `PASS` or `FAIL` with `file:line` citations.
  - *Executor*: implements only inside its assigned worktree/directory.
- **Single main PR**: Pick one canonical PR per topic, migrate unique valid changes from duplicates, and only close superseded PRs after authorization.
- **Topological integration**: Merge, tag, and bump downstream dependencies in dependency order (e.g., base libraries → orchestrator → runtime/app), verifying build, unit tests, and race checks at each step.

---

## Knowledge & Dual-Audience Handoff

When a task concludes:
- Record architecture decisions, capability boundaries, and verified test cases in project notes/docs.
- When user-facing behavior changes, provide both a **developer/boundary note** (architecture, limits, invariants) and a **user-facing guide** (how to configure, trigger, and verify).
