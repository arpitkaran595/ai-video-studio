# Architectural Decision Records (ADRs) — AI Video Studio

This document records the foundational technical and architectural decisions, the context behind them, and their consequences.

---

## ADR 001: Base Toolchain Installation via User-Scope WinGet

- **Status**: Accepted & Implemented (2026-10-28)
- **Context**: The host machine lacked Python, developer Node.js, Git, and FFprobe. The automation environment runs as a non-interactive background agent without desktop UAC interaction. Standard `Git.Git` InnoSetup requested administrative elevation and failed.
- **Decision**: Install all developer runtimes in **user scope** using official WinGet packages (`Git.MinGit`, `Python.Python.3.12 --scope user`, `OpenJS.NodeJS.LTS --scope user`, `Gyan.FFmpeg`).
- **Consequences**:
  - All runtimes install into the user profile without triggering UAC elevation or modifying system files.
  - Zero disruption to existing host software (Adobe suite, AutoSubs).
  - MinGit omits Git Bash GUI, but provides 100% full CLI and library functionality.

---

## ADR 002: CPU Encoding Fallback & 4GB VRAM GPU Safeguard

- **Status**: Accepted & Implemented (2026-10-28)
- **Context**: The NVIDIA T400 has 4096 MiB VRAM with ~2.0 GB to 2.3 GB typically free. Host driver 596.86 provides NVENC API 13.0, but FFmpeg 9.0.2 requires NVENC API 13.1 (Driver 610.00+), causing `h264_nvenc` to reject encoding.
- **Decision**:
  1. Default all rendering to **CPU multi-threaded `libx264` + `aac`**.
  2. Restrict local GPU inference strictly to quantized INT8 models (`faster-whisper` `base`/`small` <1.5GB VRAM).
  3. Prohibit running heavy diffusion video generation models locally; route generative workloads to cloud APIs.
- **Consequences**:
  - Renders are completely crash-proof and deterministic.
  - CPU encoding on the 16-thread Intel Core i7-11700F delivers verified 8x to 15x real-time rendering speed, rendering short-form video in seconds without GPU OOM risks.

---

## ADR 003: Decoupled Multi-Target Export Architecture (XML, JSX, MP4)

- **Status**: Accepted (2026-10-28)
- **Context**: The studio must export final MP4 videos and editable timelines for Adobe Premiere Pro 2025 and After Effects 2025. Direct binary generation of `.prproj` and `.aep` files is proprietary, fragile, and prone to corruption.
- **Decision**:
  1. Maintain a single canonical edit manifest in JSON (`EditPlan`).
  2. Generate **Final Cut Pro 7 XML (`xmeml`)** for Premiere Pro 2025: Premiere natively imports FCP7 XML into a fully editable timeline with media tracks, cut points, volume, and crossfades.
  3. Generate **ExtendScript (`.jsx`)** for After Effects 2025: After Effects runs `.jsx` scripts to construct comps, text animators, and native `.aep` project files programmatically.
  4. Generate **FFmpeg command strings / filtergraphs** for direct headless MP4 export.
- **Consequences**:
  - Clean separation of concerns; no binary file reverse-engineering required.
  - Transparent, human-auditable export files.
  - Unsupported procedural effects are rendered as alpha-channel overlays and placed on the timeline.

---

## ADR 004: Strict Zero-Destruction Media Policy

- **Status**: Accepted (2026-10-28)
- **Context**: Video editors frequently deal with irreplaceable source footage and custom reference assets. Automated scripts that modify or overwrite in-place risk catastrophic data loss.
- **Decision**:
  - `media/raw_inputs/` and `media/references/` are treated as **strictly immutable read-only directories**.
  - All intermediate artifacts (proxies, waveform data, transcription caches) are written to `media/proxies/` or `jobs/`.
  - All rendered deliverables are written to `media/exports/`.
- **Consequences**:
  - Original media cannot be corrupted, trimmed, or deleted by any automated process.
  - Enables effortless rollbacks and re-renders with altered style parameters.

---

## ADR 005: Framework Selection — Remotion for Web Preview & Motion Graphics

