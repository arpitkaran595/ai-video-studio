# Troubleshooting & Diagnostic Guide — AI Video Studio

This document catalogues known issues, error signatures, diagnostics, and recovery procedures for the AI Video Studio environment.

---

## 1. PowerShell Script Execution Restrictions (`npm.ps1`, `Activate.ps1`)

### Symptom
```text
File C:\...\npm.ps1 cannot be loaded because running scripts is disabled on this system.
For more information, see about_Execution_Policies...
CategoryInfo: SecurityError: (:) [], PSSecurityException
```

### Cause
Windows 11 defaults to `ExecutionPolicy: Restricted` (Undefined) for PowerShell scripts. When calling `npm` or `npx`, PowerShell attempts to execute the `.ps1` wrapper instead of the `.cmd` batch file.

### Immediate Workaround (Zero System Changes Required)
Append `.cmd` to all Node package manager commands:
```powershell
npm.cmd install
npm.cmd run build
npx.cmd remotion preview
```

### Permanent Fix (Per-User Scope)
To allow local and signed scripts without affecting system-wide policies:
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

---

## 2. NVIDIA NVENC API Version Mismatch

### Symptom
```text
[h264_nvenc] Loaded Nvenc version 13.0
[h264_nvenc] Driver does not support the required nvenc API version. Required: 13.1 Found: 13.0
[h264_nvenc] The minimum required Nvidia driver for nvenc is 610.00 or newer
Error while opening encoder ... Task finished with error code: -22 (Invalid argument)
```

### Cause
FFmpeg 9.0.2 was built against the NVENC 13.1 SDK, which mandates NVIDIA driver **610.00 or higher**. The host system is running driver **596.86** (NVENC 13.0).

### Solution
1. In `config/studio_config.json`, maintain `"nvenc_enabled": false`.
2. All video exports will automatically use the CPU software encoder (`-c:v libx264 -c:a aac`).
3. On the 16-thread Intel Core i7-11700F, CPU encoding benchmarks at **8x to 15x real-time speed**, rendering a 60-second video in under 5 seconds.
4. If NVENC is desired in the future, upgrade the NVIDIA GPU driver to 610.00+ from the official NVIDIA enterprise driver portal.

---

## 3. Faster-Whisper & PyAV `metadata_errors` Breaking Change

### Symptom
```text
TypeError: open() got an unexpected keyword argument 'metadata_errors'
  File "...faster_whisper\audio.py", line 46, in decode_audio
    with av.open(input_file, mode="r", metadata_errors="ignore") as container:
```

### Cause
`faster-whisper 1.2.1` loosely specifies `av>=11`. PyAV released versions 18.0.0 and 19.0+ which removed the `metadata_errors` argument from `av.open()`.

### Proven Fix
Pin PyAV to `av==17.1.0` (or `"av<18"`), which includes full pre-compiled Windows 64-bit wheels for Python 3.12:
```powershell
.\.venv\Scripts\python.exe -m pip install "av==17.1.0"
```

---

## 4. GPU Out-of-Memory (VRAM Exhaustion)

### Symptom
CUDA error: `CUDA out of memory. Tried to allocate ... GPU 0 has 4.00 GiB total capacity of which ... is free`.

### Cause
The NVIDIA T400 has **4096 MiB total VRAM**. The Windows desktop manager, browser, and background Adobe apps consume 1.5GB to 1.8GB, leaving ~2.2GB free.

### Prevention & Recovery
1. **Model Size Rule**: Never load FP32 or FP16 unquantized speech models larger than `medium`. Always use quantized INT8 (`compute_type="int8"` in Faster-Whisper).
2. **Never Run Diffusion Locally**: Video diffusion models (Wan 2.1, SVD, CogVideo) require 12GB+ VRAM and will immediately crash the GPU. Delegate to cloud APIs.
3. **Monitor Live VRAM**:
   ```powershell
   nvidia-smi --query-gpu=memory.total,memory.used,memory.free --format=csv
   ```
4. **Close Background Creative Cloud Apps**: If After Effects or Premiere Pro are running in the background, close them during heavy local AI transcription to free up 500MB–1GB VRAM.

---

## 5. PySceneDetect API Deprecations & Extras Note

### Symptom
```text
DeprecationWarning: get_frames() is deprecated, use the `frame_num` property instead.
DeprecationWarning: get_seconds() is deprecated, use the `seconds` property instead.
```

