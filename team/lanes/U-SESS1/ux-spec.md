# UX/UI Specification: SecOps & Release Cockpit (`U-SESS1` / `BUILD-01`)

## 1. Scope and Contract Summary

| Property | Specification |
| --- | --- |
| Unit / Task | `U-SESS1` / `BUILD-01` (`SecOps & Release Cockpit`) |
| UI Resource URI | `ui://gia-ops-cockpit/app.html` |
| MIME Type | `text/html;profile=mcp-app` |
| Target Carrier | `ops_cockpit_ui.html` (`<=85` effective non-empty lines) |
| Host Entrypoints | `aux_pane`, `global`, and inline chat tool results |
| Empty Input Rule | Tool accepts `{}` and returns a complete default snapshot |
| Accessibility Bar | `WCAG 2.2 AAA` contrast (`>=7:1`), `INV-03` presbyopia floor (`>=14px`) |

- Register `ontoolinput`, `ontoolresult`, `ontoolcancelled`, and `onhostcontextchanged` before calling `app.connect()`.
- Hydrate initial theme and token variables immediately from `app.getHostContext()`.
- Persist no client state in `localStorage` or cookies because view origins are ephemeral.

## 2. Multi-Surface Responsive Layout

| Surface | Viewport Width | Grid Layout | Capability Gating |
| --- | --- | --- | --- |
| `aux_pane` | `>=320px` side drawer | Single column stack below `640px` | Show `Open queue.md` and `Attach Gate Context` when supported |
| `global` | `>=640px` full-page sidebar | Two-column panel grid (`minmax(0, 1fr)`) | Hide `Attach Gate Context` when `updateModelContext` is absent |
| Inline chat | `320px..800px` frame | Single column stack below `640px` | Respect host `containerDimensions.maxHeight` |

- Enforce `overflow-x: clip` on `html, body` and `min-width: 0` on all grid children.
- Apply `overflow-wrap: anywhere` on `-DryRun` command previews, digests, and repository paths.
- Keep `max-inline-size: none` inside metric and blackboard cards so dense values use full card width.
- Set `_meta["com.google.antigravity/ui"]` `scrollable: true` or omit `hideFloatingComposer` when no bottom dock exists.

## 3. Typography, Presbyopia Clarity, and SEP-1865 Token Mapping

### 3.1 Typography and Interaction Rules

| Control or Element | Minimum Size | Line Height / Spacing | Focus & Motion Rule |
| --- | --- | --- | --- |
| Body copy & metrics | `>=16px` (`1rem`) | `line-height: 1.5` | Tabular numerals (`font-variant-numeric: tabular-nums`) |
| Badges, table headers, hints | `>=14px` (`0.875rem`) | `line-height: 1.4` | Hard `14px` floor; zero text smaller than `14px` |
| Buttons, `<select>`, links | `>=44x44px` (`2.75rem`) | `gap >= 8px` (`0.5rem`) | `outline: 3px solid var(--ring)` with `2px` offset on `:focus-visible` |
| Transitions | `0ms` when reduced | Instant state swap | `@media (prefers-reduced-motion: reduce)` disables animations |

### 3.2 SEP-1865 `styles.variables` Mapping and AAA Fallback Palette

Declare `color-scheme: light dark;` on `:root` and update via `applyDocumentTheme` and `applyHostStyleVariables`.

| Host Variable (`styles.variables`) | App Custom Property | Light AAA Fallback | Dark AAA Fallback | Contrast vs Surface |
| --- | --- | --- | --- | --- |
| `--color-background-primary` | `--bg-1` | `#ffffff` | `#0b0f14` | Primary canvas |
| `--color-background-secondary` | `--bg-2` | `#f8fafc` | `#141a22` | Card surface |
| `--color-background-tertiary` | `--bg-3` | `#eef2f6` | `#1c2430` | Input / header strip |
| `--color-text-primary` | `--fg-1` | `#0f172a` | `#f8fafc` | `>=13.8:1` vs `--bg-1..3` |
| `--color-text-secondary` | `--fg-2` | `#334155` | `#cbd5e1` | `>=8.8:1` vs `--bg-1..3` |
| `--color-border-primary` | `--bd` | `#475569` | `#8fa3bf` | `>=4.5:1` UI boundary |
| `--color-ring-primary` | `--ring` | `#0c4a6e` | `#7dd3fc` | `>=7.0:1` focus indicator |
| `--color-text-success` | `--ok` | `#14532d` | `#6ee7b7` | `>=8.9:1` vs `--bg-1..3` |
| `--color-text-warning` | `--warn` | `#713f12` | `#fcd34d` | `>=7.9:1` vs `--bg-1..3` |
| `--color-text-danger` | `--bad` | `#7f1d1d` | `#fca5a5` | `>=7.8:1` vs `--bg-1..3` |
| `--font-sans` | `--font` | `system-ui, sans-serif` | `system-ui, sans-serif` | Host sans-serif stack |

