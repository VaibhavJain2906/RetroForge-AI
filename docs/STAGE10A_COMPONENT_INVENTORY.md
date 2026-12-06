# Stage 10A — Component Behavior Inventory & Stage 10B Rollout Plan

## 1. Component Behavior Matrix (All Required States)

| Component | Default / Hover / Focus | Selected / Active | Disabled / Loading | Error / Missing / Long / Overflow |
|---|---|---|---|---|
| **Button** | Flat `4px` radius; subtle `--bg-elevated` hover; `2px` focus ring | `--accent-primary` (`#D6A76A`) fill with `#171918` text | `opacity-45 cursor-not-allowed`; inline spinner + verb (`Generating...`) | Error action uses `--status-error` border; long labels `truncate` cleanly |
| **Select Menu** | `1px` `--border-strong`, explicit chevron & `aria-label` | Highlighted option in `--selection-bg` | Disabled state dims label & prevents open | Missing options show `No active project`; long names `truncate` with `title` tooltip |
| **Tabs** | `1px` bottom indicator bar on active tab; arrow-key switchable | `--text-primary` + `2px` `--accent-primary` underline | Disabled tab shows tooltip explaining prerequisite (e.g. `Generate terrain first`) | Wraps or scrolls horizontally on narrow rails without clipping |
| **Toolbars** | `32px` compact height; grouped by `1px` vertical dividers | Active toggle uses `--selection-bg` + `--accent-primary` border | Unavailable scene modes disabled with tooltip | Wraps cleanly at `<1024px` or collapses secondary actions into `More` menu |
| **Asset Thumbnails** | `image-rendering: pixelated`; `1px` border | `2px` `--accent-primary` border + index tag | Skeleton placeholder while loading | Missing image shows `Broken / Missing` icon + filename; long filenames `truncate` |
| **Scene Hierarchy Rows** | `28px` row height, icon + name + triangle count | `--selection-bg` row highlight | Locked/hidden toggle dims row | Long prop names `truncate` with tooltip; scrollable list at `>8` items |
| **Inspector Fields** | Two-column key/value grid (`11px` label, `12px` mono value) | Editable field highlights `--border-strong` | Read-only provenance fields clearly non-interactive | Missing data displays `Not generated` (never fabricated numbers) |
| **Numeric Inputs & Sliders** | Synchronized range track + numeric readout (`tabular-nums`) | Active thumb `--accent-primary` | Disabled during active job | Out-of-range input clamps on blur with inline range hint |
| **Toggles** | Accessible `<input type="checkbox">` / `role="switch"` | `--accent-primary` track + check icon | Disabled during job | Clear state text (`Tile-Aware` / `Atlas-Wide`) |
| **Upload Zones** | `1px` dashed `--border-strong`, explicit accepted formats | Drag-over highlights `--accent-primary` | Progress indicator during actual upload XHR/fetch | Invalid magic bytes / format shows inline `--status-error` banner |
| **Progress Indicators** | Deterministic step label (`Exporting bundle`, `Parsing GLB`) | Real API state (`queued`, `running`, `completed`) | Never uses fake percentage bars | Failed job shows exact backend error message |
| **Job History Entries** | Timestamp, stage, status icon + label, duration | Clicking expands manifest/stats | `Retry` disabled while job is running | `safety_filtered` displays `--status-warning` badge + `Original retained` |
| **Empty / Error / Modal / Toast** | Clear cause + single primary recovery action | Modal traps focus, `Esc` closes | Confirmations disable repeat submit while pending | Toasts auto-dismiss info/success (`4s`), persist errors until dismissed |

*Rules:* Zero hover-only essential actions; zero fake progress bars.

---

## 2. Recommended Stage 10B Implementation Sequence

1. **Phase 1 — Design Tokens & Typography (`index.css`, `index.html`, `common/`):**
   - Load `IBM Plex Sans` & `IBM Plex Mono`, define Concept A CSS variables, update `Button`, `Badge`, `Modal`, `Slider`, and `ToastContainer`.
2. **Phase 2 — Unified Workspace Shell (`App.tsx`, `Topbar.tsx`, `StatusBar.tsx`):**
   - Replace `Sidebar` + `Topbar` bloat with compact `44px` Topbar, `28px` dynamic StatusBar (bound to `/api/health`), and slide-over Job History drawer.
3. **Phase 3 — 3D Viewport & Contextual Inspector (`Viewport3D.tsx`, `InspectorPanel.tsx`):**
   - Maximize viewport (`>=60%`), fix toolbar clipping, wire real keyboard shortcuts (`O`, `W`, `G`, `1`–`4`, `F`), move provenance strip out of canvas, and remove hardcoded fake Inspector palette/layer arrays.
4. **Phase 4 — Studio Tool Rail, Props & Importer (`SettingsPanel.tsx`, `PropsPanel.tsx`, `AssetImporterView.tsx`):**
   - Decouple Prop Library / Hierarchy from Prop Inspector, surface `Demo Import` cleanly on Projects view, and integrate progressive disclosure for research parameters.
5. **Phase 5 — Export, Evaluation & Settings Cleanup (`ExportView.tsx`, `EvaluationView.tsx`, `SettingsView.tsx`):**
   - Remove fake Phase 3–5 export cards, wire or remove dead Settings controls, polish Evaluation empty/comparison states, and verify all 90 backend tests + `tsc && vite build` + Playwright responsive checks (`1440×900`, `1280×800`, `1024px`, `768px`, `375px`).