### Solution
In PySceneDetect 0.7.2+, replace legacy method calls:
- Instead of `timecode.get_frames()`, access the property: `timecode.frame_num`.
- Instead of `timecode.get_seconds()`, access the property: `timecode.seconds`.

---

## 6. Virtual Environment Verification

### Diagnostic Command
```powershell
.\.venv\Scripts\python.exe -c "import sys; print('Prefix:', sys.prefix); print('Base:', sys.base_prefix)"
```
- If `sys.prefix != sys.base_prefix`: The virtual environment is functioning properly.
- Always invoke scripts directly using the virtual environment binary:
  ```powershell
  .\.venv\Scripts\python.exe core/analyzer/probe.py
  ```

---

## 7. Adobe CLI Diagnostic (`aerender`)

### Diagnostic Command
```powershell
& "C:\Program Files\Adobe\Adobe After Effects 2025\Support Files\aerender.exe" -version
```
- Expected output: `aerender version 25.2.2x2`.

---

## 8. OpenTimelineIO FCP7 XML Adapter Missing in Core OTIO 0.16+

### Symptom
```text
KeyError: "Adapter 'fcp_xml' not found" or otio.adapters.available_adapter_names() only shows ['otio_json', 'otioz', 'otiod']
```

### Cause
In OpenTimelineIO 0.16+, community adapters (including Final Cut Pro 7 XML, AAF, CMX3600) were modularized into separate plugin packages rather than bundled inside the core `opentimelineio` package.

### Solution
Install the lightweight, standalone FCP adapter package inside `.venv`:
```powershell
.\.venv\Scripts\python.exe -m pip install otio-fcp-adapter
```
This registers `fcp_xml` in `otio.adapters.available_adapter_names()` via OTIO's plugin manifest system while avoiding bloated meta-packages or unnecessary dependencies (e.g. `pyaaf2`). Standard library `xml.etree` handles XML writing without external dependencies.

---

## 9. Premiere Pro FCP7 XML Import Delays & Media Offline Pitfalls

### Symptom A: Immediate "Media Offline" on Import
- **Root Cause**: The XML `<pathurl>` used modern RFC 8089 URI syntax (`file:///D:/...` with three slashes and empty authority). Premiere Pro's legacy FCP7 XML engine expects the Apple Carbon scheme `file://localhost/`.
- **Solution**: Always format media paths as `file://localhost/<drive>/...`.

### Symptom B: ~1 Minute Delay ("Media Pending" / Slow Ingestion)
- **Root Cause**: Drive colon URL-encoding discrepancy on Windows:
  - Standard Windows URL parser (`PathCreateFromUrlW`) converts `file://localhost/D%3a/...` into `\D:\...` (with an illegal leading backslash before the drive letter).
  - Because `\D:\...` fails direct Win32 file access, Premiere Pro's media subsystem initiates a secondary recursive background search (`MediaFinder` / `BE.Relinking`) across local and project directories to locate the clip by filename and file size.
  - This secondary search, combined with initial application startup tasks (UXP plugin scan, media cache SQLite DB initialization, audio peak generation), creates a 30 to 60-second delay before the media comes online.
- **Solution**: For fastest instant binding in Premiere Pro on Windows, verify whether `file://localhost/D:/...` (raw colon with localhost prefix) resolves directly to `D:\...` without triggering `MediaFinder` disk sweeps.

---

## 10. Media Probing & Proxy Generation Pitfalls

### Symptom A: `width not divisible by 2` or `height not divisible by 2`
- **Cause**: H.264 video encoding using YUV420p chroma subsampling strictly requires horizontal and vertical frame dimensions to be even integers. Directly scaling odd-dimension source footage (e.g. 1920x1079 scaled by aspect ratio) can produce odd pixel values (e.g. 961), causing FFmpeg to exit with error code 1.
- **Solution**: `core.analyzer.proxy_generator.calculate_proxy_dimensions` forces both dimensions through `_make_even()` (`val if val % 2 == 0 else val + 1`), guaranteeing H.264 compliance.

### Symptom B: Audio Extraction Fails on Video-Only Footage
- **Cause**: Invoking `ffmpeg -vn -c:a pcm_s16le ...` on media without audio streams causes FFmpeg to exit with `Output file does not contain any stream`.
- **Solution**: `core.analyzer.audio_extractor.extract_audio_for_transcription` probes media before launching extraction. If `metadata.has_audio` is False, it immediately raises a typed `NoAudioStreamError` without running an invalid FFmpeg process.

