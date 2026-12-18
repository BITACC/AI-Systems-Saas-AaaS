---
name: app-ui-ux
description: Establish a real design system, component architecture and high-craft user experience before building or restyling screens.
---

# Design the product interface systematically

Treat UI/UX as a first-class engineering deliverable, not an afterthought glued onto backend endpoints.

## 1. Foundations before screens
1. Define or import a single source of truth for **design tokens**: surface hierarchy (canvas, elevated, hover), hairline borders, semantic status colors, typography ramp (display, heading, body, tabular monospace for metrics), spacing scale and corner radii. Support light and dark modes through semantic aliases, never hardcoded hex values scattered across views.
2. Specify the **component inventory** (buttons, inputs, badges, cards, drawers, modals, tables, navigation, charts) and map each repeated pattern to one reusable component. Use crisp vector icons (SVG / icon library) rather than system emojis, and real charting components rather than ad-hoc CSS bars.

## 2. Complete interaction states
For every critical screen or flow, explicitly specify:
- **Default populated state** using realistic domain data (never lorem ipsum).
- **Loading state** (skeletons or progressive indicators) and **empty state** with a clear primary action.
- **Error and denied-access states** that explain what happened and how to recover without leaking internals.
- **Responsive & keyboard behavior**: focus rings, logical tab order, WCAG AA contrast and mobile/tablet breakpoints.

## 3. Agent-as-a-Service (AaaS) UX patterns (when applicable)
When the product includes autonomous AI agents, center the interface on **delegation, visibility and control** rather than raw database tables:
- **Approval Inbox:** Present proposed external actions (emails, quotes, posts, state mutations) with clear diff/preview and **Approve / Edit / Reject** controls.
- **Agent Run Timeline:** Show what the agent read, which tools it invoked, guardrail checks passed/blocked, latency and cost.
- **Bounded Autonomy Controls:** Surface per-agent mode (`Read-only`, `Draft + Approve`, `Auto within cap`) and an obvious pause/kill switch.

## 4. Handoff and verification
Record the Figma/Stitch URL or token file path, component list and visual acceptance checks in the capability work record. Verify the rendered UI in a real browser at desktop and mobile viewports before sign-off.
