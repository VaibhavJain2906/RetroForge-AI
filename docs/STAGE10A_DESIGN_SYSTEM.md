# Stage 10A — Design System & Accessibility Specification (Concept A: Atelier Slate)

## 1. Semantic Color Tokens & Verified WCAG Contrast

| Token | Hex | Role | Verified Contrast Ratio |
|---|---|---|---|
| `--bg-canvas` | `#171918` | Main app & viewport surround | — |
| `--bg-surface` | `#232624` | Tool rails, inspector, top/status bars | — |
| `--bg-elevated` | `#2C302D` | Modals, dropdowns, active tab surface | — |
| `--border-subtle` | `#323633` | `1px` panel dividers & section rules | — |
| `--border-strong` | `#4A504C` | Input outlines, hover borders | — |
| `--text-primary` | `#E9E6DF` | Headings, active labels, primary values | `14.17:1` on canvas, `12.26:1` on surface (AAA) |
| `--text-secondary` | `#A8A49B` | Field labels, helper metadata | `7.11:1` on canvas, `6.15:1` on surface (AA/AAA) |
| `--accent-primary` | `#D6A76A` | Primary CTA, active tool highlight | `8.07:1` on canvas, `6.98:1` on surface (AA/AAA) |
| `--accent-text` | `#171918` | Text on `--accent-primary` buttons | `8.07:1` (AAA) |
| `--selection-bg` | `rgba(214, 167, 106, 0.16)` | Selected hierarchy row / tile | — |
| `--focus-ring` | `#E9C28D` | `2px` solid keyboard focus outline | `>= 9.0:1` |
| `--status-success` | `#789580` | Verified / healthy / complete | `4.66:1` on surface (AA) |
| `--status-warning` | `#D9A05B` | Safety-filtered / awaiting Colab | `6.64:1` on surface (AA+) |
| `--status-error` | `#E07A70` | Validation / backend failure | `5.23:1` on surface (AA) |

*Rule:* Status is never conveyed by color alone; every status token pairs with an explicit icon (`Check`, `AlertTriangle`, `XCircle`) and text label.

---

## 2. Typography System

- **Interface Font:** `'IBM Plex Sans', system-ui, -apple-system, sans-serif`
- **Technical Monospace:** `'IBM Plex Mono', ui-monospace, SFMono-Regular, monospace` with `font-variant-numeric: tabular-nums`
- **No pixel fonts** for body text or UI labels.

| Role | Font | Size / Line Height | Weight |
|---|---|---|---|
| View / Modal Title | IBM Plex Sans | `16px / 22px` | `600` |
| Section Header | IBM Plex Sans | `11px / 16px` (`uppercase`, `+0.06em` tracking) | `600` |
| Body / Control Label | IBM Plex Sans | `12px / 18px` | `500` |
| Helper / Micro Copy | IBM Plex Sans | `11px / 16px` | `400` |
| Geometry / Hash / Dimension | IBM Plex Mono | `11px–12px / 16px` (`tabular-nums`) | `500` |

---

## 3. Spacing, Radii & Elevation

- **Spacing Scale (`4px` base):** `4px` (`1`), `8px` (`2`), `12px` (`3`), `16px` (`4`), `24px` (`6`), `32px` (`8`).
- **Corner Radii:** `2px` (badges, micro tags), `4px` (buttons, inputs, thumbnails, inspector blocks), `6px` (modals, drawers). No `rounded-2xl` / pill-heavy SaaS cards.
- **Borders & Shadows:** Use `1px solid var(--border-subtle)` for structural grouping; avoid drop shadows except `0 8px 24px rgba(0,0,0,0.45)` on floating modals/menus.

---

## 4. Accessibility Strategy (Task 11)

- **Keyboard Navigation:** Full `Tab` / `Shift+Tab` order across top bar, left rail, viewport toolbar, and inspector; `Escape` closes modals/drawers; arrow keys navigate tabs and tile matrix cells.
- **Visible Focus Indicators:** `focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#E9C28D]` on all interactive controls.
- **Accessible Labels:** Every `<select>`, icon-only button, slider, and file input requires explicit `<label>` or `aria-label`.
- **Targets & Zoom:** Minimum `32×32px` interactive hit area (`36×36px` on primary buttons); layout remains legible at `200%` browser zoom without horizontal page scroll.
- **Reduced Motion:** Respect `@media (prefers-reduced-motion: reduce)` by disabling spinner/transition animations and pausing Three.js auto-orbit by default.
