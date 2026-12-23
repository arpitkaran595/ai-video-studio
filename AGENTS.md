# AGENTS.md — AI Video Studio Operational Rules & Agent Guidelines

> **Project Root**: `D:\Documents\AI-Video-Studio`  
> **Target OS**: Windows 11 Pro (x64)  
> **Host Environment**: Intel Core i7-11700F | 32GB RAM | NVIDIA T400 (4GB VRAM)

---

## 1. Prime Directives for All Agents & Subagents

Every AI assistant or agent working on this codebase must adhere strictly to these rules:

1. **Inspect Before Acting**:
   - Always inspect existing directories, files, package manager records, and environment variables before installing, repairing, updating, or removing software.
   - Do not assume a tool is missing solely because a quick `where.exe` or PATH check fails.
2. **Never Uninstall or Overwrite Without Approval**:
   - Never uninstall, delete, or overwrite a working tool, driver, or application without providing evidence of why and obtaining explicit user approval.
3. **Strict Isolation & Scoping**:
   - Keep all Python packages strictly confined to the project virtual environment: `.venv/Scripts/python.exe` and `.venv/Scripts/pip.exe`.
   - Keep all JavaScript / TypeScript packages inside the designated Node package (`web_studio/` or project root).
   - Never run global `pip install` or global `npm install -g`.
4. **PowerShell Script Wrapper Rule**:
   - On this Windows 11 host, default execution policy restricts `.ps1` execution.
   - When calling npm or npx in PowerShell, **always invoke `npm.cmd` and `npx.cmd`** rather than `npm` or `npx` to prevent `PSSecurityException`.
5. **No Blind System Mutations**:
   - Ask before executing destructive commands, modifying global PATH, changing Windows registry policies, or modifying any directory outside `D:\Documents\AI-Video-Studio`.
   - Never modify or replace files inside `C:\Program Files\Adobe` or user data like `C:\Users\arpitkaran\AppData\Local\AutoSubs`.
6. **Preserve Original Media (Zero-Destruction)**:
   - Source clips in `media/raw_inputs/` and reference styles in `media/references/` are **strictly read-only**.
   - Output files must be written to `media/proxies/`, `media/exports/`, or `jobs/`. Original media must never be modified or overwritten.
7. **Small, Reversible Steps**:
   - Favor incremental, atomic, reversible changes over large monolithic rewrites. Test after each step.
8. **Verification Over Assumption**:
   - Clearly distinguish between **Verified Facts** (directly tested on this PC), **Assumptions** (untested hypotheses), and **Proposed Features**.
   - Never claim an export, render, or Adobe project file works until it has been physically executed and verified.
9. **Credential and Secret Sanitization**:
   - Never log, commit, or display API keys, tokens, license keys, or unrelated personal directories.

---

## 2. Core Architecture & Workflow Lifecycle

All studio operations follow this deterministic 8-step lifecycle:

```text
[1. Media Ingestion] 
       │ (Inspect container, audio/video streams, bitrates, resolution, fps via ffprobe)
       ▼
[2. Proxy & Audio Extraction] 
       │ (Generate lightweight 720p/540p proxies + extract 16kHz mono audio)
       ▼
[3. Speech Transcription & Word-Level Timing] 
       │ (Faster-Whisper quantized INT8 local inference; word-level timestamps)
       ▼
[4. Edit Decision Plan Synthesis (EDL)] 
       │ (Generate structured JSON manifest preserving clip order, cut points, subtitles, style tokens)
       ▼
[5. Mandatory User Approval Gate] 
       │ (Present visual/textual cut plan to the user; wait for explicit confirmation)
       ▼
[6. Style Engine & Motion Graphics Layer] 
       │ (Apply pacing, typography, lower-thirds, audio ducking, and transitions)
       ▼
[7. Multi-Target Export Engine] 
       │ ├── Target A: Direct final MP4 (via FFmpeg libx264/aac)
       │ ├── Target B: Premiere Pro 2025 sequence (via FCP7 XML / OpenTimelineIO)
       │ └── Target C: After Effects 2025 comps (via ExtendScript .jsx / aerender)
       ▼
[8. Post-Render Quality Assurance & Session Handoff]
         (Verify stream integrity, aspect ratio, duration, audio levels, and update PROGRESS.md)
```

