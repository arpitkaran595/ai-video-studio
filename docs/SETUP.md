# Environment Setup & Toolchain Guide — AI Video Studio

**Project Root**: `D:\Documents\AI-Video-Studio`  
**Host Platform**: Windows 11 Pro (x64)

---

## 1. Prerequisites & Toolchain Architecture

The AI Video Studio relies on four core developer runtimes installed in user scope:

1. **Git (MinGit)**: Version `2.56.0.windows.4`
2. **Python**: Version `3.12.10` (64-bit AMD64)
3. **Node.js**: Version `v24.20.0` with npm `11.19.0`
4. **FFmpeg & FFprobe**: Version `9.0.2-full_build`

---

## 2. Activating the Python Environment & Dependencies

The project uses an isolated virtual environment at `.venv/`. All Python dependencies and CLI executions must use this virtual environment:

### Direct Python Execution (Recommended):
```powershell
.\.venv\Scripts\python.exe -m pip list
```

### Installed Python Dependencies:

| Package | Version | Purpose |
| :--- | :--- | :--- |
| `pydantic` | `2.14.1` | Robust typed data validation for job manifests and edit decision plans |
| `pydantic_core` | `2.50.1` | High-performance Rust-based core validation engine |
| `scenedetect` | `0.7.2` | Automated video scene boundary and cut detection |
| `opencv-python` | `5.0.0.93` | Computer vision backend for frame difference and color balance analysis |
| `numpy` | `2.5.4` | Matrix computations and audio/video array math |
| `faster-whisper` | `1.2.1` | CTranslate2-accelerated local speech-to-text with word-level timestamps |
| `ctranslate2` | `4.8.4` | High-performance inference engine for quantized Transformer models |
| `av` | `17.1.0` *(pinned)* | Pythonic bindings for FFmpeg multimedia demuxing/decoding |
| `onnxruntime` | `1.31.1` | VAD (Voice Activity Detection) inference backend |
| `tokenizers` | `0.23.3` | Fast BPE tokenizer for Whisper transcript processing |
| `opentimelineio` | `0.18.1` | Editorial interchange schema and timeline representation engine |
| `otio-fcp-adapter` | `1.0.0` | Final Cut Pro 7 XML (<xmeml>) read/write adapter plugin for Premiere Pro interchange |

> [!NOTE]
> `av` is strictly pinned to `17.1.0` because PyAV 18+ and 19+ removed the `metadata_errors` argument required by `faster-whisper`'s `decode_audio` function.
> `opentimelineio` is paired with `otio-fcp-adapter` to enable direct `<xmeml>` export without requiring external XML parser packages (`defusedxml` is omitted as standard library `xml.etree` handles trusted output safely).
> For Adobe Premiere Pro on Windows, `<pathurl>` elements in FCP7 XML must use the `file://localhost/` prefix (e.g. `file://localhost/D:/...`) rather than RFC 8089 `file:///` to prevent Media Offline errors and locator delays.

### Running Automated Test Suites:
```powershell
# Run all repository tests (102 tests):
.\.venv\Scripts\python.exe -m unittest discover tests

# Run proposal refiner and subtitle tests:
.\.venv\Scripts\python.exe -m unittest tests/test_refiner.py

# Run CLI workflow and cut synthesis tests:
.\.venv\Scripts\python.exe -m unittest tests/test_cli.py

# Run pipeline orchestrator and approval gate tests:
.\.venv\Scripts\python.exe -m unittest tests/test_pipeline_orchestrator.py

# Run FFmpeg filtergraph and direct MP4 exporter tests:
.\.venv\Scripts\python.exe -m unittest tests/test_ffmpeg_builder.py

# Run Remotion manifest adapter tests:
.\.venv\Scripts\python.exe -m unittest tests/test_remotion_manifest_builder.py

# Run FCP7 XML exporter tests:
.\.venv\Scripts\python.exe -m unittest tests/test_fcp7_xml_builder.py

# Run timeline manifest and edit plan tests:
.\.venv\Scripts\python.exe -m unittest tests/test_timeline_manifest.py

# Run speech transcription pipeline tests:
.\.venv\Scripts\python.exe -m unittest tests/test_speech_transcription.py

# Run media probing and proxy generation tests:
.\.venv\Scripts\python.exe -m unittest tests/test_media_probing_and_proxy.py

# Run timeline compatibility and Premiere XML tests:
.\.venv\Scripts\python.exe -m unittest tests/test_timeline_compatibility.py
```

---

## 3. PowerShell Execution Policy & Node.js Scripts

On Windows 11 systems with default security policies (`ExecutionPolicy: Restricted` or `Undefined`), executing `.ps1` script wrappers will trigger a `PSSecurityException`.

### Crucial Node / npm Rule:
Always use the `.cmd` batch wrappers in PowerShell:
```powershell
# CORRECT:
npm.cmd install
npx.cmd remotion --version

# AVOID (will trigger security exception under default execution policy):
npm install
npx remotion
```

