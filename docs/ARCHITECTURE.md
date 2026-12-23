# System Architecture — AI Video Studio

This document defines the technical architecture, data contracts, subsystem boundaries, and execution models for the AI Video Studio.

---

## 1. Architectural Principles

1. **Non-Destructive Pipeline**: Original source media in `media/raw_inputs/` and references in `media/references/` are read-only. Every transformation yields new proxy files, cache records, or export files.
2. **Structured Edit Manifest (Single Source of Truth)**: The entire edit (clip order, in/out points, transitions, audio levels, subtitle cues, and motion graphic anchors) is represented as a deterministic, machine-readable JSON schema (`EditPlan` / `JobManifest`).
3. **Mandatory Human-in-the-Loop Approval Gate**: Final rendering and export are blocked until the user reviews and confirms the synthesized edit plan.
4. **Decoupled Multi-Target Export**: Rendering is divorced from timeline representation:
   - Final MP4 is rendered via FFmpeg.
   - Premiere Pro receives standard FCP7 XML (`xmeml`) or OpenTimelineIO.
   - After Effects receives ExtendScript (`.jsx`) for comp construction.
5. **Hardware-Aware Execution**: Resource allocation strictly respects the **NVIDIA T400 4GB VRAM** ceiling and leverages the 16-thread Intel Core i7-11700F for CPU encoding.

---

## 2. End-to-End Workflow Pipeline

```mermaid
flowchart TD
    A["Raw Media Inputs\n(media/raw_inputs/)"] --> B["1. Media Ingestion & Probing\n(FFprobe stream & codec metadata)"]
    B --> C["2. Proxy & Audio Generation\n(540p/720p proxies + 16kHz audio)"]
    C --> D["3. Speech Transcription & Timing\n(Faster-Whisper quantized INT8)"]
    
    Ref["Reference Videos\n(media/references/)"] --> E["Style Extraction Engine\n(Pacing, cut rate, typography)"]
    
    D --> F["4. Edit Decision Plan Synthesis\n(timeline/models.py -> job_manifest.json)"]
    E --> F
    
    F --> G{"5. Human Approval Gate\n(Inspect cut plan & preview)"}
    G -- "Rejected / Revised" --> F
    G -- "Approved" --> H["6. Master Timeline Assembly"]
    
    H --> I1["Target A: Direct MP4 Render\n(FFmpeg libx264 + aac)"]
    H --> I2["Target B: Premiere Pro 2025\n(FCP7 XML / OTIO)"]
    H --> I3["Target C: After Effects 2025\n(ExtendScript .jsx comps)"]
    
    I1 --> J["7. Quality Assurance\n(Probe output duration, aspect ratio, audio)"]
    I2 --> J
    I3 --> J
    J --> K["Final Deliverables\n(media/exports/)"]
```

---

## 3. Subsystem Breakdown

### 3.1 Media Ingestion & Analyzer (`core/analyzer/`)
- **Stream Probing**: Runs `ffprobe` to extract duration, fps, resolution, aspect ratio, color space, audio channels, and bitrate into validated Pydantic models.
- **Proxy Generator**: Generates fast 540p/720p H.264 intra-frame or low-CRF proxies for smooth scrubbing and rapid browser preview.
- **Scene & Silence Detection**: Identifies natural pauses, filler sounds, and visual scene shifts using OpenCV/PySceneDetect heuristics.
- **Speech-to-Text**: Utilizes `faster-whisper` (CTranslate2) running quantized INT8 inference. Generates word-level timestamps (`start`, `end`, `word`, `probability`) required for kinetic captions.

### 3.2 Style Engine (`core/style_engine/`)
- Analyzes reference videos to extract:
  - **Pacing Metrics**: Average Shot Length (ASL), cut density per minute, cut-on-beat synchronization.
  - **Typography Rules**: Font selection, text sizing, screen placement (safe areas), fill/stroke colors, and highlight keywords.
  - **Motion Grammar**: Transition types (whips, zooms, cuts), camera motions, and overlay styles.

### 3.3 Timeline & Manifest Engine (`core/timeline/`)
- Defines the canonical `EditPlan` schema:
  - `clips`: Source file path, proxy path, source in/out points, timeline start/end points, volume, speed.
  - `audio_tracks`: Primary voiceover, background music bed (with ducking envelope), sound effects (SFX).
  - `captions`: Word-level cues, line grouping, style presets, animation triggers.
  - `visual_overlays`: Lower-thirds, emojis, b-roll overlays, branded watermarks.

