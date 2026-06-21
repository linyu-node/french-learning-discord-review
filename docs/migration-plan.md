# French Learning Migration Plan

Date: 2026-06-09
Status: Draft

## Goal

Create a dedicated `french-learning` agent for the French Learning project that owns planning and future operations for Duolingo French review, without breaking the currently working lightweight Telegram review flow.

## Existing State

Facts:
- A working lightweight workflow already exists at `~/.openclaw/workspace/automation/duolingo-review`.
- The live screenshot source folder is `~/Pictures/Duolingo-French-Review`.
- The current workflow already performs random image selection, short-term repeat avoidance, Telegram sending, and send-history recording.
- Current schedule evidence exists at `~/Library/LaunchAgents/ai.openclaw.duolingo-french-review.plist`.

Assumptions:
- The user wants the new agent to own project memory and future planning first, before any automation rewrite.
- The existing lightweight automation should be treated as the operational baseline unless a clear reason emerges to replace it.

Implications:
- Phase 1 should migrate project ownership and documentation, not runtime behavior.

## Phase 1: Agent Bootstrap

1. Create `french-learning` agent and dedicated workspace.
2. Create agent-local memory and planning surfaces:
   - `AGENTS.md`
   - `MEMORY.md`
   - `WORKLIST.md`
   - `state/project-state.json`
3. Document the current operating baseline and installed capabilities.
4. Do not change OCR, TTS, database, classification, or image-folder layout.

## Phase 2: Ownership Decision

Two safe options exist:

- Option A: Keep the existing `automation/duolingo-review` directory as the live runtime path and let `french-learning` manage it conceptually.
- Option B: Add a thin agent-owned wrapper or docs layer while still reusing the existing runtime code and state file.

Recommended first:
- Option A, because it preserves the working schedule and existing send-history continuity.

## Deferred Work

Not in the current phase:
- OCR extraction
- vocabulary/phrase parsing
- French TTS generation
- database design
- metadata tagging or image classification
- moving the screenshot archive

## Migration Boundary

- No live automation move in this phase
- No state-file relocation in this phase
- No path rewrites in this phase
- No launchd changes in this phase