---

## 3. Hardware Guardrails: NVIDIA T400 (4GB VRAM)

- **VRAM Threshold**: The GPU has **4096 MiB total VRAM**. With Windows desktop composition, Adobe apps, and browser overhead, typical baseline free VRAM is **2.0 GB to 2.3 GB**.
- **Model Rules**:
  - Local execution of massive diffusion video models (e.g., Wan 2.1, CogVideo, LTX, SVD) is strictly forbidden on this hardware (they require 12GB–24GB+ VRAM). Heavy generative tasks must route to cloud APIs.
  - Speech-to-text must use quantized models (`faster-whisper` `base` or `small` with `compute_type="int8"` or `float16`), consuming under 1.5GB VRAM.
- **Video Encoding Fallback**:
  - FFmpeg 9.0.2 requires NVENC API 13.1 (NVIDIA driver 610.00+), whereas the host driver is 596.86 (API 13.0).
  - Use CPU software encoding (`libx264` + `aac`) as the primary reliable encoder. On the 8-core/16-thread Intel Core i7-11700F, `libx264` encodes at 8x–15x real-time speed.

---

## 4. Adobe Premiere Pro & After Effects Bridge Philosophy

- **Decoupled Timeline Architecture**:
  - Do not attempt to binary-hack proprietary `.prproj` or `.aep` files.
  - **For Premiere Pro 2025**: Generate standard **FCP7 XML (`.xml`)** or OpenTimelineIO manifests. Premiere Pro natively imports XML as an editable multi-track sequence with media links, cut points, audio tracks, and transitions.
  - **For After Effects 2025**: Generate **ExtendScript (`.jsx`)** scripts. After Effects runs these via CLI (`aerender` or `afterfx -r script.jsx`) to build comps, shape layers, keyframed text animators, and native `.aep` files.
- **Honest Export Limitations**:
  - Never promise that complex procedural Remotion animations or web shaders will translate 1:1 into native editable Premiere or After Effects keyframes.
  - Motion graphics that cannot be mapped to native XML/JSX properties will be pre-rendered as alpha-channel ProRes/PNG overlays and placed on the timeline.

---

## 5. Durable Session Handoff Protocol

To ensure continuity across multiple chat sessions and developer handoffs:

