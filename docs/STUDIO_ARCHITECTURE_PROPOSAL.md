# AI Video Studio — Comprehensive Architecture Proposal (Phase 5)

> **Document Type**: System Architecture Specification & Engineering Blueprint  
> **Applicable Version**: Studio Engine v0.15.0+  
> **Directory**: `docs/STUDIO_ARCHITECTURE_PROPOSAL.md`

---

## 1. End-to-End Autonomous Lifecycle

The AI Video Studio operates as an autonomous, multi-stage production studio with mandatory human approval gates:

```
[Raw Footage Ingestion] 
       │ (ffprobe media inspection, resolution, audio tracks, framerate)
       ▼
[Stage 1: Dialogue Intelligence & Word-Level Timing] 
       │ (faster-whisper quantized INT8 local CPU inference, word timestamps)
       ▼
[Stage 2: Entity & Semantic Moment Extraction] 
       │ (LLM/Rule extractor: entities, keywords, sentiment, visual opportunities)
       ▼
[Stage 3: Mode Selection & Edit Plan Synthesis (EDL)] 
       │ ├── Mode A: Premium High-Retention Mode (2.5s ASD, punch-ins, kinetic captions)
       │ └── Mode B: Clean Professional Testimonial Mode (6.0s ASD, elegant subtitles)
       ▼
[Stage 4: Visual Storytelling & B-Roll Intelligence] 
       │ (Match keywords to assets: Local project library -> Legal Stock API -> 3D Graphics)
       ▼
[Stage 5: Procedural Sound Design & Acoustic Layering] 
       │ (Generate SFX cues: text clicks, whooshes, sub-hits, and ducked music envelope)
       ▼
[Stage 6: Mandatory User Approval Gate] 
       │ (Interactive preview manifest presented; wait for explicit human confirmation)
       ▼
[Stage 7: Multi-Target Production Export Engine] 
       │ ├── Target A: Direct Final Master MP4 (FFmpeg libx264/aac)
       │ ├── Target B: Premiere Pro 2025 Multi-Track Sequence (FCP7 XML)
       │ └── Target C: After Effects 2025 Compositions (ExtendScript .jsx)
       ▼
[Stage 8: Post-Render QA & Handoff]
         (Bitstream validation, EBU R128 loudness verification, PROGRESS.md update)
```

---

## 2. Component Specifications

### 2.1 Dialogue Intelligence Engine (`core/dialogue_intelligence/`)
- **Transcription**: `faster-whisper` base/small quantized model running locally on CPU. Produces frame-accurate word start and end times ($t_{\text{start}}, t_{\text{end}}$).
- **Semantic Extraction**:
  - *Keyword Identification*: Extracts nouns, numbers, proper names, and emotional pivots.
  - *Topic Segmentation*: Marks logical paragraph boundaries and topic shifts.
  - *Dialogue Tightening*: Automatically identifies silence intervals $> 0.30\text{s}$, calculates $100\text{ms}$ breath margins, and snaps cut boundaries to discrete timeline frames.

### 2.2 Visual Storytelling & B-Roll Intelligence (`core/visual_storytelling/`)
- **Visual Opportunity Classifier**: For each dialogue segment, the engine decides the optimal visual treatment:
  1. *Kinetic Typography*: Abstract concepts, rhetorical questions, punchlines.
  2. *Liquid Glass Editorial Card*: Mineral specimens, physical luxury products, real estate, books.
  3. *3D Perspective Browser Mockup*: Websites, software tools, SaaS platforms, remote job portals.
  4. *B-Roll Video / Photo Cutaway*: Geographical locations (Miami, Dubai, Australia), real-world actions.
  5. *Full-Screen Pattern Interrupt*: Core problem statements ("No spaces for us", "Overcrowded portals").
- **Asset Provenance & Licensing Guardrails**:
  - Priority 1: Search local project assets (`assets/graphics/`, `assets/broll/`).
  - Priority 2: Query legal stock APIs (Pexels / Unsplash).
  - Every downloaded asset records: `asset_id`, `source_url`, `author_name`, `license_type` (e.g. Pexels Free-to-Use, CC BY-SA 4.0), and `attribution_required`.

### 2.3 Motion Graphics Generation Engine (`web_studio/` & `core/compositor/`)
- **Dual-Engine Architecture**:
  - *Remotion (React/TypeScript)*: Reusable motion graphics components, animated kinetic typography, 3D perspective browser mockups, progress meters, and title cards.
  - *OpenCV / FFmpeg Pipeline*: Three-layer sandwich holdout compositing, RVM neural cutout processing, liquid-glass 34px bevel displacement mapping, and uniform global background treatment.
- **Parametric Presets**: Motion configurations are loaded dynamically from `config/motion_presets/` and `config/style_profiles/`.

### 2.4 Sound Design Intelligence Engine (`core/sound_design/`)
- **Automated SFX Synthesis**:
  - Text pop clicks placed on each highlighted keyword timestamp.
  - Transition whooshes placed on camera cuts and reframing punch-ins (leading cut by $66\text{ms}$).
  - Sub-bass impacts placed on full-screen interstitials.
- **Acoustic Mastering**:
  - Parametric vocal EQ (high-pass at $80\text{Hz}$, presence boost at $3.5\text{kHz}$).
  - Dynamic sidechain ducking of background music (ducked $-18\text{ dB}$ to $-22\text{ dB}$).
  - Final EBU R128 normalization to $-14.0\text{ LUFS}$ (Short-Form Mode) or $-16.0\text{ LUFS}$ (Testimonial Mode).

### 2.5 Multi-Target Export Engine (`core/exporters/`)
- **Target A (Direct MP4)**: Encodes full composited video with burned-in kinetic subtitles, graphics, and audio mix via `libx264` + `aac`.
- **Target B (Premiere Pro 2025 FCP7 XML)**: Generates multi-track sequence (`V1`: Base video, `V2`: Graphics overlays, `V3`: Speaker cutout, `A1`: Dialogue, `A2`: SFX, `A3`: Ducked BGM).
- **Target C (After Effects 2025 ExtendScript JSX)**: Generates `.jsx` script recreating compositions, keyframed text animators, and native shape layers.

---

## 3. Human Approval Gate Protocol

At no point does the system perform irreversible mutations or finalize exports without explicit human review:
1. **Edit Proposal Stage**: The system generates `edit_plan.json` and a lightweight preview video.
2. **Review State**: System status remains strictly in `AWAITING_APPROVAL`.
3. **Explicit User Gate**: Only upon receiving explicit user approval ("Approve Proposal vX") does the engine proceed to high-resolution final mastering.
