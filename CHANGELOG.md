# Changelog — AI Video Studio

All notable changes, phase completions, and architectural milestones are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Planned
- **Initial Baseline Commit**: Awaiting user approval of Git author identity (`user.name` and `user.email`).
- **Phase 5**: Extended Audio Pipeline (Music Bed Mixing & Ducking) & Interactive Web Studio.

---

## [0.16.0] — 2026-10-29 (Phase 4.3 Reference Video Style Engine & Orchestrator Integration)

### Added
- **Reference Video Analysis Engine (`core/style_engine/`)**:
  - `ReferenceVideoAnalyzer` (`core/style_engine/analyzer.py`): Multi-pass visual and pacing extraction analyzing cut frequencies, shot length percentiles, framing distributions, dominant color palettes, and audio energy/loudness metrics.
  - Pydantic Data Models (`core/style_engine/models.py`): Validated schema models for `ReferenceStyleReport`, `CombinedReferenceProfile`, `SourceEditMetrics`, `MetricComparison`, `CandidateAdjustment`, and `StyleMatchReport`.
  - Style Matching & Adaptation (`core/style_engine/matcher.py`):
    - `build_combined_reference_profile()`: Aggregates multiple reference video reports with harmonic and weighted metric combinations.
    - `compare_metrics()`: Evaluates source edits against reference profiles, calculating delta percentages and directional guidance.
    - `propose_candidate_adjustments()`: Generates actionable, non-destructive editing adjustments.
    - `build_candidate_style_edit_plan()`: Synthesizes a separate isolated candidate edit plan.
    - `render_candidate_style_preview()`: Renders candidate preview MP4s using FFmpeg without touching active proposals.
  - Package Interface (`core/style_engine/__init__.py`): Exports 27 public models, errors, and utility functions.
- **Pipeline Orchestrator & CLI Integration (`core/orchestrator/engine.py` & `core/cli.py`)**:
  - `PipelineOrchestrator.analyze_reference_style()`: Analyzes reference video files, extracts keyframes, and saves structured style reports.
  - `PipelineOrchestrator.match_style_proposal()`: Generates style comparison reports and candidate adjustment manifests with isolated candidate preview rendering.
  - Click CLI Commands:
    - `analyze-reference`: CLI tool for inspecting and generating reference style reports.
    - `combine-references`: Aggregates multiple reference reports into a unified profile.
    - `match-style`: Evaluates a job's edit plan against reference profiles and optionally renders preview MP4s.
    - `show-style-match`: Displays formatted style match reports and candidate adjustments.
- **Automated Verification**:
  - Full repo regression suite: **128 / 128 tests passing in 20.37s**.
  - Style Engine test suite (`tests/test_style_engine.py`): **19 / 19 tests passing**.
  - TypeScript check: 0 errors.

---

## [0.15.0] — 2026-10-29 (Phase 4.2C Genuine Dialogue Tightening with Safe Pause Trimming)

### Added
- **Conservative Dialogue Tightening Engine (`core/timeline/refiner.py`)**:
  - `tighten_dialogue_pauses()`: Detects natural inter-phrase pauses between speech segments using word-level timestamps from Faster-Whisper dialogue transcription.
  - **Word Boundary Protection**: Spoken words are never cut inside; pauses are identified between phrase endings and subsequent phrase starts.
  - **Configurable Breath Margins**: Retains a configurable breathing room buffer around speech (default: `100ms` / 0.10s per side). Trim intervals are calculated strictly outside the breath margins: $[t_{\text{end}} + \text{margin},\, t_{\text{start}} - \text{margin}]$.
  - **Pause Duration & Minimum Trim Filtering**: Configurable minimum pause threshold (`min_pause_to_trim_seconds = 0.30s`) and minimum trim threshold (`min_trim_duration_seconds = 0.10s`). Pauses failing thresholds are skipped and recorded in `skipped_cuts` with human-readable rationale.
  - **Discrete Frame Alignment**: Frame-snaps all trim start and end boundaries to discrete timeline frames using `settings.seconds_to_frames` and `settings.frames_to_seconds`. Clip durations and cut boundaries are exact frame multiples with zero rounding drift.
  - **Visual Scene Cut Integration**: Evaluates candidate visual scene cuts against kept segments. Scene cuts that fall inside trimmed dead air are cleanly excised with the silence; cuts that fall within kept segments and meet minimum segment duration (`>= 0.5s`) are preserved as independent visual transitions.
  - **Caption & Word Resynchronization**: Implemented `map_source_time_to_timeline()` and `resynchronize_captions()` using piecewise linear time mapping. All 20 caption cues and 149 word cues are monotonically shifted to align with the tightened timeline, maintaining 100% audio-visual-subtitle synchronization.
  - **Optional Punch-In Zoom Compensation**: Added optional `zoom_compensation` (default: `False`). When enabled, alternates subtle punch-in tags (`zoom:1.0` vs `punch_in:1.08`) across consecutive dialogue cuts.
- **Pipeline Orchestrator & CLI Integration (`core/orchestrator/engine.py` & `core/cli.py`)**:
  - `PipelineOrchestrator.refine_proposal_cuts()`: Extended with `trim_speech_pauses: bool = False`, `breath_margin_seconds: float = 0.10`, `min_pause_to_trim_seconds: float = 0.30`, and `zoom_compensation: bool = False`. Default remains strictly non-trimming (`False`).
  - `cli.py refine-cuts`: Added flags `--trim-pauses / --no-trim-pauses`, `--breath-margin`, `--min-pause`, and `--zoom-compensation`. Outputs formatted dialogue tightening summaries detailing duration saved, trimmed intervals with word boundaries, retained breath margins, and skipped pauses.
