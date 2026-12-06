# Stage 10A — Product Information Architecture, Workspace Layout & Viewport Design

## 1. Workflow-Driven Information Architecture

RetroForge AI follows a **linear-optional creation pipeline** where procedural execution is always complete on its own and AI stages are non-blocking enhancements:

```text
Create / Open Project (or Import Demo)
  → Import Tileset (PNG) & Map (Tiled JSON/TMX)
  → Generate Procedural Terrain (CPU Sobel + Voxel Extrusion)
  → [Optional] Enhance Textures (Stable Diffusion Colab Bundle)
  → [Optional] Derive Surface Relief (Depth Anything V2 Colab Bundle)
  → [Optional] Add & Reconstruct Props (Billboard / Extrusion / TripoSR)
  → [Optional] Optimize Meshes (QEM Fixed / Relative LODs)
  → Inspect Scene & Provenance (3D Viewport + Inspector)
  → Export Verified GLB 2.0 (Terrain or Complete Scene)
```

### Primary Navigation Destinations (Reduced from 6 isolated views to 3 workspace modes + 1 modal)
1. **Projects (Library / Entry):** Open existing project, create new project, or import one of the 3 verified demo environments (`Stone Crypt`, `Forest Village`, `Retro Ruins`).
2. **Studio (Primary Workspace):** Unified creation environment combining **Import**, **Terrain**, **Optional AI Texture/Depth**, **Props & Optimization**, **3D Viewport**, **Inspector**, **Job History Drawer**, and **GLB Export**.
3. **Research Evaluation (Non-Intrusive Reference & Audit View):** Stage 08F RQ1–RQ5 empirical synthesis, CSV/JSON exports, and per-project evaluation comparison.
4. **Settings (Compact Modal/Drawer):** Backend health probe, genuine keyboard shortcuts reference, and Colab worker guide (removing unimplemented controls).

---

## 2. Desktop-First Creative Workspace Layout (`1440×900` Target)

```text
+-----------------------------------------------------------------------------------+
| [RF] RetroForge  |  Project: Stage 05 Diffusion ▾  [New] [Demo] | [Eval] [Export] | 44px
+-----------------------------------------------------------------------------------+
| LEFT RAIL (280px, collapsible) |   CENTRAL 3D VIEWPORT (>=62%)   | INSPECTOR (300) |
| [Import][Terrain][AI][Props]   |  +---------------------------+  | Context-aware:  |
|                                |  | Cam: Iso Top Front Fit    |  | - Active Scene  |
| Contextual controls for the    |  | Mode: Base | AI | Depth   |  |   Mode & Stats  |
| active pipeline step OR        |  |                           |  | - Selected Prop |
| Scene Hierarchy list           |  |     Three.js Canvas       |  |   LOD / QEM     |
|                                |  |   (No decorative card)    |  | - Surface Maps  |
|                                |  |                           |  | - Provenance    |
+--------------------------------+---------------------------------+-----------------+
| ● Backend: Healthy (CPU) | Job: Idle [History ▾] | 127,940 tris • 64,266 verts    | 28px
+-----------------------------------------------------------------------------------+
```

### Key Spatial Decisions
- **Viewport Dominance:** Removing the redundant `240px` left navigation sidebar frees `240px` of horizontal space, expanding the 3D viewport from `560px` (`35.3%`) to **`860px` (`60%+`)** at `1440×900` and **`700px` (`55%+`)** at `1280×800`—and **`>80%`** when either side dock is collapsed.
- **No Decorative Card Around Viewport:** The Three.js canvas fills its center pane edge-to-edge, bounded only by `1px` structural hairline dividers.
- **Slide-Over Job History Drawer:** Triggered from the bottom status bar (`History`), displaying persistent `GET /api/jobs/{id}` records with one-click `Retry` (`POST /api/jobs/{id}/{job_id}/retry`).

---

## 3. 3D Viewport Design

- **Top-Left Compact Bar (Quiet until hovered/active):**
  - Scene Variant Switcher: `Procedural` | `AI Texture` | `Learned Depth` (disabled with tooltip if not yet generated).
  - Display Toggles: `Wireframe` (`W`), `Grid` (`G`), `Orbit` (`O`), `Fixed Compare` (`C`).
- **Top-Right Compact Bar:**
  - Camera Presets: `Iso` (`1`), `Top` (`2`), `Front` (`3`), `Side` (`4`), `Fit` (`F`).
  - Lighting Preset selector (explicit `aria-label`).
- **Bottom-Right Orientation Indicator:** Subtle XYZ axis triad synced with camera rotation.
- **Bottom Status Strip (Outside Canvas):** Active provenance (`Procedural Sobel` / `AI Enhanced` / `Learned Depth` / `Prop Preview`), live triangle & vertex counts, and FPS.

---

## 4. Research-Informed UX & Progressive Disclosure

- **No False AI Superiority:** Present **Procedural (Sobel / Billboard / Extrusion)** as fast, deterministic baselines (`< 2 ms` CPU) and **AI (Diffusion / Depth Anything V2 / TripoSR)** as optional Colab-executed enhancements with explicit trade-offs:
  - *Preprocessing:* `Nearest 4x` (default for pixel art; preserves hard edges), `Native`, `Bicubic 4x`.
  - *Diffusion Safety Filter:* On HTTP `422` (`safety_filter_triggered`), display a clear inline notice (`Safety-filtered output — original tileset retained`) rather than a generic crash.
  - *Normal Derivation:* `Tile-Aware` (prevents cross-tile normal leakage) vs `Atlas-Wide`.
  - *Mesh Optimization:* Fixed (`10k`, `5k`, `1k`, custom) and Relative (`50%`, `75%`, `90%`, `95%`) QEM budgets with topology/component warnings when aggressive decimation fragments geometry.

---

## 5. Responsive Behavior

| Breakpoint | Layout Behavior |
|---|---|
| **`1440×900` (Desktop)** | Full 3-column workbench (`280px` left tool rail + central viewport + `300px` inspector). |
| **`1280×800` (Laptop)** | Inspector defaults to `280px` or collapsible; viewport stays `>= 55%` width; toolbar wraps cleanly if needed without clipping. |
| **`1024px` (Compact)** | Left rail and right inspector become mutually exclusive collapsible drawers (`280px`), keeping `>= 70%` for the 3D viewport. |
| **`768px` (Tablet)** | Top bar stacks project selector; 3D viewport occupies top `60%` height; active tool/inspector renders in a bottom tabbed sheet. |
| **`375px` (Mobile)** | Inspection-first view: 3D viewport (`55%` height) + bottom summary/export/inspector tabs; full multi-panel editing is intentionally scoped to desktop (`>= 1024px`). |