### Symptom C: `0/0` Frame Rate in Audio or Malformed Streams
- **Cause**: FFprobe often reports `"avg_frame_rate": "0/0"` or `"r_frame_rate": "0/0"` for audio-only streams or containers with variable frame rates. Blindly splitting on `/` and dividing causes a `ZeroDivisionError`.
- **Solution**: `core.analyzer.probing.parse_rational_rate` tests for `"0/0"`, `"N/A"`, or zero numerator/denominator and safely falls back to `None` or alternate stream rates.

---

## 11. Timeline Manifest Validation & Timing Consistency Pitfalls

### Symptom A: `Clip duration ... contradicts source interval ...`
- **Cause**: Floating-point conversions from non-integer frame rates (e.g. 29.97 fps = $30000/1001$) can introduce minute rounding discrepancies between `duration` and `(source_out - source_in) / speed` (e.g. 0.00003s).
- **Solution**: `core.timeline.models` enforces a documented tolerance `DURATION_TOLERANCE_SECONDS = 0.005` (5 milliseconds), accommodating NTSC rational frame conversions while catching genuine duration mismatches.

### Symptom B: `references unregistered media_id`
- **Cause**: An `EditPlan` defines clips or audio elements referencing a `media_id` not present in `EditPlan.media_references`.
- **Solution**: Always register source assets in `EditPlan.media_references` (e.g. using `core.timeline.converters.media_metadata_to_reference`) before attaching clip or audio track plans.

### Symptom C: `Unsupported manifest schema version`
- **Cause**: Attempting to load an `EditPlan` manifest exported from a future major schema version (e.g. `2.0.0`).
- **Solution**: Manifest parser validates major version compatibility (`SUPPORTED_MAJOR_VERSIONS = {1}`). Upgrade the studio parser or migrate the manifest before loading.

---

## 12. Final Cut Pro 7 XML Exporter (`core.exporters.fcp7_xml_builder`)

### Symptom A: `ExportMediaNotFoundError` During XML Generation
- **Cause**: An `EditPlan` references external media files that do not exist on the filesystem at export time.
- **Solution**: `FCP7XMLBuilder` conducts strict preflight disk verification to prevent generating broken XML sequences that would immediately report Media Offline in Premiere Pro. Ensure all referenced media files exist on disk before exporting, or pass `validate_media=False` only during dry-run synthesis.

### Symptom B: Premiere Pro 2025 Reports Captions or Typography Missing
- **Cause**: Final Cut Pro 7 XML interchange dialect (`xmeml version="4"`) is an editorial cut interchange standard and does not represent kinetic typography, per-word highlight timings, fonts, or outline styling.
- **Solution**: The exporter explicitly flags this via `FCP7ExportWarning(code="UNSUPPORTED_CAPTIONS")`. Captions must be rendered through the Remotion overlay pipeline (`web_studio/`) as alpha-channel ProRes or transparent overlays laid on the Premiere timeline.

### Symptom C: Clips on Same Track Visually Occluded
- **Cause**: Two clips assigned to the same track (e.g. `V1`) have overlapping timeline ranges (`clip2.timeline_start < clip1.timeline_end`).
- **Solution**: The exporter emits `FCP7ExportWarning(code="OVERLAPPING_CLIPS_ON_SAME_TRACK")`. In NLE tracks, place concurrent visual layers onto separate tracks (e.g. `V1` for base video, `V2` for B-roll or overlay).

---

## 13. Remotion Manifest Adapter & Overlay Engine (`core.exporters.remotion_manifest_builder`)

### Symptom A: `RemotionMediaNotFoundError` During Manifest Export
- **Cause**: The `EditPlan` references external media files that are missing on disk.
- **Solution**: Verify media presence before exporting, or pass `validate_media=False` during test manifest generation.

### Symptom B: Remotion Component Props Type Constraint (`TS2322`)
- **Cause**: Remotion 4 `CompositionProps` requires `Props extends Record<string, unknown>`. In TypeScript, standard interfaces without an index signature fail this constraint.
- **Solution**: Use type aliases or add `[key: string]: unknown` index signatures to props models.