Before finishing any significant task or turn:
1. Update [`docs/PROGRESS.md`](file:///D:/Documents/AI-Video-Studio/docs/PROGRESS.md) with:
   - Specific tasks completed.
   - Current verified environment state.
   - Important architectural or dependency decisions.
   - Any blockers, edge cases, or driver quirks discovered.
   - Exact next steps for the incoming session.
2. Every incoming agent or new conversation MUST read:
   - `AGENTS.md` (this file)
   - `docs/PROGRESS.md`
   - `docs/VISUAL_STYLE_GUIDE.md`
   - `docs/DEPENDENCY_AND_USAGE_AUDIT.md`
   - `config/studio_config.json`

---

## 6. Authoritative Visual Compositing & Editorial Directives

1. **Strict Dialogue and Subtitle Invariance**:
   - Never alter, rephrase, delete, add, or correct a single word, syllable, or punctuation mark in the original spoken dialogue or transcript.
   - Word timings and SubRip/ASS sidecar sync must be preserved bit-for-bit.
2. **Three-Layer Sandwich Holdout Compositing**:
   - **Base Layer (100% Original)**: The original video including its authentic room, couch, lighting, and table is strictly preserved and never blurred, darkened, replaced, or removed.
   - **Middle Layer (Graphics & Liquid Glass Cards)**: Graphic cards, narrative B-roll, and animations are placed behind the speaker in negative space ($X \le 450$ on viewer-left, $X \ge 640$ on viewer-right).
   - **Foreground Layer (Speaker Cutout)**: RVM neural cutout of the speaker sits in front of the middle graphics, providing natural physical occlusion.
   - **Face Protection**: The speaker's face ($X \in [450, 630], Y \in [400, 900]$) must never be obstructed by any card, graphic, or visual element.
3. **Liquid Glass Design Standard**:
   - Cards must be **clear liquid glass, zero blur**: you see straight through them to the room and busy detail underneath.
   - Realistic edge refraction using SVG displacement maps (`feTurbulence` into `feDisplacementMap`) so whatever is underneath bends at the edges like real glass.
   - Apply `saturate(180%)`, a 5% white tint, and a 1px specular highlight on the top edge.
   - Slide the glass over busy detail (grid, telemetry, authentic photos) so the bending moves dynamically with the glass.
   - **Parent Isolation Rule**: Never apply `filter`, `opacity`, or `clip-path` to the card's parent container.

---

## 7. Phase 5 Reference Intelligence & Dual Creative Modes

1. **Dual Creative Modes Mandate**:
   - The studio supports two strictly segregated editing modes:
     - **Mode 1: Premium High-Retention Editing**: Fast shot pacing ($2.2\text{s} - 3.0\text{s}$ ASD), 3-layer sandwich holdout compositing, kinetic karaoke captions, 3D/liquid-glass cards, full-screen pattern interrupts, and dense synchronized sound design ($1.5 - 1.8\text{ SFX/sec}$ mastered to $-14.0\text{ LUFS}$).
     - **Mode 2: Clean Professional Testimonial Editing**: Natural emotional pacing ($4.5\text{s} - 7.5\text{s}$ ASD), sentence-case subtitles in translucent pill, minimal lower-third nameplate, clean authentic B-roll cross-dissolves, gentle acoustic mastering ($-16.0\text{ LUFS}$), zero gaming or meme overlays.
   - Premium effects must NEVER bleed into Clean Testimonial mode.
2. **Acoustic Sound Design Standards**:
   - High-retention video requires procedural audio layering across 4 stems: Dialogue (A1), SFX (A2), Ducked Music Bed (A3), and Room Ambiance (A4).
   - Sound effects (clicks, pops, whooshes, sub-booms) must synchronize on-frame or lead visual keyframes by 1 frame ($33\text{ms}$).
   - Music bed must be dynamically sidechained to dialogue with static vocal formant carving ($-3\text{ dB}$ at $1.8\text{kHz}$).
3. **B-Roll Provenance & Legal Licensing Guardrails**:
   - All external B-roll and photographic assets must be legally sourced from approved royalty-free libraries (Pexels, Unsplash, CC BY-SA 4.0, or project-local assets).
   - Every asset used must be logged with source URL, author attribution, and license verification. Random unverified web images are strictly forbidden.
4. **Reference Intelligence Documentation Index**:
   - Prior to authoring any new edit proposals or render scripts, all agents must consult:
     - `docs/REFERENCE_ANALYSIS/` (Analyses of References 1, 2, 3 and Comparative Analysis)
     - `docs/REFERENCE_STYLE_BIBLE.md` (Design tokens, safe zones, typography scales)
     - `docs/MOTION_GRAPHICS_LIBRARY.md` (Component catalog & physics parameters)
     - `docs/SOUND_DESIGN_GUIDE.md` (Acoustic engineering & SFX catalog)
     - `docs/EDITING_MODES.md` (Mode 1 vs Mode 2 specifications)
     - `docs/TECHNOLOGY_AND_DEPENDENCY_AUDIT.md` (Dependency & performance audit)
     - `docs/GAP_ANALYSIS_AND_TEST_VIDEO_PLAN.md` (Test video implementation blueprint)