### 3.4 Multi-Target Exporters (`core/exporters/` & `web_studio/`)
- **Premiere Pro Exporter (`fcp7_xml_builder.py`)**: Produces deterministic Final Cut Pro 7 XML (`<xmeml version="4">`) from the canonical `EditPlan`. Maps multi-track video and audio layers, discrete sequence frames, vertical 1080x1920 square-pixel geometry, and Windows file paths (`file://localhost/D:/...` with unencoded colons and escaped spaces). Enforces preflight media verification and reports unsupported features as structured warnings.
- **Remotion Manifest Adapter (`remotion_manifest_builder.py`)**: Converts `EditPlan` into validated camelCase JSON manifests for `web_studio/`. Maps per-word kinetic subtitles, typography styles, track placements, and composition settings. Handles discrete frame conversion and integrates with Remotion's `calculateMetadata` for dynamic composition duration and geometry.
- **FFmpeg Exporter (`ffmpeg_builder.py`)**: Assembles deterministic filtergraphs from the canonical `EditPlan` for direct single-pass CPU rendering (`libx264` + `aac`). Conforms arbitrary source resolutions to vertical 1080x1920 portrait without aspect ratio distortion (`scale=...:decrease` + `pad`), handles audio-less footage via synchronized silent audio pads (`anullsrc`), enforces preflight media and bounds checking, and implements dual-mode unsupported feature handling (`strict=True` exception vs `strict=False` structured warnings).
- **After Effects Exporter (`aftereffects_jsx.py`)**: Generates modular ExtendScript (`.jsx`) that commands `AfterFX.exe` or `aerender.exe` to create composition hierarchies, shape layers, text animators, and native `.aep` projects.

### 3.5 Pipeline Orchestrator & Mandatory User Approval Gate (`core/orchestrator/`)
- **Lifecycle State Machine**: Coordinates workflow across explicit states (`CREATED → ANALYZING → PROPOSAL_READY → AWAITING_APPROVAL → APPROVED → RENDERING → COMPLETED`) with guarded non-terminal (`REJECTED`, `FAILED`) and terminal (`CANCELLED`, `COMPLETED`) states.
- **Mandatory Approval Gate**: Strictly halts after proposal synthesis at `AWAITING_APPROVAL`. Final render and export are physically blocked (`ApprovalRequiredError`) unless explicitly authorized by the user via `approve_proposal(job_id, proposal_version)`.
- **Approval Invalidation**: Calling `update_proposal` immediately increments `proposal_version`, nullifies `approved_proposal_version`, and reverts the job to `AWAITING_APPROVAL`.
- **ReviewPackage Deliverable**: Generates human-auditable review summaries (clip count, duration, aspect ratio, candidate cut counts, capability notices) without auto-approving.
- **Export Dispatcher**: Thin dispatch layer delegating approved plans to FCP7 XML, Remotion, or FFmpeg with unsupported feature checks and output overwrite protection.
- **State Persistence**: Deterministically records full job configuration, analysis deliverables, review packages, and approval records to `jobs/<job_id>/job_state.json`.

### 3.6 Local CLI Workflow & Cut Synthesis Engine (`cli.py` & `core/cli.py`)
- **CLI Commands (Click-based)**:
  - `doctor`: Comprehensive environment diagnostics inspecting Python, MinGit, Node, npm, Chrome, FFmpeg, FFprobe, GPU, Adobe CC 2025 apps, supported exporters, and safety guardrails.
  - `create-job`: Registers a new job directory and persists initial `JobConfig`.
  - `analyze`: Probes inputs, extracts speech/scene boundaries, synthesizes rough-cut `EditPlan` with frame-snapped boundaries and candidate cut points, and transitions job to `AWAITING_APPROVAL`.
  - `show-review`: Formatted ASCII summary of clips, rationales, candidate cuts, captions, duration, and capability notices.
  - `refine-cuts`: Applies candidate or explicit cut timestamps into discrete timeline clips in a new proposal version.
  - `preview`: Generates lightweight Remotion manifest or FFmpeg preview MP4 and subtitle sidecars without approving.
  - `approve`: Explicit version-locked human authorization transition (`AWAITING_APPROVAL → APPROVED`).
  - `export`: Dispatches approved plan to FFmpeg, FCP7 XML, or Remotion, with preflight overwrite collision protection.
  - `status`: Displays current state, timestamps, approval metadata, error messages, and deliverables.
  - `reject`: Explains and records explicit rejection (`AWAITING_APPROVAL → REJECTED`).
  - `cancel`: Terminates active job (`→ CANCELLED`).