- Bind every property with `var(--color-..., light-dark(<light>, <dark>))` so missing host tokens still meet AAA contrast.
- Re-apply `applyDocumentTheme(ctx.theme)` and `applyHostStyleVariables(ctx.styles.variables)` on `ui/notifications/host-context-changed`.

## 4. Strict CSP and Safe DOM Construction

| Guardrail | Allowed Pattern | Prohibited Pattern |
| --- | --- | --- |
| Resource CSP | `default-src 'none'` (empty `csp` object) | External CDNs, `connectDomains`, `frameDomains` |
| HTML bundling | Single self-contained `ops_cockpit_ui.html` | External `<script src>` or `<link rel="stylesheet">` |
| DOM updates | `document.createElement`, `textContent`, `replaceChildren` | Any `innerHTML`, `outerHTML`, or `insertAdjacentHTML` sink |
| Dynamic styling | `classList`, `dataset.*`, and `hidden` attribute | Direct element `.style` property writes |
| Collection access | `[...el.children].at()` or `querySelectorAll` | `HTMLCollection.prototype` `.at()` calls |

## 5. Layout Regions and Interactive Contracts

### 5.1 Header Strip

| Element | Semantics & Attributes | Behavior |
| --- | --- | --- |
| Cockpit Title | `<h1>` (`>=18px`, bold) | Displays `SecOps & Release Cockpit` |
| Snapshot Timestamp | `<time datetime="...">` (`>=14px`) | Displays latest UTC timestamp from `structuredContent` |
| Refresh Button | `<button type="button" data-testid="refresh-btn">` | `>=44x44px`; sets `aria-busy="true"` synchronously at `0ms` |
| Mobile Lock Badge | `<span role="status" data-testid="ios-lock-badge">` | Displays `LOCKED` (`--warn`) or `UNLOCKED` (`--ok`) via `data-lock` |

- Disable mutating remote actions when `data-lock` equals `LOCKED`, while keeping snapshot refresh and `-DryRun` previews available.

### 5.2 Panel 1: SecOps Sentinel Soak & Dry-Run Controls

| Metric Card | Source Field / Target | Display Format (`>=16px` Value, `>=14px` Label) |
| --- | --- | --- |
| Rollout & Soak | `rollout_mode`, `observed_soak_days` | `SHADOW_OBSERVE` and `X / 14d soak` (`>=286` daily runs) |
| Budget & AI Subcap | `monthly_spend_usd`, `ai_spend_usd` | `X / 75 USD cap` (gate `<=60`) and `Y / 15 USD AI` |
| `DOOR-07a` CRS `4.22` | `crs422_preview_mode`, `crs422_enforced_count` | `Preview` or `Enforced` across `1150..1750` on `advisor-edge-waf` |
| `SC01..SC12` Canary | `canary_status`, `canary_passed_count` | `12/12 PASSED` (`CANARY_ALL_12_PASSED`) or active fault count |

Emergency `-DryRun` Selector Contract:

- Render `<label for="mode-select">` paired with `<select id="mode-select" data-testid="emergency-mode-select">` (`>=44px` height).
- Populate exactly five `<option>` values: `LowerToShadow`, `PausePushTriggers`, `IsolateSentinelRoles`, `RollbackCrs422`, and `RestoreVerify`.
- Render the exact preview command inside `<pre><code data-testid="dryrun-preview">` without any `-Execute` switch:
  `scripts/Invoke-SentinelEmergencyControls.ps1 -Mode <SelectedMode> -DryRun -TimeoutMs 48000 -StepTimeoutMs 15000`