### Symptom C: High VRAM Overhead During Remotion Video Rendering
- **Cause**: Launching Chrome with GPU hardware acceleration can exhaust the 4GB NVIDIA T400 VRAM when Adobe apps or desktop composition are active.
- **Solution**: Remotion on this host uses CPU software rasterization (SwiftShader / WARP fallback) in headless mode via `remotion.config.ts`, requiring 0 MB GPU VRAM.

---

## 14. FFmpeg Filtergraph & Direct MP4 Exporter (`core.exporters.ffmpeg_builder`)

### Symptom A: `RenderOutputExistsError`
- **Cause**: The target output MP4 file already exists on disk and `overwrite=False`.
- **Solution**: Provide a unique output filename or explicitly pass `overwrite=True` to allow safe overwriting.

### Symptom B: `InvalidTimeRangeError`
- **Cause**: A clip's `source_out` exceeds the source media duration, or `source_in >= source_out`.
- **Solution**: Ensure clip trimming intervals fall within valid source media duration bounds discovered during media probing.

### Symptom C: `MissingMediaError`
- **Cause**: Referenced media file is missing from the filesystem when preflight probing runs.
- **Solution**: Verify all referenced video/audio assets exist on disk before initiating render.

### Symptom D: `UnsupportedFeatureError` (Strict Mode)
- **Cause**: An `EditPlan` containing overlays, multiple audio tracks, or kinetic captions was passed with `strict=True`.
- **Solution**: Set `strict=False` to allow FFmpeg sequential cut rendering with structured warnings (`FFmpegRenderWarning`), or route the plan through the Remotion overlay pipeline or Premiere Pro XML bridge for complex layered compositions.

### Symptom E: `RenderExecutionError`
- **Cause**: FFmpeg subprocess terminated with a non-zero exit code (e.g. invalid codec options or corrupt media bitstream).
- **Solution**: Inspect the captured exception message: `RenderExecutionError` includes the exact CLI command and captured stderr diagnostics.

---

## 15. Pipeline Orchestrator & Mandatory Approval Gate (`core.orchestrator`)

### Symptom A: `ApprovalRequiredError` When Calling `execute_export()`
- **Cause**: Final rendering was attempted before the job reached `APPROVED` status, or approval was submitted for an outdated proposal version.
- **Solution**: Inspect the review package via `state.review_package`, present it to the user, and explicitly call `approve_proposal(state, proposal_version=state.proposal_version)`.

### Symptom B: Approval Automatically Invalidated After Editing Plan
- **Cause**: Calling `update_proposal()` on an already approved job resets status to `AWAITING_APPROVAL` and clears `approved_proposal_version`.
- **Solution**: This is a strict safety guarantee. Whenever an edit plan changes, the modified proposal must be explicitly reviewed and re-approved by calling `approve_proposal(state, proposal_version=new_version)`.

### Symptom C: `InvalidStateTransitionError`
- **Cause**: Attempted an illegal lifecycle jump (e.g. `CREATED -> APPROVED`, or transitioning out of terminal states `COMPLETED` or `CANCELLED`).
- **Solution**: Follow the deterministic workflow path: `CREATED -> run_analysis() -> AWAITING_APPROVAL -> approve_proposal() -> APPROVED -> execute_export() -> COMPLETED`.

### Symptom D: Circular Import Between `core.analyzer` and `core.timeline`
- **Cause**: Low-level analyzer modules importing high-level timeline converters.
- **Solution**: `core.analyzer` is strictly lower-level than `core.timeline`. Keep `core.analyzer` free of top-level imports from `core.timeline`.

---

## 16. CLI Workflow & Cut Synthesis (`cli.py` & `core.cli`)

### Symptom A: `[GATE BLOCKED]` When Calling `export`
- **Error Output**:
  ```text
  [GATE BLOCKED] Final export blocked: Job 'my_job' is in status 'AWAITING_APPROVAL'. Mandatory user approval is required before final render.
  Please review the proposal with 'show-review' and approve via 'approve --version ...'.
  ```
- **Cause**: The CLI enforces the mandatory approval gate. Exporting a job without explicit authorization is physically blocked.
- **Solution**: Inspect the review package using `cli.py show-review --job-dir <dir>` and approve the proposal via `cli.py approve --job-dir <dir> --version <version> -y`.

### Symptom B: `[COLLISION]` When Exporting to Existing Path
- **Error Output**:
  ```text
  [COLLISION] Export target file already exists on disk: D:\...\output.mp4
  Add '--overwrite' flag if you wish to replace the existing file.
  ```
