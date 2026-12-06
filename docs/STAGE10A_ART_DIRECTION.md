# Stage 10A — Art Direction, Brand Identity & Three Design Concepts

## 1. Product Personality & Visual Identity

RetroForge AI is a **purpose-built desktop creative and technical reconstruction tool** for game developers, technical artists, students, and researchers.

- **Personality:** Technical, Precise, Tactile, Restrained, Creative.
- **Domain Motifs (Used Sparingly):**
  - `1px` structural grid rules inspired by pixel-art tile atlases.
  - Crisp `image-rendering: pixelated` previews for sprites, tiles, normal maps, and depth channels.
  - Monospace tabular readouts for triangle counts, pixel pitches (`16×16`), and SHA-256 provenance.
  - Identifiable as a 3D game-asset studio even without a logo.
- **Anti-Patterns Explicitly Rejected:** Neon sky/purple SaaS gradients, decorative glassmorphism (`backdrop-blur` cards), `rounded-2xl` card stacks, `<Sparkles>` icons on deterministic tools, and AI marketing hype.

---

## 2. Copywriting Guidelines

| Prefer (Functional & Empirical) | Avoid (AI Hype / Inaccurate) |
|---|---|
| `Import tileset` | `Unlock the power of AI` |
| `Generate terrain` | `Supercharge creativity` |
| `Reconstruct prop` | `Transform your workflow` |
| `Optimize mesh` | `Seamless innovation` |
| `Export GLB 2.0` | `Multi-Engine Export Manager` (when only GLB is supported) |
| `Awaiting Colab result` | `Next-generation experience` |
| `Safety-filtered output — original texture retained` | `Revolutionary technology` |

---

## 3. Three Distinct Design Concepts

### Concept A (Recommended): *Atelier Slate — Restrained Retro-Industrial*
- **Design Rationale:** Draws from classic sprite editors (Aseprite) and precision hardware/audio workstations. A matte mineral-charcoal canvas (`#171918`) keeps 3D vertex colors and pixel textures color-accurate without blue-tinted distortion, while warm brass (`#D6A76A`) marks active tools and muted sage (`#789580`) signals verified outputs.
- **Palette:** Canvas `#171918`, Panel `#232624`, Elevated `#2C302D`, Text `#E9E6DF`, Secondary `#A8A49B`, Accent `#D6A76A`, Success `#789580`.
- **Typography:** `IBM Plex Sans` (UI labels/controls) + `IBM Plex Mono` (`tabular-nums` for geometry/hashes).
- **Workspace Structure:** Single `44px` top bar + `280px` collapsible left tool/hierarchy rail + edge-to-edge `60%+` central 3D viewport + `300px` contextual inspector + `28px` status bar with Job History drawer.
- **Project Library:** Compact sortable table/grid rows with `16×16` pixel thumbnail preview, asset counts, and last-modified timestamp.
- **Viewport & Inspector Treatment:** Zero decorative card around canvas; hairline `1px` dividers; flat `4px`-radius inspector sections separated by typography and rules rather than nested boxes.
- **Accessibility:** All primary/secondary/accent pairings exceed `6.1:1`–`14.1:1` contrast; non-color icons paired with status text.
- **Strengths:** Maximizes 3D viewport, neutralizes color bias on textures, feels unmistakably like a native game-dev tool.
- **Weaknesses:** Requires disciplined spacing and typography so dense inspector sections remain scannable without heavy card borders.

### Concept B: *Drafting Vellum — Technical Blueprint Light*
- **Design Rationale:** Inspired by architectural drafting tables and technical CAD documentation for researchers who spend long hours comparing empirical metrics and meshes in bright studio lighting.
- **Palette:** Canvas `#F2EFE9` (warm vellum), Panel `#E6E1D8`, Elevated `#FAF8F4`, Ink `#1C201E`, Secondary `#525854`, Accent `#B45309` (drafting ochre), Success `#2F6F5E`.
- **Typography:** `IBM Plex Sans` + `JetBrains Mono`.
- **Workspace Structure:** Split 50/50 or 35/65 **2D Atlas / Map Reference Pane** alongside the **3D Viewport**, with a top ribbon toolbar.
- **Project Library:** Clean tabular ledger with inline metric columns (`Tiles`, `Map`, `Tris`, `GLB`).
- **Viewport & Inspector Treatment:** Light neutral-gray 3D background (`#D8D4CC`) with dark coordinate grid and crisp ink-line inspector dividers.
- **Accessibility:** High daylight legibility (`> 10:1` ink-on-vellum).
- **Strengths:** Exceptional for academic evaluation, screenshots in papers, and bright-room work.
- **Weaknesses:** Light-mode 3D viewports reduce perceived contrast on luminous/dark retro dungeon scenes and diverge from user expectations for 3D editors.

### Concept C: *CRT Phosphor Workbench — Compact Docked Pro*
- **Design Rationale:** Inspired by oscilloscopes and retro devkits: maximizes horizontal 3D canvas span (`80%+` width) by moving the asset library and job queue into a collapsible **bottom tray** rather than a permanent left column.
- **Palette:** Canvas `#111312`, Panel `#1B1E1C`, Text `#ECEAE4`, Amber Phosphor `#E5A93C`, Sage Phosphor `#6EA884`.
- **Typography:** `Space Grotesk` (compact headings) + `IBM Plex Mono`.
- **Workspace Structure:** `40px` top bar + `80%` wide central viewport + `320px` single right dock + `180px` collapsible bottom Asset/Prop/Job tray.
- **Project Library:** Horizontal filmstrip of recent projects above a compact quick-start bar.
- **Viewport & Inspector Treatment:** Edge-to-edge dark stage with floating `2px`-radius corner HUD pills.
- **Accessibility:** High contrast amber/off-white on `#111312`; bottom tray keyboard tabbing requires careful focus order.
- **Strengths:** Widest possible 3D viewport on `1280×800` laptops.
- **Weaknesses:** Bottom tray steals vertical viewport height (`180px`), which cramps tall props/buildings and feels less approachable for first-time users following a left-to-right pipeline.

---

## 4. Anti-Template Quality Gate (Task 15) & Recommendation

| Gate Question | Concept A | Concept B | Concept C |
|---|---|---|---|
| Could an unrelated SaaS swap the logo unchanged? | No (tile/viewport/provenance-native) | No | No |
| Is the 3D viewport the primary workspace? | **Yes (`>=60%`)** | Partial (`50–65%`) | Yes (wide, shorter) |
| Hierarchy from alignment & type, not nested cards? | **Yes** | **Yes** | Partial |
| Every visible control has a real purpose? | **Yes** | **Yes** | **Yes** |
| Error/empty/loading/disabled states covered? | **Yes** | **Yes** | **Yes** |
| Accessible & recognizable as RetroForge AI? | **Yes** | **Yes** | **Yes** |

**Recommended Direction:** **Concept A (*Atelier Slate — Restrained Retro-Industrial*)** provides the best balance of neutral color accuracy for 3D textures, generous vertical and horizontal viewport allocation, approachable left-to-right workflow clarity, and unmistakable game-tooling identity.