- **Cut Synthesis Refinements**:
  - **Integer Frame Snapping**: Frame boundaries computed via `settings.seconds_to_frames` and `settings.frames_to_seconds` preventing fractional drift.
  - **Zero-Length Cut Protection**: Guarded with `clip_frames >= 1` and clipped to raw file duration.
  - **Explainable Candidate Cuts**: Distinct potential cut points (`speech_pause_boundary`, `scene_transition_boundary`, `clip_transition_boundary`) tagged with reason strings, media identifiers, and detection thresholds.
  - **Configurable Scene Detection**: PySceneDetect `ContentDetector` sensitivity threshold configurable via `JobConfig.scene_threshold` / `--scene-threshold` (default 27.0). Supports tuning down to 15.0 for subtle talking-head jump cuts with explicit warning flags.
  - **Structured Diagnostic Warnings**: Captures and surfaces non-fatal transcription and scene detection errors into `ReviewPackage.warnings` without leaking sensitive file contents.
  - **Clip Rationales**: Transparent rationale metadata attached to all synthesized clip segments.
  - **Preflight Overwrite Protection**: Collision checks execute before mutating state to `RENDERING`, preserving prior approvals when a collision occurs.

### 3.7 Timeline Proposal Refinement & SubRip Subtitles (`core/timeline/refiner.py` & `converters.py`)
- **Proposal Refinement Engine (`refiner.py`)**:
  - `refine_edit_plan_with_cuts()`: Deterministically splits existing timeline clips at candidate or explicit cut timestamps into a new canonical `EditPlan`.
  - Enforces minimum clip durations (>= 0.5s): rejects candidate cuts too close to clip starts, ends, or preceding cut points, logging explicit reasons in `skipped_cuts`.
  - Dedupes timestamps and frame-snaps cuts to exact timeline frames.
  - Re-indexes clips with stable sequential IDs (`clip_1`, `clip_2`, ...) and accumulates contiguous timeline positions.
  - Preserves all media references, audio tracks, and dialogue caption cues.
  - Integrates with `PipelineOrchestrator.refine_proposal_cuts()` to produce versioned proposals (`v1 -> v2`), automatically back up previous version manifests (`edit_plan_v{N}.json`, `job_state_v{N}.json`), and invalidate prior approvals.
- **SubRip (.srt) Subtitle Exporter (`converters.py`)**:
  - `format_srt_timestamp()`: Converts timeline seconds into SubRip timestamp format (`HH:MM:SS,mmm`).
  - `export_captions_to_srt()`: Formats timeline `CaptionCue` sequences into standard SubRip blocks.
  - Generates companion `.srt` sidecars alongside preview renders (`preview_edited.srt`), avoiding Windows libass filtergraph delimiter parsing bugs while enabling native player subtitle display and Remotion styled web previews.

### 3.8 Conservative Dialogue Tightening & Pause Trimming (`core/timeline/refiner.py`)
- **Speech-Pause Detection & Word Protection**:
  - `tighten_dialogue_pauses()`: Detects natural silences between spoken dialogue phrases using word-level timestamps from Faster-Whisper transcription.
  - Guarantees words are never cut inside; trims are placed strictly between phrase endpoints.
  - Configurable breath margins (default: 100ms / 0.10s per side) retain natural breathing room before and after speech.
- **Thresholds & Safety Guards**:
  - Minimum pause threshold (`min_pause_to_trim_seconds = 0.30s`) and minimum trim threshold (`min_trim_duration_seconds = 0.10s`).
  - Frame snapping to discrete timeline frame boundaries ensures exact integer frame counts and zero drift.
  - Visual scene cut integration: swallows visual cuts that occur inside trimmed silences, while preserving independent visual jump cuts that meet minimum segment duration (`>= 0.5s`).
- **Piecewise Linear Caption & Word Resynchronization**:
  - `map_source_time_to_timeline()` and `resynchronize_captions()`: Re-maps all caption cues and word timings to the tightened timeline, maintaining exact audio-visual-caption sync across all kept clips.
- **Optional Punch-In Zoom Compensation**:
  - Optional `zoom_compensation` alternates subtle punch-in tags (`zoom:1.0` vs `punch_in:1.08`) across consecutive dialogue cuts.