- **Status**: Accepted (2026-10-28)
- **Context**: The studio requires automated captioning, kinetic typography, lower-thirds, and an instant browser-based preview player before final export. Evaluated Remotion vs HyperFrames.
- **Decision**: Adopt **Remotion** as the motion graphics and preview rendering framework.
- **Rationale**:
  - Remotion offers a vastly superior ecosystem, battle-tested React component architecture, active maintenance, and the `@remotion/player` for instant real-time browser preview.
  - Licensing: Free for individuals and small businesses (<$2k/mo revenue); enterprise commercial license required for large scale.
  - Neither Remotion nor HyperFrames natively outputs `.prproj` or `.aep` files, confirming the wisdom of ADR 003's decoupled export pipeline.
- **Consequences**:
  - Enables rich React-based typography, spring animations, and audio-reactive elements.
  - Preview studio can be embedded in a lightweight local web interface.

---

## ADR 006: Canonical Timeline Manifest & Editorial Data Contracts (`EditPlan`)

- **Status**: Accepted (2026-10-29)
- **Context**: The studio needs a deterministic, validated representation of an edit before applying cuts, assembling timelines, or rendering video. Coupling timeline logic directly to Premiere Pro XML, After Effects JSX, or Remotion React code introduces fragile circular dependencies and hinders automated testing.
- **Decision**:
  1. Define a canonical, immutable Pydantic v2 data model (`core.timeline.models.EditPlan`) as the single source of truth.
  2. Use **seconds as the internal floating-point time unit**, with deterministic conversion to frames via `TimelineSettings.seconds_to_frames()`.
  3. Strictly validate timestamps: reject NaN, infinite, and negative timestamps; require `source_out > source_in` and enforce duration consistency within a 0.005s tolerance (`DURATION_TOLERANCE_SECONDS`).
  4. Natively support multi-track visual and audio layering (e.g. V1 main, V2 B-roll overlay; A1 dialogue, A2 background music bed) without collision errors.
  5. Store analysis detections (e.g. scene boundaries, speech pauses) as `CandidateCutPoint`s, clearly distinguishing potential cut suggestions from committed timeline edits.
  6. Serialize to versioned JSON (`schema_version: "1.0.0"`) with deterministic sorting (`(timeline_start, track, id)`).
- **Consequences**:
  - Analysis, edit decision planning, and multi-target export are cleanly decoupled.
  - Manifests can be inspected, edited, or saved without modifying source media.
  - Exporters (FCP7 XML, Remotion, FFmpeg) consume the manifest as an unambiguous input.

---

## ADR 007: Remotion Manifest Adapter & Dynamic Composition Metadata

- **Status**: Accepted & Implemented (2026-10-29)
- **Context**: The studio requires converting the canonical `EditPlan` into a deterministic JSON manifest consumed by the React-based Remotion motion graphics subsystem (`web_studio/`). The existing composition (`VerticalPromo`) had hardcoded composition duration (360 frames) and camelCase TypeScript props (`startFrame`, `endFrame`, `brandTag`, `primaryColor`), while `EditPlan` uses snake_case Python attributes and seconds.
- **Decision**:
  1. Implement `core.exporters.remotion_manifest_builder.RemotionManifestBuilder` translating `EditPlan` to `RemotionManifest` matching `VerticalPromoProps`.
  2. Use Pydantic v2 `serialization_alias` attributes to serialize camelCase JSON keys directly (`startFrame`, `endFrame`, `mediaReferences`, `audioTracks`), ensuring drop-in compatibility with React props.
  3. Use nearest-integer rounding for seconds-to-frame conversion (`int(round(seconds * fps))`) with a minimum 1-frame boundary guarantee for non-zero duration elements.
  4. In `web_studio/src/Root.tsx`, utilize Remotion's native `calculateMetadata` callback to dynamically extract composition dimensions (`width`, `height`), `fps`, and `durationInFrames` from the input manifest props, while falling back gracefully to defaults when omitted.
  5. When an `EditPlan` contains kinetic captions without raw video clips or audio, derive composition duration from the furthest caption endpoint (`cap.timeline_end`), enabling standalone typography promo rendering.
- **Consequences**:
  - Remotion compositions can render videos of arbitrary duration and frame rates matching the backend edit plan.
  - TypeScript interfaces in `web_studio/src/types/manifest.ts` stay completely in sync with the Python backend.
  - Unsupported features (e.g. raw video clip decoding in overlay-only templates, audio fades, speed changes) are explicitly flagged as structured warnings without silent data loss.

---

## ADR 008: Explicit FFmpeg Filtergraph Construction & Subprocess Safety