To permanently allow `.ps1` scripts for the current user, run:
```powershell
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

---

## 4. Web Studio Engine (`web_studio/`) Setup & Motion Graphics Rendering

The motion graphics and programmatic video rendering subsystem is strictly isolated in `web_studio/`. It uses Remotion v4 on React 19 and TypeScript, powered by the host machine's existing Google Chrome installation (zero additional Chromium binaries downloaded).

### Web Studio Dependency Inventory:

| Package | Version | Purpose |
| :--- | :--- | :--- |
| `remotion` | `4.0.539` | Core video composition, timeline, and animation engine |
| `@remotion/cli` | `4.0.539` | Command-line rendering, preview server, and browser orchestration |
| `react` | `19.3.1` | Declarative UI and component framework |
| `react-dom` | `19.3.1` | DOM rendering layer |
| `typescript` | `5.9.3` | Type validation and strict build checking |

### Host Chrome Configuration:
In `web_studio/remotion.config.ts`, Remotion is explicitly instructed to bind to the host's Chrome binary:
```typescript
import { Config } from '@remotion/cli/config';

Config.setBrowserExecutable('C:/Program Files/Google/Chrome/Application/chrome.exe');
Config.setCodec('h264');
Config.setOverwriteOutput(true);
```

### Essential Web Studio Commands (from `web_studio/` directory):
```powershell
cd D:\Documents\AI-Video-Studio\web_studio

# Install dependencies (only in web_studio/):
npm.cmd install

# Type-check TypeScript:
npm.cmd run build

# Inspect available compositions:
npx.cmd remotion compositions src/index.ts

# Launch interactive Remotion Studio preview player:
npm.cmd start

# Render the 12-second 1080x1920 promo video:
npm.cmd run render
```

---

## 5. Host Application Paths (Adobe Creative Cloud 2025)

The host machine includes pre-installed Adobe applications. These must remain unmodified:

- **Adobe Premiere Pro 2025**:
  `C:\Program Files\Adobe\Adobe Premiere Pro 2025\Adobe Premiere Pro.exe` (v25.2.3)
- **Adobe After Effects 2025**:
  `C:\Program Files\Adobe\Adobe After Effects 2025\Support Files\AfterFX.exe` (v25.2.2)
- **After Effects CLI Renderer**:
  `C:\Program Files\Adobe\Adobe After Effects 2025\Support Files\aerender.exe` (v25.2.2x2)
- **Adobe Media Encoder 2025**:
  `C:\Program Files\Adobe\Adobe Media Encoder 2025\Adobe Media Encoder.exe` (v25.2.0)

---

## 6. AI Video Studio Local CLI (`cli.py`)

The project provides a unified Click-based CLI for managing jobs, inspecting diagnostics, synthesizing cut plans, rendering previews, approving proposals, and exporting to multi-target destinations:

```powershell
# 1. Inspect environment, tools, GPU status, and export capabilities:
.\.venv\Scripts\python.exe cli.py doctor

# 2. Register a new job with input media (optional custom scene-detection threshold):
.\.venv\Scripts\python.exe cli.py create-job --job-id demo_job --job-dir jobs/demo_job -i media/raw_inputs/clip1.mp4 -i media/raw_inputs/clip2.mp4 --scene-threshold 15.0

# 3. Analyze media, detect speech/scenes, and synthesize rough cut:
.\.venv\Scripts\python.exe cli.py analyze --job-dir jobs/demo_job

# 4. Inspect synthesized review package, rationales, and candidate cuts:
.\.venv\Scripts\python.exe cli.py show-review --job-dir jobs/demo_job

# 4b. Refine proposal cuts (apply visual cuts, speech pauses, or explicit timestamps):
.\.venv\Scripts\python.exe cli.py refine-cuts --job-dir jobs/demo_job --source scenedetect
.\.venv\Scripts\python.exe cli.py refine-cuts --job-dir jobs/demo_job --cut 12.5 --cut 25.0 --min-duration 0.5

# 5. Generate lightweight preview without approving (Remotion or FFmpeg; exports .srt sidecar):
.\.venv\Scripts\python.exe cli.py preview --job-dir jobs/demo_job --type remotion
.\.venv\Scripts\python.exe cli.py preview --job-dir jobs/demo_job --type ffmpeg

# 6. Explicitly authorize proposal version (mandatory gate):
.\.venv\Scripts\python.exe cli.py approve --job-dir jobs/demo_job --version 1 --by "lead_editor" -y

# 7. Export approved plan to desired destination:
.\.venv\Scripts\python.exe cli.py export --job-dir jobs/demo_job --target ffmpeg
.\.venv\Scripts\python.exe cli.py export --job-dir jobs/demo_job --target fcp7_xml
.\.venv\Scripts\python.exe cli.py export --job-dir jobs/demo_job --target remotion

# 8. Check persistent job status:
.\.venv\Scripts\python.exe cli.py status --job-dir jobs/demo_job
```