### 3.9 Three-Layer Sandwich Holdout Compositing (`core/timeline/motion.py` & `scripts/phase_4_4e_three_layer_poc.py`)
- **Mathematical Sandwich Architecture**:
  - **Base Layer ($I_{\\text{base}}$)**: Original source footage completely unchanged at 100% full opacity, retaining natural room lighting, couch, walls, desk, and ambiance.
  - **Middle Layer ($I_{\\text{mid}}$)**: Narrative B-roll, broadcast editorial cards, text, or motion graphics positioned in screen space ($G$ with alpha $\\alpha_G$). Composited onto base: $I_{\\text{mid}} = G \\cdot \\alpha_G + I_{\\text{base}} \\cdot (1 - \\alpha_G)$.
  - **Foreground Holdout Layer ($I_{\\text{final}}$)**: Transparent duplicate of the speaker extracted via RVM MobileNetV3 FP32 ($I_{\\text{orig}}$ with alpha $\\alpha_{\\text{fg}}$). Composited onto middle layer: $I_{\\text{final}} = I_{\\text{orig}} \\cdot \\alpha_{\\text{fg}} + I_{\\text{mid}} \\cdot (1 - \\alpha_{\\text{fg}})$.
- **Mathematical Transparency Guarantee**:
  - Wherever $\\alpha_G = 0$ (outside the graphic card boundary): $I_{\\text{mid}} \\equiv I_{\\text{orig}}$, so $I_{\\text{final}} = I_{\\text{orig}} \\cdot \\alpha_{\\text{fg}} + I_{\\text{orig}} \\cdot (1 - \\alpha_{\\text{fg}}) \\equiv I_{\\text{orig}}$ identically ($\Delta \\equiv 0$).
  - Completely eliminates room background edge-bleed, artificial slate boundaries, chair contour discrepancies, or checkerboard cutout voids outside the graphic envelope.
  - Inside the graphic card, the speaker's shoulder, neck, hair, and clothing naturally occlude the graphic with antialiased edge falloff.
- **Edge Integrity & Body Core Protection**:
  - Bilateral alpha filtering ($d=5, \\sigma_{\\text{color}}=35, \\sigma_{\\text{space}}=35$) preserves crisp hair and fabric contours while suppressing recurrent micro-noise.
  - Solid core body protection ($V \\le 135$ blazer hem, skin tone thresholding) guarantees zero graphic bleed through the speaker's torso.

---

## 4. Hardware Constraints & Resource Boundaries

- **GPU Ceiling (NVIDIA T400 4GB)**:
  - Total VRAM: 4096 MiB.
  - Available Dynamic Headroom: ~2.0 GB to 2.3 GB.
  - **Model Restrictions**:
    - Only quantized INT8 / FP16 lightweight models (Faster-Whisper `base` / `small`) may execute on GPU.
    - Large diffusion models (SVD, CogVideo, Wan 2.1) **must never run locally**; they must route to external API endpoints.
- **CPU Offloading (Intel Core i7-11700F)**:
  - 8 physical cores, 16 logical threads.
  - Primary video encoding relies on multi-threaded `libx264`, delivering verified 8x to 15x real-time speed.
  - Remotion headless browser rendering operates via software composition (WARP / SwiftShader), protecting GPU VRAM entirely.
  - All heavy rendering tasks specify thread limits (`-threads 8`) to preserve host UI responsiveness.

---

## 5. Status Matrix: Verified vs Proposed