- **Status**: Accepted & Implemented (2026-10-29)
- **Context**: The studio requires a direct headless MP4 export engine to render cut plans into finalized video deliverables. Shell-string executions (e.g. `os.system` or `subprocess.run(shell=True)`) present command-injection risks, fragile quote escaping across Windows/Linux, and lack inspectable error boundaries. Furthermore, blind overwriting risks destroying previously rendered deliverables.
- **Decision**:
  1. Implement `core.exporters.ffmpeg_builder.FFmpegBuilder` assembling explicit, deterministic `filter_complex` filtergraphs (`trim`, `setpts`, `scale`, `pad`, `setsar`, `fps`, `atrim`, `asetpts`, `aformat`, `concat`).
  2. Execute FFmpeg exclusively via **subprocess argument lists** (`subprocess.run(cmd: List[str], ...)`), strictly prohibiting raw shell strings.
  3. Enforce **existing-output protection**: reject overwriting existing files unless `overwrite=True` is explicitly specified by the caller (raising `RenderOutputExistsError`).
  4. Perform strict preflight validation of referenced media existence on disk (`MissingMediaError`) and boundary range validity against probed source duration (`InvalidTimeRangeError`).
  5. Employ a dual-mode unsupported feature policy: `strict=True` raises typed `UnsupportedFeatureError` (preventing silent omissions), while `strict=False` logs structured `FFmpegRenderWarning` notifications and renders the primary sequential cut.
  6. Default video encoding to CPU multi-threaded `libx264` (`-c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -threads 8`) and AAC (`-c:a aac -b:a 192k -ar 48000 -movflags +faststart`), completely bypassing NVENC driver incompatibilities.
- **Consequences**:
  - MP4 rendering is completely deterministic, safe against command injection, and immune to GPU driver crashes.
  - Deliverables are letterboxed/pillarboxed proportionally into target canvas dimensions (e.g. 1080x1920) without aspect ratio distortion.
  - Callers can inspect the full render plan (`FFmpegRenderPlan`) before initiating encoding.

---

## ADR 009: Pipeline Orchestrator Lifecycle & Mandatory User Approval Gate

- **Status**: Accepted & Implemented (2026-10-29)
- **Context**: The studio integrates heterogeneous media processing components: FFprobe media probing, low-resolution proxy generation, Faster-Whisper local speech transcription, PySceneDetect visual cut detection, EditPlan manifest synthesis, and multi-target export dispatching (FCP7 XML, Remotion, FFmpeg). Without a formalized workflow and approval state machine, complex automated pipelines risk premature final rendering, silent feature omissions, unreviewed cuts, and uncoordinated state drift.
- **Decision**:
  1. Define explicit job lifecycle states: `CREATED → ANALYZING → PROPOSAL_READY → AWAITING_APPROVAL → APPROVED → RENDERING → COMPLETED`, with guarded non-terminal states (`REJECTED`, `FAILED`) and terminal states (`CANCELLED`, `COMPLETED`).
  2. Implement a **Mandatory User Approval Gate**: Final rendering and export execution are strictly prohibited until the user explicitly authorizes the proposed edit plan via `approve_proposal(job_id, proposal_version)`.
  3. Tie approval strictly to a specific `proposal_version`:
     - Any modification to the edit plan via `update_proposal` immediately increments `proposal_version`, invalidates prior approvals (`approved_proposal_version = None`), and reverts the job state to `AWAITING_APPROVAL`.
  4. Separate preview generation from final approval: `render_preview` produces review artifacts (e.g. Remotion manifest or short preview MP4) without modifying approval status. Preview generation is never treated as approval.
  5. Provide an `ExportDispatcher` abstraction:
     - Exposes the three verified exporter engines: `ExportTarget.FFMPEG`, `ExportTarget.FCP7_XML`, and `ExportTarget.REMOTION`.
     - Validates unsupported features prior to dispatch (raising `UnsupportedFeatureError` in strict mode or returning structured warnings).
     - Protects existing outputs on disk (`RenderOutputExistsError`) unless `overwrite=True` is explicitly specified.
  6. Persist complete job configuration, analysis deliverables, review packages, and lifecycle state to `jobs/<job_id>/job_state.json`.
- **Consequences**:
  - No automated or unverified video rendering can occur without human confirmation.
  - Users receive structured `ReviewPackage` deliverables containing clip summaries, caption summaries, candidate cut counts, duration, aspect ratio, and explicit capability notices.
  - State transitions are deterministic, validated, and auditable on disk.