- **Real-World Verification on `jobs/rough-cut-test-02`**:
  - Target media: 46.300s UGC dialogue video `media/test_inputs/rough_cut_test.mp4`.
  - Proposal advanced from `v2` (4 split clips, 0 trim) to `v3` (11 clips, 9 trimmed speech pauses).
  - **Measured Runtime Reduction**: $46.300\text{s} \to 44.133\text{s}$ ($1389 \to 1324$ frames @ 30fps), removing **2.167s (65 frames)** of dead air.
  - Trimmed intervals:
    - Trim 1: $[8.600, 8.867]$ (0.267s, 8f) between "flat." and "Same"
    - Trim 2: $[11.767, 11.967]$ (0.200s, 6f) between ".m." and "Total"
    - Trim 3: $[13.100, 13.333]$ (0.233s, 7f) between "energy." and "My" (swallows Visual Cut #1 @ 13.28s)
    - Trim 4: $[19.300, 19.533]$ (0.233s, 7f) between "one." and "I"
    - Trim 5: $[20.900, 21.033]$ (0.133s, 4f) between "honestly." and "But"
    - Trim 6: $[23.567, 23.867]$ (0.300s, 9f) between "deck" and "and"
    - Trim 7: $[34.600, 34.833]$ (0.233s, 7f) between "Friday." and "We're"
    - Trim 8: $[38.267, 38.600]$ (0.333s, 10f) between "to." and "And"
    - Trim 9: $[43.333, 43.567]$ (0.233s, 7f) between "ridiculous." and "If"
  - Preserved Visual Cut #3 @ 29.133s (inside "It's" with no silence) as a preserved untrimmed visual jump cut.
  - Skipped Visual Cut #2 @ 21.133s (only 0.10s after Trim 5, violating min clip duration 0.5s).
  - Generated `jobs/rough-cut-test-02/preview_tightened_v3.mp4` and `preview_tightened_v3.srt`.
  - Verified with FFprobe: 1080x1920 (9:16), 30fps, 44.134s, H.264 video, AAC stereo audio.
  - Bitstream decode validation: `ffmpeg -v error -i ... -f null -` passed with exit code 0 (zero errors).
  - Source video `media/test_inputs/rough_cut_test.mp4` verified 100% unmodified.
  - Job status verified: strictly preserved in `AWAITING_APPROVAL` with `proposal_version = 3`.
- **Automated Verification Suite (`tests/test_refiner.py` & `tests/test_cli.py`)**:
  - Added 6 new unit tests in `tests/test_refiner.py` and 1 integration test in `tests/test_cli.py`.
  - Full repo regression suite: **109/109 tests passing in 17.0s**.

---

## [0.14.0] — 2026-10-29 (Phase 4.2B Actual Edited Preview with Cuts and Captions)

### Added
- **Deterministic Proposal Refinement (`core/timeline/refiner.py`)**:
  - `refine_edit_plan_with_cuts()`: Converts advisory candidate cut points or explicit timestamps into concrete timeline clips in a new canonical `EditPlan`.
  - Discrete frame snapping via `settings.seconds_to_frames` and `settings.frames_to_seconds`.
  - Minimum clip duration enforcement (`min_clip_duration_seconds=0.5s`): segments < 0.5s are safely skipped and logged in `skipped_cuts`.
  - Boundary and duplicate protection rejecting negative, out-of-range, and duplicate timestamps.
  - Re-indexes clips with stable sequential IDs (`clip_1`, `clip_2`, ...), updates accumulated timeline positions, and preserves media references, audio tracks, and caption cues intact.
  - Configurable cut sources: supports explicit cuts, source filtering (`scenedetect`, `speech_pause`, `all`), or default behavior (auto-selecting visual `scenedetect` jump cuts).
- **SubRip (.srt) Subtitle Exporter (`core/timeline/converters.py`)**:
  - `format_srt_timestamp()`: Millisecond-precision SubRip timestamp formatter (`HH:MM:SS,mmm`).
  - `export_captions_to_srt()`: Formats timeline `CaptionCue` sequences into standard `.srt` subtitle files.
  - Integrated into `PipelineOrchestrator.render_preview()`: Automatically exports companion `.srt` sidecars alongside preview deliverables (`preview_edited.srt`).
- **Pipeline Orchestrator & CLI Cut Refinement (`core/orchestrator/engine.py` & `core/cli.py`)**:
  - `refine_proposal_cuts()` in `PipelineOrchestrator`.
  - Automated manifest backups: Preserves previous `edit_plan_v{N}.json` and `job_state_v{N}.json` before overwriting.
  - State machine updates: Supports self-transition on `JobStatus.AWAITING_APPROVAL` for proposal revisions, increments `proposal_version` (`v1 -> v2`), and invalidates prior approvals.
  - Added CLI `refine-cuts` command with `--job-dir`, `--cut`, `--source`, and `--min-duration`.
  - Enhanced `preview` command to report subtitle sidecar files and caption rendering guidance.
- **Real-World Verification on `rough-cut-test-02`**:
  - Refined UGC clip `media/test_inputs/rough_cut_test.mp4`: split 1 clip into 4 contiguous clips using 3 visual jump cuts (`13.267s`, `21.133s`, `29.133s`).
  - Rendered preview `jobs/rough-cut-test-02/preview_edited.mp4` and sidecar `preview_edited.srt`.
  - Verified with `ffprobe`: 1080x1920 (9:16 portrait), 30fps, 46.300000s duration, 1389 frames.
  - Verified with full bitstream decode `ffmpeg -v error -i ... -f null -`: Exit code 0, 0 errors.
  - Job status strictly preserved in `AWAITING_APPROVAL`.
- **Automated Verification Suite (`tests/test_refiner.py` & `tests/test_cli.py`)**:
  - Added 9 unit tests in `tests/test_refiner.py` and 1 integration test in `tests/test_cli.py`.
  - Full repo regression suite: **102/102 tests passing in 15.6s**.
  - TypeScript compilation: `cd web_studio; npx.cmd tsc --noEmit` passing with 0 errors.

---

## [0.13.1] — 2026-10-29 (Transcription Parameter Fix & Configurable Scene Detection)

### Fixed
- **Speech Transcription Integration (`core/orchestrator/engine.py`)**:
  - Corrected keyword argument in `transcribe()` invocation from `audio_or_video_path=meta.file_path` to `source_path=meta.file_path`, resolving a `TypeError` that was previously swallowed.
  - Replaced silent exception handling with structured warning logging into `ReviewPackage.warnings`, ensuring unexpected programming or media processing errors are surfaced cleanly without leaking file contents or secrets.

### Added
- **Configurable Scene Detection Threshold (`core/orchestrator/models.py`, `core/cli.py`, `core/orchestrator/engine.py`)**:
  - Added `scene_threshold: Optional[float] = None` to `JobConfig` and `--scene-threshold` option to the CLI (default: 27.0).
  - Enables tuning sensitivity for talking-head / UGC single-camera jump cuts down to 15.0 while maintaining full backward compatibility.
  - Added warning notice when operating under low detection thresholds (<20.0) regarding potential false positives on camera motion or lighting changes.
  - Attached detection threshold metadata to all generated `CandidateCutPoint` records.
- **Safe Verification on Real-World Media (`jobs/rough-cut-test-02`)**:
  - Tested 46.3s UGC dialogue clip (`rough_cut_test.mp4`): synthesized 20 dialogue caption cues, 11 natural speech pause candidate cuts (>=0.25s), and 3 visual jump cuts (13.280s, 21.121s, 29.129s @ threshold 15.0).
  - Preserved original `jobs/rough-cut-test-01/` with full backup in `backup_pre_fix/`.
- **Automated Regression Tests (`tests/test_pipeline_orchestrator.py` & `tests/test_cli.py`)**:
  - Added tests verifying `source_path` parameter passing, diagnostic warning capture on unexpected transcription failures, default vs custom scene threshold propagation, and CLI `--scene-threshold` flag.
  - Total test count expanded to **92/92 passing** in 15.32s.

---

## [0.13.0] — 2026-10-29 (Phase 4.2A CLI Workflow & Cut-Synthesis Refinement Implemented & Verified)

### Added
- **Unified Click CLI (`cli.py`, `core/cli.py`, `core/__init__.py`)**:
  - Implemented 10 CLI commands: `doctor`, `create-job`, `analyze`, `show-review`, `preview`, `approve`, `export`, `status`, `reject`, and `cancel`.
  - Diagnostics command (`doctor`) reporting platform architecture, Python runtime, MinGit, Node, npm, Google Chrome, FFmpeg, FFprobe, GPU status, Adobe CC 2025 apps, supported exporters, and safety guardrails.
  - Review command (`show-review`) formatting ASCII review package with clip counts, durations, rationales, candidate cuts, captions, and capability notices.
  - Preview command (`preview`) generating lightweight Remotion manifest or FFmpeg preview MP4 without altering approval state.
  - Approval command (`approve`) enforcing version-locked authorization with explicit confirmation flag (`-y`) or interactive prompt.
  - Export command (`export`) dispatching approved plans to FFmpeg, FCP7 XML, or Remotion, with preflight overwrite collision protection.
- **Deterministic Cut-Synthesis Refinements (`core/orchestrator/engine.py` & `models.py`)**:
  - Integer frame snapping via `settings.seconds_to_frames` and `settings.frames_to_seconds`, preventing fractional drift.
  - Zero-length cut avoidance (`clip_frames >= 1`) and bounds clamping against raw source media duration.
  - Distinct candidate cut points extracted for speech pauses (`pause_len >= 0.25s`), scene transitions, and clip boundaries with human-auditable reason strings and media tags.
  - Transparent clip rationale metadata attached to all synthesized clip segments in `EditPlan` and `ReviewPackage`.
  - Preflight collision check performed prior to `RENDERING` state mutation, preventing existing files from invalidating approval status.
- **Automated Verification Suite (`tests/test_cli.py`)**:
  - 10 automated unit and integration tests using `click.testing.CliRunner` covering diagnostics, job creation, analysis/review formatting, approval gate enforcement, version mismatch rejection, preview neutrality, approved export, destination collision protection, rejection/cancellation lifecycle, and status display.
  - Full repo regression suite: **88/88 tests passing in 16.64s**.
  - TypeScript compilation: `cd web_studio; npx.cmd tsc --noEmit` passing with 0 errors.

---

## [0.12.0] — 2026-10-29 (Phase 4.1 Pipeline Orchestrator & Mandatory User Approval Gate Implemented & Verified)

### Added
- **Workflow Orchestrator Subsystem (`core/orchestrator/` & `core/analyzer/scene_detector.py`)**:
  - Implemented `PipelineOrchestrator` coordinating media probing, proxy generation, Faster-Whisper transcription, PySceneDetect cut detection, EditPlan synthesis, review package generation, and export dispatching.
  - Implemented strict 7-step lifecycle state machine (`core/orchestrator/state_machine.py`):
    `CREATED → ANALYZING → PROPOSAL_READY → AWAITING_APPROVAL → APPROVED → RENDERING → COMPLETED`
    with safe non-terminal branches (`REJECTED`, `FAILED`) and terminal branches (`CANCELLED`, `COMPLETED`).
  - Mandatory User Approval Gate (`core/orchestrator/engine.py`):
    - Zero auto-approval: Proposal generation strictly halts at `AWAITING_APPROVAL`.
    - Final rendering and export are physically blocked (`ApprovalRequiredError`) unless explicitly authorized.
    - Version-bound approval: `approve_proposal(job_id, proposal_version)` locks approval strictly to the current proposal version.
    - Proposal edit invalidation: Calling `update_proposal()` immediately increments `proposal_version`, nullifies `approved_proposal_version`, and returns the job to `AWAITING_APPROVAL`.
    - Decoupled preview rendering: `render_preview()` creates reviewable assets (Remotion manifest or preview MP4) without modifying approval status.
  - Multi-Target Export Dispatcher (`core/orchestrator/dispatcher.py`):
    - Dispatches approved edit plans to `ExportTarget.FCP7_XML`, `ExportTarget.REMOTION`, or `ExportTarget.FFMPEG`.
    - Enforces preflight output collision protection (`RenderOutputExistsError` when destination file exists and `overwrite=False`).
    - Validates unsupported features prior to export, raising `UnsupportedFeatureError` in strict mode or returning structured warnings.
  - PySceneDetect Integration (`core/analyzer/scene_detector.py`):
    - Wrapped PySceneDetect `ContentDetector` to extract cut point timestamps in seconds without circular dependencies.
  - Deterministic State Persistence:
    - Persists complete job record, configuration, review package, and timestamps to `jobs/<job_id>/job_state.json`.
  - Pydantic models: `JobConfig`, `JobState`, `JobStatus`, `ExportTarget`, `ReviewPackage`, `ClipSummary`, `CaptionSummary`, and `ExportResult`.
  - Typed exceptions: `OrchestratorError`, `InvalidStateTransitionError`, `ApprovalRequiredError`, `ApprovalInvalidatedError`, `JobCancelledError`, `ExportDispatchError`, and `UnsupportedExportTargetError`.
- **Synthetic End-to-End Pipeline Verification (`jobs/test_phase4_1/job_10_e2e/final_assembly.mp4`)**:
  - Executed end-to-end pipeline: `create_job` → `run_analysis` (generated proxies and ReviewPackage) → verified export blocked before approval → `approve_proposal(proposal_version=1)` → `execute_export(target=FFMPEG)` → `final_assembly.mp4`.
  - Probed with `ffprobe`: confirmed 1080x1920 resolution, 30.0 fps, 2.500000s duration, H.264 video, and AAC audio.
  - Bitstream decode validation via `ffmpeg -v error -i ... -f null -`: Exit code 0, exactly 0 decode errors.
- **Architectural Decision Record (ADR 009 in `docs/DECISIONS.md`)**:
  - Documented pipeline orchestrator lifecycle, mandatory approval gate, approval version binding, approval invalidation upon plan mutation, and multi-target dispatch safeguards.
- **Automated Verification Suite (`tests/test_pipeline_orchestrator.py`)**:
  - Added 10 automated unit and integration tests covering valid state transitions, illegal transition blocks, persistence/reload, version-bound approvals, approval invalidation after proposal edits, final render blocked before approval, cancellation/failure handling, preview approval neutrality, overwrite protection, and synthetic end-to-end pipeline execution.
  - Full repo regression suite: **78/78 tests passing in 13.01s**.
  - TypeScript compilation: `cd web_studio; npx.cmd tsc --noEmit` passing with 0 errors.

---

## [0.11.0] — 2026-10-29 (Phase 3.4C Direct FFmpeg Filtergraph & MP4 Exporter Implemented & Verified)

### Added
- **Direct FFmpeg Filtergraph & MP4 Exporter Subsystem (`core/exporters/ffmpeg_builder.py` & `__init__.py`)**:
  - Implemented `FFmpegBuilder` assembling deterministic FFmpeg filtergraph rendering pipelines from canonical `EditPlan` instances for single-pass CPU video encoding (`libx264` + `aac`).
  - High-level functional APIs: `plan_ffmpeg_render(plan, output_path, ...)` and `render_ffmpeg_mp4(plan, output_path, ...)`.
  - Comprehensive Pydantic models: `FFmpegRenderPlan`, `FFmpegRenderResult`, and `FFmpegRenderWarning`.
  - Geometric conformance filterchain: Automatically constructs `trim=start=...:end=...`, `setpts=PTS-STARTPTS`, `scale=w:h:force_original_aspect_ratio=decrease`, `pad=w:h:(ow-iw)/2:(oh-ih)/2`, `setsar=1`, and `fps=fps` to ensure source footage conforms to target vertical 1080x1920 canvas without distortion, cropping, or frame-rate drift.
  - Audio normalization & silent padding: Extracts and maps audio from source clips or automatically generates synchronized silent stereo audio pads (`anullsrc=r=48000:cl=stereo,atrim=duration=...`) for audio-less footage, preventing `concat` filter failure when mixing AV clips.
  - Output collision protection: Raises `RenderOutputExistsError` if target output file already exists on disk and `overwrite=False`.
  - Preflight media & bounds integrity: Probes source media on disk, raising `MissingMediaError` (with detailed paths and IDs) and `InvalidTimeRangeError` (when clip `source_out` exceeds source duration).
  - Dual-mode unsupported feature policy:
    - `strict=True`: Raises typed `UnsupportedFeatureError` if unsupported features (captions, extra audio tracks, overlays) are present.
    - `strict=False`: Emits structured `FFmpegRenderWarning` items (`UNSUPPORTED_CAPTIONS`, `UNSUPPORTED_AUDIO_TRACKS`, `MULTI_TRACK_VIDEO_IGNORED`, `CLIP_SPEED_MODIFIED`, `AUDIO_FADE_IGNORED`, `AUDIO_DUCKING_IGNORED`, `AUDIO_GAIN_IGNORED`) without silent data loss.
  - Typed exceptions: `RenderOutputExistsError`, `MissingMediaError`, `InvalidTimeRangeError`, `UnsupportedFeatureError`, and `RenderExecutionError` (capturing CLI command and stderr).
- **Physical Synthetic Two-Clip MP4 Render Verification (`jobs/test_phase3_4c/rendered_two_clip_sequence.mp4`)**:
  - Rendered a sequential two-clip vertical video (clip_a: 1.0s, clip_b: 2.0s -> 3.0s total @ 30fps, 1080x1920) in 0.53s (~5.7x real-time speed) on the 16-thread Intel Core i7-11700F.
  - Verified with `ffprobe`: confirmed 1080x1920 resolution, 30.0 fps, 90 frames, exactly 3.000000s duration, High profile H.264 video, and stereo AAC audio.
  - Full bitstream decode validation via `ffmpeg -v error -i ... -f null -`: Exit code 0, exactly 0 decode errors.
- **Architectural Decision Record (ADR 008 in `docs/DECISIONS.md`)**:
  - Documented deterministic FFmpeg filtergraph architecture, aspect-ratio-preserving scale/pad filterchain, silent audio pad generation for audio-less footage, and dual-mode policy.
- **Automated Verification Suite (`tests/test_ffmpeg_builder.py`)**:
  - Added 10 automated unit and integration tests covering deterministic filtergraph construction, output collision protection, preflight missing media/range validation, unsupported feature policy, sequential two-clip render, audio-less video render, corrupt input handling, and bitstream decode checks.
  - Full repo regression suite: **68/68 tests passing in 12.85s**.
  - TypeScript compilation: `cd web_studio; npx.cmd tsc --noEmit` passing with 0 errors.

---

## [0.10.0] — 2026-10-29 (Phase 3.4B Remotion Manifest Adapter Implemented & Verified)

### Added
- **Remotion Manifest Adapter Subsystem (`core/exporters/remotion_manifest_builder.py` & `__init__.py`)**:
  - Implemented `RemotionManifestBuilder` compiling canonical `EditPlan` instances into validated, deterministic JSON manifests matching Remotion TypeScript interfaces (`VerticalPromoProps` and `RemotionManifest`).
  - High-level functional APIs: `build_remotion_manifest(plan)` and `export_remotion_manifest(plan, output_path)`.
  - Pydantic v2 `serialization_alias` mapping for 100% camelCase TypeScript alignment (`schemaVersion`, `planId`, `startFrame`, `endFrame`, `brandTag`, `primaryColor`, `secondaryColor`, `mediaReferences`, `audioTracks`).
  - Discrete frame conversion (`seconds_to_frames`): Nearest-integer rounding with guaranteed minimum 1-frame boundary for non-zero duration elements.
  - Dynamic caption-only duration resolution: Derives composition duration from the furthest caption endpoint (`cap.timeline_end`) when an `EditPlan` consists exclusively of typography cues without video clips.
  - Preflight validation with typed exceptions `RemotionMediaNotFoundError` (actionable diagnostics when media is missing on disk) and `RemotionValidationError`.
  - Structured warning engine (`RemotionExportWarning`):
    - `VIDEO_CLIPS_NOT_RENDERED`: Explains that `VerticalPromo` is an overlay/motion-graphics template.
    - `CLIP_SPEED_MODIFIED`: Speed ramp modifications flagged.
    - `AUDIO_FADE_IGNORED`: Audio fade-in/fade-out transitions flagged.
    - `AUDIO_DUCKING_IGNORED`: Dynamic ducking envelopes flagged.
    - `AUDIO_GAIN_IGNORED`: Non-unity audio gain flagged.
    - `EMPTY_CAPTIONS`: Flagged when plan has 0 subtitle cues.
    - `OVERLAPPING_CAPTIONS`: Flags simultaneous captions advising that `KineticCaption` displays one active cue per frame.
- **Dynamic Remotion Composition Configuration (`web_studio/src/Root.tsx`)**:
  - Integrated Remotion's native `calculateMetadata` callback on `<Composition>`.
  - Dynamically extracts composition dimensions (`width`, `height`), `fps`, and `durationInFrames` from input manifest props, while falling back gracefully to defaults (`360` frames, `30` fps, `1080x1920`).
  - Extended `web_studio/src/types/manifest.ts` with `RemotionMediaRef`, `RemotionClipItem`, `RemotionAudioItem`, `RemotionCompositionSettings`, `RemotionManifest`, while preserving 100% backward compatibility with `VerticalPromoProps` and `DEFAULT_PROMO_PROPS`.
- **Physical Preview Render Verification (`jobs/test_phase3_4b/remotion_preview.mp4`)**:
  - Rendered a 30-frame (1.0s @ 30fps) 1080x1920 vertical promo MP4 using the host's Chrome executable via Remotion software rasterization without GPU VRAM overhead.
  - Probed with `ffprobe`: confirmed 1080x1920 resolution, 30.0 fps, 30 frames, 1.000000s duration, H.264 profile.
  - Bitstream decode check via `ffmpeg -v error -i ... -f null -`: Exit code 0, exactly 0 decode errors.
- **Automated Verification Suite (`tests/test_remotion_manifest_builder.py`)**:
  - Added 9 unit and integration tests covering frame conversion, boundary rounding, minimal manifest round-trip, multi-track clips/audio/words, preflight missing media errors, empty plan errors, structured warnings, deterministic output, and rendered preview integrity.
  - Full repo regression suite: **58/58 tests passing in 9.60s**.
  - TypeScript compilation: `cd web_studio; npx.cmd tsc --noEmit` passing with 0 errors.

---

## [0.9.0] — 2026-10-29 (Phase 3.4A FCP7 XML Exporter Implemented & Verified)

### Added
- **Final Cut Pro 7 XML Exporter Subsystem (`core/exporters/fcp7_xml_builder.py` & `__init__.py`)**:
  - Implemented `FCP7XMLBuilder` compiling canonical `EditPlan` instances into well-formed, deterministic `<xmeml version="4">` XML documents for Adobe Premiere Pro 2025.
  - Provided high-level functional APIs `build_fcp7_xml(plan)` and `export_fcp7_xml(plan, output_path)`.
  - Implemented `format_fcp7_pathurl()` formatting filesystem paths into `file://localhost/D:/...` with unencoded drive colons and escaped spaces, eliminating Premiere Pro 2025 Media Offline errors and 60s MediaFinder search hangs.
  - Implemented `get_fcp7_rate_info()` mapping frame rates into timebase integers and NTSC boolean flags (supporting 24, 25, 30, 50, 60 integer rates and 23.976, 29.97, 59.94 NTSC rates).
  - Supported multi-track visual sequencing (`V1`, `V2`, `V3`) and multi-track audio sequencing (`A1`, `A2`, `A3`) with vertical 1080x1920 sample characteristics (`<samplecharacteristics>`).
  - Added strict preflight validation with typed exceptions `ExportMediaNotFoundError` (actionable diagnostics when media is absent from disk) and `ExportValidationError`.
  - Added structured warning engine (`FCP7ExportWarning`) distinguishing warnings from fatal errors without silent data loss:
    - `UNSUPPORTED_CAPTIONS`: Kinetic caption cues flagged for Remotion overlay rendering.
    - `CLIP_SPEED_MODIFIED`: Speed ramp modifications flagged for Premiere Pro NLE timeline verification.
    - `AUDIO_FADE_IGNORED`: Fade-in/out transitions flagged for volume keyframe adjustment in Premiere Pro.
    - `AUDIO_DUCKING_IGNORED`: Dynamic ducking envelopes flagged for Essential Sound in Premiere Pro.
    - `AUDIO_GAIN_APPROXIMATED`: Non-unity audio gain flagged with note that standard FCP7 export defaults to unity gain.
    - `OVERLAPPING_CLIPS_ON_SAME_TRACK`: Simultaneous clips on identical tracks flagged with advice to place onto separate tracks.
- **Synthetic Integration Fixture (`jobs/test_phase3_4a/`)**:
  - Generated two synthetic portrait test videos (`clip_a.mp4`, `clip_b.mp4`) in 0.34s via FFmpeg.
  - Exported `synthetic_multitrack_sequence.xml` and validated against OTIO round-trip and deterministic byte-for-byte serialization.
- **Automated Verification Suite (`tests/test_fcp7_xml_builder.py`)**:
  - Added 9 unit and integration tests covering rate determination, pathurl formatting, missing media preflight errors, empty plan errors, multi-track vertical XML structure, OTIO round-trip parsing, deterministic output, structured warnings, and track overlaps.
  - Full repo regression suite: **49/49 tests passing in 9.08s**.

---

## [0.8.0] — 2026-10-29 (Phase 3.3 Edit Plan & Timeline Manifest Engine Implemented & Verified)

### Added
- **Canonical Timeline Models (`core/timeline/models.py`)**:
  - Implemented immutable Pydantic v2 models: `EditPlan`, `ClipPlan`, `AudioTrackPlan`, `CaptionCue`, `WordCue`, `CandidateCutPoint`, `TimelineSettings`, `Resolution`, `AudioFade`.
  - Established seconds as the canonical internal floating-point time unit with frame conversion utilities (`seconds_to_frames` and `frames_to_seconds`).
  - Added strict timestamp validations rejecting negative, infinite, and NaN values, requiring `source_out > source_in`, and verifying duration consistency within 5ms tolerance (`DURATION_TOLERANCE_SECONDS = 0.005`).
  - Supported multi-track visual and audio layering (e.g. V1, V2 B-roll; A1 dialogue, A2 background music) without collision restrictions.
  - Implemented registered media validation ensuring clips and audio reference existing entries in `EditPlan.media_references`.
- **Analysis-to-Timeline Conversion Adapters (`core/timeline/converters.py`)**:
  - `transcription_to_caption_cues`: Maps `TranscriptionResult` segments and word timings to timeline `CaptionCue` models with configurable timeline offset, preserving raw word timings and confidence scores.
  - `scene_cuts_to_candidate_points`: Converts detected scene cuts into `CandidateCutPoint` models, clearly separating candidate editorial suggestions from committed edits.
  - `media_metadata_to_reference`: Transforms probed `MediaMetadata` into stable `MediaReference` models.
- **Manifest Engine (`core/timeline/manifest.py`)**:
  - Versioned JSON serializer/deserializer with schema version validation (`schema_version: "1.0.0"`).
  - Explicit error classification: `UnsupportedSchemaVersionError` and `ManifestValidationError`.
  - Deterministic serialization sorting clips by `(timeline_start, track, id)`, audio by `(timeline_start, track, id)`, and captions by `(timeline_start, id)`.
- **Automated Verification Suite (`tests/test_timeline_manifest.py`)**:
  - Added 12 unit tests covering JSON round-trips, file I/O, timestamp validation, duration consistency, multi-track overlays, deterministic sorting, transcription adaptation, and schema error handling.
  - Full repo regression suite: **40/40 tests passing in 12.15s**.

---

## [0.7.0] — 2026-10-28 (Phase 3.2 Speech Transcription Pipeline Implemented & Verified)

### Added
- **Local Speech-to-Text Pipeline (`core/analyzer/transcriber.py`)**:
  - Implemented `Transcriber` class and convenience function `transcribe()` wrapping Faster-Whisper.
  - CPU INT8 execution by default (`device="cpu"`, `compute_type="int8"`), leveraging the 16-thread Intel Core i7-11700F with 0 MB GPU VRAM overhead.
  - Integrated in-memory model caching (`_cached_key = (model_size, device, compute_type, cpu_threads)`), eliminating reload latency on repeated clips (`model_init_time_seconds == 0.0`).
  - Native video container support: automatically calls `extract_audio_for_transcription` to derive 16 kHz mono WAV and guarantees cleanup of temporary audio files when `keep_extracted_audio=False`.
  - Added Pydantic v2 models in `core/analyzer/models.py`: `WordInfo`, `SegmentInfo`, `TranscriptionSettings`, and `TranscriptionResult`.
  - Enforced strict timestamp validation: ensures finite, non-negative, and monotonic bounds (`start <= end`), preserving genuine model timings without fabricating missing words.
  - Added robust exception handling: `EmptyAudioError` for 0-byte or 0s audio, `NoAudioStreamError` for audio-less footage, `CorruptMediaError` for corrupt inputs, and `TranscriberModelError` for engine failures.
- **CPU INT8 Inference Benchmark**:
  - Transcribed a 4.389s synthetic speech WAV in **0.9681s** (~4.5x real-time speed) with Whisper `base`.
  - Detected language: `en` (probability = 0.986).
  - Perfect word cues: 6 words, all monotonic with valid bounds and probabilities.
- **Automated Verification Suite (`tests/test_speech_transcription.py`)**:
  - Added 10 automated unit and integration tests covering WAV transcription, video transcription, model caching, language selection, temporary file cleanup, and error handling.
  - All 28 automated tests across the repository passing in 9.8s.

---

## [0.6.0] — 2026-10-28 (Phase 3.1 Media Probing & Proxy Generation Implemented & Verified)

### Added
- **Core Analyzer Subsystem (`core/analyzer/`)**:
  - `core/analyzer/models.py`: Strongly typed, immutable Pydantic v2 data models: `VideoStreamInfo`, `AudioStreamInfo`, `MediaMetadata`, `ProxySettings`, `ProxyResult`, and `AudioExtractionResult`.
  - `core/analyzer/probing.py`: Subprocess-based FFprobe media metadata extractor returning validated `MediaMetadata`. Built-in protection against malformed rational rates (`0/0`, zero division), missing streams, and process timeouts. Added typed exceptions `MediaNotFoundError`, `CorruptMediaError`, `MediaProbeTimeoutError`.
  - `core/analyzer/proxy_generator.py`: Proportional aspect-ratio-preserving proxy generator supporting 540p and 720p targets. Includes `calculate_proxy_dimensions` with strict even-dimension rounding for H.264 macroblock compliance. Uses CPU multi-threaded encoding (`libx264` + `aac`) with zero GPU VRAM impact, safe idempotent caching (`overwrite=False`), and source immutability.
  - `core/analyzer/audio_extractor.py`: Dedicated 16 kHz 16-bit mono PCM WAV extraction helper for Faster-Whisper. Features pre-extraction audio stream verification (`NoAudioStreamError`) and post-extraction FFprobe validation.
- **Automated Verification Suite (`tests/test_media_probing_and_proxy.py`)**:
  - Added 14 unit and integration tests covering portrait, landscape, audio-less, corrupt, and non-existent media.
  - Verified bitstream decoding integrity on generated proxies via `ffmpeg -f null -`.
  - All 18 automated tests across the repository passing in 2.18s.

---

## [0.5.0] — 2026-10-28 (Phase 2C.3 Remotion Foundation Scaffolded & Verified)

### Added
- **Motion Graphics Subsystem (`web_studio/`)**:
  - Initialized isolated Node package in `web_studio/` with Remotion `4.0.539`, `@remotion/cli` `4.0.539`, React `19.3.1`, React DOM `19.3.1`, and TypeScript `5.9.3`.
  - Re-verified official Remotion Free License terms (`https://raw.githubusercontent.com/remotion-dev/remotion/main/LICENSE.md`) covering individuals, small teams (<= 3 members), evaluation use, and non-profits for both commercial and non-commercial video creation.
  - Bound Remotion directly to the host's existing Google Chrome installation (`C:/Program Files/Google/Chrome/Application/chrome.exe`, v156.0.8078.48) via `remotion.config.ts`, avoiding redundant Chromium downloads.
  - Confirmed zero GPU VRAM usage via software rasterization (`npx.cmd remotion gpu`).
  - Added TypeScript data contracts in `web_studio/src/types/manifest.ts` aligning Remotion props with the Python backend's `EditPlan` schema.
  - Implemented procedural React motion components:
    - `Background.tsx`: Dynamic animated gradient and geometric grid overlay.
    - `TitleCard.tsx`: Spring-animated headline hook and category pill.
    - `KineticCaption.tsx`: Spring-animated word-level subtitle cues within vertical safe zones.
    - `VerticalPromo.tsx`: 1080x1920 30fps 12.0s master vertical promo composition.
- **Render Verification & Media QA**:
  - Rendered `media/exports/remotion_poc.mp4` in ~40s (9 fps on 8-worker CPU concurrency).
  - Verified with `ffprobe`: exactly 1080x1920, 30.00 fps, 360 frames, 12.000000s duration, H.264 High profile, 2.16 MB.
  - Verified bitstream integrity with FFmpeg (`-f null -`) with 0 decode errors.
  - Verified visual frame quality with OpenCV (`cv2`): non-blank frames across all scene boundaries (1.0s, 4.0s, 6.6s, 9.3s, 11.3s) with active typography animation.
- **Strict Isolation Verification**:
  - Confirmed Python `.venv` completely untouched with all 4 regression tests passing.
  - Root `.gitignore` updated and verified to ignore `web_studio/node_modules/`, `.remotion/`, and `media/exports/`.

---

## [0.4.0] — 2026-10-28 (Phase 2C.2 Group 3 Installed & Verified)

### Added
- **Timeline & XML Interchange (Group 3)**:
  - Installed `opentimelineio` v0.18.1 inside `.venv` via official prebuilt Windows x64 wheel.
  - Installed `otio-fcp-adapter` v1.0.0 plugin for Final Cut Pro 7 XML (`<xmeml>`) interchange.
  - Verified zero impact on existing dependencies (`numpy`, `pydantic`, `scenedetect`, `faster-whisper`, `ctranslate2`, `av==17.1.0`).
  - Tested programmatic creation and round-trip of native OTIO timelines with multi-clip sequences and explicit `RationalTime` durations.
  - Exported multi-track vertical sequence (V1 + A1, 105 frames / 3.5s @ 30fps) to Final Cut Pro 7 XML (`<xmeml version="4">`) with 1080x1920 square-pixel `<samplecharacteristics>`.
  - Verified bidirectional XML round-trip: clip ordering, in/out durations, frame rates, and media paths match 100%.
  - Added automated test suite at `tests/test_timeline_compatibility.py` (4/4 tests passing).
- **Premiere Pro 2025 Compatibility Proof-of-Concept**:
  - Generated test XML staged at `jobs/test_group3/premiere_av_sequence.xml` and corrected variant `premiere_av_sequence_corrected.xml`.
  - Confirmed Premiere Pro 2025 (`25.2.3.4`) sequence import and synchronized video/audio playback verified by user.
  - Diagnosed initial "Media Offline" symptom: identified missing `localhost` authority in standard `file:///` URIs; fixed using Apple/Premiere XMEML specification `file://localhost/`.
  - Investigated ~1 minute media loading delay: analyzed Windows API URL decoding differences (`%3a` causing initial `\D:\...` path failure and triggering secondary `MediaFinder` recursive disk search, alongside concurrent application startup tasks).

---

## [0.3.0] — 2026-10-28 (Phase 2C.2 Group 2 Installed & Verified)

### Added
- **Local Speech-to-Text Pipeline (Group 2)**:
  - Installed `faster-whisper` v1.2.1 with `ctranslate2` v4.8.4, `onnxruntime` v1.31.1, and `tokenizers` v0.23.3 inside `.venv`.
  - Pinned `av==17.1.0` to resolve the PyAV 18+/19+ `metadata_errors` deprecation.
  - Verified end-to-end local transcription on CPU with Whisper `base` (`compute_type="int8"`).
  - Benchmark result: 3.78s synthetic speech WAV transcribed in 1.08s (3.5x real-time speed) on Intel Core i7-11700F.
  - Successfully validated exact word-level timestamp emission for kinetic captions.
  - Evaluated NVIDIA T400 GPU: CTranslate2 detected 1 CUDA device with INT8/FP16 support; kept disabled on CPU-first pipeline per stability rules.

---

## [0.2.0] — 2026-10-28 (Phase 2C.2 Group 1 Installed & Verified)

### Added
- **Structured Data Validation (Group 1A)**:
  - Installed `pydantic` v2.14.1 inside `.venv`. Verified typed model validation and serialization.
- **Scene Detection & Computer Vision (Group 1B)**:
  - Installed `scenedetect` v0.7.2 and `opencv-python` v5.0.0.93 inside `.venv`.
  - Verified `ContentDetector` accurately detected scene cut at frame 45 (1.50s) on synthetic multi-scene MP4.
- **Native Media Probing Decision**:
  - Confirmed using native `ffprobe.exe` with JSON output formatting for clip stream inspection.

---

## [0.1.0] — 2026-10-28 (Phase 2C.1 Foundation Complete)

### Added
- **Permanent Project Structure**: Scaffolding of all 18 project directories.
- **Isolated Virtual Environment**: Created `.venv` using Python 3.12.10.
- **Git Repository Initialization**: Initialized empty Git repository with comprehensive `.gitignore`.
- **Project Configuration**: `config/studio_config.json`, `config/hardware_profile.json`.
- **Core Governance & Architectural Documentation**: `AGENTS.md`, `README.md`, `docs/ARCHITECTURE.md`, `docs/SETUP.md`, `docs/DECISIONS.md`, `docs/PROGRESS.md`, `docs/TROUBLESHOOTING.md`.