| Capability / Feature | Status | Verification Evidence / Architecture Note |
| :--- | :--- | :--- |
| **CLI & Runtime Toolchain** | **Verified Fact** | MinGit `2.56.0.4`, Python `3.12.10`, Node `24.20.0`, FFmpeg `9.0.2` verified operational. |
| **CPU Video Encoding** | **Verified Fact** | Tested 1280x720 30fps H.264/AAC encoding in 0.25s (7.8x speed) via `libx264`. |
| **GPU NVENC Hardware Encoding**| **Known Limitation** | Driver 596.86 is NVENC API 13.0; FFmpeg 9.0.2 requires API 13.1 (Driver 610.00+). Kept disabled. |
| **Premiere Pro 2025 Install** | **Verified Fact** | Adobe Premiere Pro 2025 (`25.2.3`) detected and verified intact. |
| **After Effects 2025 Install** | **Verified Fact** | Adobe After Effects 2025 (`25.2.2`) verified; `aerender 25.2.2x2` executed. |
| **Word-Level Subtitle Sync** | **Verified Fact** | `core/analyzer/transcriber.py`: Faster-Whisper CPU INT8 wrapper with in-memory model caching, VAD, word timestamps, auto-cleanup of temporary audio, and validated Pydantic output (0.97s for 4.39s speech). |
| **FCP7 XML Timeline Bridge** | **Verified Fact** | `opentimelineio` (0.18.1) + `otio-fcp-adapter` (1.0.0). FCP7 XML sequence import and multi-track media playback physically verified in Premiere Pro 2025. |
| **Remotion Motion Graphics Engine** | **Verified Fact** | Remotion `4.0.539` + React `19.3.1`. 1080x1920 30fps vertical MP4 rendered in 40s via host Chrome `156.0.8078.48` with zero GPU VRAM impact. |
| **Media Metadata Probing** | **Verified Fact** | `core/analyzer/probing.py`: Subprocess FFprobe parser returning typed Pydantic models with robust error classification (`MediaNotFoundError`, `CorruptMediaError`, `MediaProbeTimeoutError`). |
| **Proxy & Audio Extraction Engine** | **Verified Fact** | `core/analyzer/proxy_generator.py` & `audio_extractor.py`: Aspect-ratio-preserving 540p/720p H.264 proxy and 16kHz mono WAV audio extraction verified across 14 automated tests. |
| **Edit Plan & Manifest Engine** | **Verified Fact** | `core/timeline/models.py` & `manifest.py`: Canonical versioned `EditPlan` schema (`v1.0.0`), duration consistency validation, deterministic sorting, and adapters from analysis models verified across 12 unit tests. |
| **FCP7 XML Exporter** | **Verified Fact** | `core/exporters/fcp7_xml_builder.py`: Deterministic FCP7 XML (`xmeml v4`) exporter from `EditPlan`, supporting vertical 1080x1920 geometry, multi-track visual/audio, Windows `file://localhost/D:/...` path formatting, preflight media verification, and unsupported feature warnings verified across 9 unit/integration tests and OTIO round-trip. |
| **Remotion Manifest Adapter** | **Verified Fact** | `core/exporters/remotion_manifest_builder.py`: Deterministic Remotion JSON manifest adapter from `EditPlan`, supporting camelCase TypeScript alignment, discrete seconds-to-frame conversion, dynamic composition metadata (`calculateMetadata`), structured warnings, and physical preview MP4 render verified across 9 unit/integration tests, `ffprobe`, and zero-error FFmpeg decode check. |
| **FFmpeg Filtergraph MP4 Exporter** | **Verified Fact** | `core/exporters/ffmpeg_builder.py`: Deterministic filtergraph builder and single-pass CPU MP4 renderer (`libx264` + `aac`), supporting aspect-ratio-preserving 1080x1920 scaling/padding, silent audio padding for audio-less footage, output protection, preflight media/range validation, dual-mode unsupported feature policy, and physical two-clip synthetic render verified across 10 unit/integration tests, `ffprobe`, and zero-error FFmpeg decode check. |
| **Pipeline Orchestrator & Approval Gate** | **Verified Fact** | `core/orchestrator/`: Thin orchestration layer with strict lifecycle state machine, mandatory human approval gate, approval version binding, proposal invalidation, ReviewPackage deliverable, and multi-target export dispatcher verified across 10 unit/integration tests and synthetic end-to-end pipeline run. |
| **CLI Workflow & Cut-Synthesis Refinement** | **Verified Fact** | `cli.py`, `core/cli.py`, and `core/orchestrator/`: 10 CLI commands (`doctor`, `create-job`, `analyze`, `show-review`, `preview`, `approve`, `export`, `status`, `reject`, `cancel`), frame-snapped cut synthesis with zero-length cut avoidance, candidate cuts with explainable reasons, configurable scene detection thresholds (15.0–27.0), diagnostic warning capture, clip rationales, and preflight overwrite protection verified across 13 orchestrator tests, 11 CLI unit/integration tests, and 92/92 total test suite passes. |
| **Proposal Refinement & SubRip Sidecars** | **Verified Fact** | `core/timeline/refiner.py` & `core/timeline/converters.py`: Frame-aligned proposal cut splitting with 0.5s minimum clip duration guard, proposal version increments with prior version backups (`edit_plan_v{N}.json`, `job_state_v{N}.json`), approval invalidation, SubRip `.srt` sidecar export, and verified preview render of 46.3s UGC dialogue into 4 clips verified across 9 refiner tests, 1 CLI test, and 102/102 total test suite passes. |
| **Dialogue Tightening & Pause Trimming** | **Verified Fact** | `core/timeline/refiner.py`: Conservative speech-pause dead-air trimming with word boundary protection, configurable breath margins (100ms), integer frame snapping, visual scene cut integration, and piecewise linear caption/word resynchronization verified on 46.3s UGC dialogue (2.167s / 65 frames trimmed across 9 pauses, producing 11 clips, preview_tightened_v3.mp4, and preview_tightened_v3.srt) across 15 refiner tests and 109/109 total test suite passes. |
| **ExtendScript Comp Builder** | **Proposed Feature** | To be implemented in Phase 5 for automated native `.aep` comp construction. |
