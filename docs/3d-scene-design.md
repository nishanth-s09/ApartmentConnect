# ApartmentConnect — 3D Scene & Animation Design

> **Status:** Draft Blueprint (Step 0) — Awaiting Approval.  
> **Strict Placement Rule:** Interactive 3D appears **ONLY** on (1) the **Public Homepage** and (2) the **Management Building View**. Login, Register, Resident, Security, and all other Management dashboards use light 2D transitions (Framer Motion) only.

---

## 1. Visual Aesthetic & Mood

**Architectural Model / Warm Daylight Diorama:**
- Clean, calm, low-poly yet refined residential campus built **100% procedurally in code** (no heavy external `.glb` downloads required).
- Palette directly mirrors the design system:
  - Facade bases: Warm Ivory (`#F7F7F2`) & Soft Grey (`#E8EAE5`) with matte architectural roughness (`0.82–0.92`).
  - Accent trims, roof overhangs, window mullions, pathway bollards: Deep Teal (`#183B38`).
  - Landscaping, lawns, courtyard planters, tree canopies: Sage (`#A9BDAA`) with subtle tonal variation (`±8%` lightness).
  - Roads & parking bays: Muted architectural slate-grey (`#CFD4CE` / `#BFC5BF`) with crisp line markings.
  - Lighting: Soft morning/golden-hour directional sunlight (`#FFF4E0`) casting gentle PCF shadows, paired with cool sky hemisphere fill (`#DCE6E5` sky / `#A9BDAA` ground) and subtle fog matching `#F7F7F2`.
  - **Forbidden:** Neon, glowing cyberpunk lines, heavy dark gradients, cartoon shading, or gaming HUDs.

---

## 2. Procedural Geometry & Instancing Architecture

All geometry modules live under `frontend/src/three/procedural/`:

| Component | Construction Strategy | Draw Calls / Optimization |
|---|---|---|
| `BuildingBlock` | Extruded/layered floors, recessed balcony ledges, cornice parapet, rooftop water-tank silhouette & solar accent panels | Merged per-block static geometry |
| `WindowsInstanced` | Warm reflective glazing planes recessed slightly with Deep Teal frames | **Single `InstancedMesh`** across all blocks |
| `TreesInstanced` | Tapered trunk + multi-faceted canopy clusters; subtle vertex/instance wind sway | **Two `InstancedMesh`** objects (trunks + canopies) |
| `GroundsAndRoads` | Layered plinth base, paved internal ring road, pedestrian walkways, central courtyard garden, low boundary wall | Flat low-segment planes with procedural canvas texture |
| `ParkingArea` | Marked bay grid (reflecting capacity visually) + minimal low-poly roof canopy | Instanced lines/markers |
| `PathLamps` | Slim Deep Teal bollard & lamp posts with warm subtle bulb accent (no bloom heavy passes) | **Single `InstancedMesh`** |
| `FacilityPavilion` | Distinct low-poly Clubhouse / Gym / Badminton Court pavilion geometry in courtyard | Lightweight grouped meshes |

---

## 3. Scene A: Public Homepage Hero (Phase 1A)

- **Hero Overlay:** Glass-tinted light overlay card positioned cleanly so headline text renders and stays interactive **before** WebGL initializes:
  - Title: *"Your Apartment. One Smart Connection."*
  - Subtitle: *"Everything your apartment community needs, connected in one place. Experience easier living, smarter management and a better-connected community."*
  - CTAs: `Explore Features` (smooth scroll) and `Login` (route to `/login`).
- **Campus Layout:** Multiple residential blocks (Blocks A, B, C from `/api/v1/public/campus` aggregate data), courtyard garden, roads, paths, parking area, swaying trees, facility pavilions, and path lamps.
- **Interaction:**
  - Slow, continuous ambient orbit + gentle damped zoom (constrained polar angle so user cannot clip underground).
  - **GSAP** controls smooth camera framing on load and subtle scroll-linked parallax/pullback as the user leaves the hero.
  - Clicking a block smoothly glides the camera via GSAP and shows a **floating frosted-glass info card** displaying **public-only** aggregate info (block name, floor count, flat count, shared facilities proximity — **zero resident names, emails, or financial data**).
  - Discrete **Pause / Resume motion** button in the corner of the canvas.

---

## 4. Scene B: Management Building View (Phase 7)

- **Database-Driven Generation:** Fetches `/api/v1/management/campus-3d` and generates blocks **dynamically** from PostgreSQL (`blocks` table — supports Block A, B, C, and any newly added Block D+).
- **Interaction:**
  - Orbit, zoom, click any block to **highlight it** (elevated subtle Deep Teal outline + warm top-lit accent; others gently dim).
  - Side panel / floating card shows live block data: total & occupied flats, occupancy %, permitted active resident summaries (role-checked), assigned staff, parking allocation status, linked facilities, and water tank level/alerts.
  - Floor filter chips (optional slice highlight per floor inside selected block).
- **Accessible Parity (Mandatory):** Toggle button switches cleanly between **3D View** and **Structured List View** presenting identical data for keyboard users, screen readers, and weak devices.

---

## 5. Animation Engine Separation

- **GSAP:** Exclusively owns 3D camera tweens, scroll triggers (`ScrollTrigger`), and block-selection focus animations. Always killed/reverted on React unmount (`gsap.context()`).
- **R3F `useFrame`:** Drives gentle tree sway and slow ambient idle rotation, clamped by `delta <= 0.05` to avoid jumps on tab wake.
- **Framer Motion:** Exclusively owns 2D UI transitions (cards, sidebars, drawers, modals, list reveals). **Never** animates Three.js objects.

---

## 6. Performance Budgets & Fallback Strategy

| Tier | Detection | DPR Cap | Shadows | Tree / Detail Density | Target FPS |
|---|---|---:|---|---|---|
| High (Desktop/Laptop) | Desktop viewport + WebGL2 | `1.75` | Soft PCF (`2048px`) | Full instanced campus | ~60 fps |
| Balanced (Tablet / Mid Android) | Touch / narrower viewport | `1.25` | Basic (`1024px`) or blob | Reduced canopy count | ~30 fps |
| Fallback (Weak GPU / No WebGL / Error) | WebGL check / `webglcontextlost` / FPS guard | N/A | N/A | High-resolution architectural **static SVG/PNG illustration** | Instant |

**Required Lifecycle Controls:**
- Lazy-loaded via `React.lazy(() => import(...))` so initial HTML, fonts, hero copy, and `Login` CTA paint immediately.
- **Off-screen pause:** `IntersectionObserver` switches R3F `frameloop` / pauses updates when hero scrolls out of view.
- **Hidden-tab pause:** `document.visibilitychange` pauses animation loop automatically.
- **User Pause Button:** Explicit accessible toggle (`aria-pressed`) on both 3D scenes.
- **`prefers-reduced-motion: reduce`:** Defaults scene to a crisp, still hero angle with no ambient orbit or swaying; instant camera cuts instead of sweeps.
- **Texture Policy:** Prefer solid architectural PBR materials and tiny procedural canvas textures (`<= 512px`, compressed) rather than downloading multi-megabyte external images.