- Provide `<button type="button" data-testid="copy-dryrun-btn">` (`>=44x44px`) copying the preview command and announcing status in a polite live region.
- Never display or invoke `-Execute` in the MCP App UI.

### 5.3 Panel 2: Cross-Repo Blackboard & Open Doors

| Column (`<th scope="col">`) | Content & Formatting | Interactive / ARIA Spec |
| --- | --- | --- |
| `Repository` | `<th scope="row">` for 5 fixed workspace repos | `agent-team-plugin`, `crucible-sandbox`, `gemini-investment-advisor`, `gia-explainer-studio`, `gia-release-ops-plugin` |
| `Open Escalations` | Integer count (`>=16px` tabular) | Uses `data-tone="warn"` when `>0`, else `data-tone="ok"` |
| `Open AAR Lessons` | Integer count (`>=16px` tabular) | Flags `>5` WIP breach via `data-tone="bad"` |
| `Queue` | `Open queue.md` `<button data-testid="open-queue-btn">` (`>=44x44px`) | Calls `com.google.antigravity/toggle-aux-pane` with `fileView` URI |

- Render Panel 2 toolbar `<button type="button" data-testid="attach-context-btn">` (`Attach Gate Context`, `>=44x44px`).
- Hide `attach-context-btn` (`btn.hidden = true`) whenever `app.getHostCapabilities()?.updateModelContext` is absent, such as on `global` views.
- Invoke `app.updateModelContext` (`ui/update-model-context`) with a human-readable `_meta["com.google.antigravity/ui"]` label and description summarizing open doors and soak status.

## 6. SEP-1865 Lifecycle and Error Recovery States

| Event or Failure Mode | UI State Transition | User Recovery Action |
| --- | --- | --- |
| `ontoolinput` received | Set `data-state="loading"`, keep controls reachable | Wait for result or inspect static defaults |
| `ontoolresult` received | Hydrate metrics, blackboard rows, and lock badge | Normal operation |
| `EMPTY_SNAPSHOT` or missing rows | Show plain-language status banner (`role="status"`) | Click `Refresh Snapshot` (`>=44x44px`) |
| `serverTools` error / timeout | Show inline alert (`role="alert"`, `--bad`) | Retry via `Refresh Snapshot` |
| `toggle-aux-pane` `isError` / `-32601` | Show non-blocking path hint with repo `queue.md` path | Open file from Explorer or side pane |
| Clipboard API blocked | Select `<code data-testid="dryrun-preview">` text and announce | Copy selected command via `Ctrl+C` |

## 7. Single-Carrier Slice Budget and Verification Matrix

### 7.1 `ops_cockpit_ui.html` Effective Line Budget (`<=85` Lines)

| Segment | Target Lines | Implementation Strategy |
| --- | --- | --- |
| Document head & CSS | `<=28` lines | Compact semantic classes with `light-dark()` AAA fallbacks |
| Semantic HTML shell | `<=22` lines | Header, 2 `<section>` landmarks, 5-option `<select>`, `<table>` |
| SEP-1865 & DOM script | `<=35` lines | Shared `el()` factory, `setRows()` helper, SDK event bindings |
| Total effective LOC | `<=85` lines | Leaves `>=15` lines margin below `100`-LOC gate ceiling |

### 7.2 Automated Selector and Viewport Verification Matrix

| Check Scope | Target Selectors (`data-testid` / ARIA) | Viewports & Themes |
| --- | --- | --- |
| Header & Lock | `h1`, `refresh-btn`, `ios-lock-badge` | `1440x900`, `390x844`, `320x720` (`light` and `dark`) |
| Soak & Dry-Run | `soak-metrics`, `emergency-mode-select`, `dryrun-preview`, `copy-dryrun-btn` | Verify zero `-Execute` text; `>=44px` hit boxes |
| Blackboard & Doors | `blackboard-table`, `open-queue-btn`, `attach-context-btn` | Verify hidden `attach-context-btn` when capability absent |
| Floor & Contrast | Computed `fontSize >= 14px`, body `>= 16px`, `scrollWidth <= clientWidth` | Verify all tokens meet `>=7:1` fallback contrast |