- **Cause**: The export dispatcher protects previously rendered deliverables from accidental overwriting. The preflight check executes *before* state mutation to `RENDERING`, preserving the job in `APPROVED` status.
- **Solution**: If replacement is intended, re-run with the `--overwrite` flag: `cli.py export --job-dir <dir> --target <target> --overwrite`.

### Symptom C: Windows Console Unicode Glyphs Replaced by Question Marks
- **Cause**: Windows console using CP1252 or OEM code page fails to render UTF-8 arrows or special unicode box characters.
- **Solution**: The CLI uses standard ASCII formatting (`*`, `--`, `=`). Additionally, ensure console is running in UTF-8 mode by executing `chcp 65001` in cmd/PowerShell.

### Symptom D: Zero Captions or Zero Speech-Pause Cuts in Synthesized Review
- **Cause**: In early Phase 4.2A builds, `core.orchestrator.engine` called `transcribe(audio_or_video_path=...)` instead of `transcribe(source_path=...)`, which raised a `TypeError` that was silently caught.
- **Solution**: Fixed in Phase 4.2A: `transcribe` is called with `source_path=meta.file_path`. All unexpected transcription failures now surface directly in `ReviewPackage.warnings`.

### Symptom E: Zero Visual Cuts on Single-Shot / UGC Jump-Cut Footage
- **Cause**: PySceneDetect's default `threshold=27.0` is calibrated for major scene changes (e.g. cutting between distinct camera setups or rooms). In single-camera UGC or talking-head clips, jump cuts between sentences maintain similar backgrounds and lighting, yielding frame difference scores between 15.0 and 19.0.
- **Solution**: Set `--scene-threshold 15.0` during `create-job`. Be aware that lower thresholds may introduce false-positive candidate cuts during rapid hand gestures, fast camera movements, or lighting shifts. Visual cuts and speech-pause cuts remain distinct candidate recommendations and are never auto-committed.

---

## 17. Proposal Refinement & Subtitle Export (`core.timeline.refiner`, `core.cli refine-cuts`)

### Symptom A: Windows FFmpeg Subtitle Filter Path Colon Parsing Failure
- **Error Output**:
  ```text
  [Parsed_subtitles_0 @ ...] Unable to parse "original_size" option value "/Documents/..." as image size
  Error reinitializing filters!
  Failed to inject frame into filter network: Invalid argument
  ```
- **Cause**: In FFmpeg builds on Windows (e.g. Gyan FFmpeg with libass), passing Windows absolute paths (`-vf subtitles='D:/...'` or `subtitles='D\:/...'`) causes libass option parsers to interpret the drive colon as an option key/value delimiter, corrupting parameter parsing.
- **Solution**: Subtitles are not burned via brittle filtergraphs on Windows. Instead, dialogue captions are delivered through:
  1. Standard SubRip `.srt` sidecars (`preview_edited.srt`) automatically exported alongside MP4 deliverables and loadable in media players and NLEs.
  2. Remotion web preview compositions (`web_studio/`), where kinetic captions are styled and animated with native web typography.

### Symptom B: Candidate Cuts Skipped During Proposal Refinement
- **Diagnostic Output**:
  ```text
  Skipped Cuts (N):
    * 0.300s - Violates minimum duration (0.500s): only 0.300s from clip start
    * 10.200s - Violates minimum duration (0.500s): only 0.200s after cut at 10.000s
  ```
- **Cause**: The refinement engine strictly enforces a minimum clip duration (`min_clip_duration_seconds=0.5s` by default). Candidate cut points that fall closer than 0.5s to the start, end, or an adjacent cut point are rejected to prevent micro-stutter and zero-frame clips.
- **Solution**: This is expected protective behavior. If tighter cuts are needed, specify a smaller threshold via `--min-duration` (e.g. `--min-duration 0.25`).

### Symptom C: Approval Invalidated After Running `refine-cuts`
- **Cause**: In accordance with the studio's prime safety directives, refining cuts updates the edit plan and produces a new proposal version (`v1 -> v2`). Any prior approval was authorized strictly for the previous version.
- **Solution**: Re-inspect the refined proposal using `cli.py show-review --job-dir <dir>` and approve the new proposal version via `cli.py approve --job-dir <dir> --version 2 -y`. Previous versions remain archived and recoverable as `edit_plan_v1.json` and `job_state_v1.json`.
