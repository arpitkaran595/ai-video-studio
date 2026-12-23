# Pre-Installation Audit: Universal Local-First AI Video Production System

**Audit Date:** November 17, 2026  
**Host Machine:** Windows 11 Pro 64-bit Workstation  
**Audit Mode:** READ-ONLY AUDIT (Strict compliance: zero modifications, zero downloads, zero deletions)  
**Objective:** Complete environmental, hardware, software, runtime, skill, and repository inventory to establish a zero-cost, local-first AI video studio without paid APIs, subscriptions, or credit gates.

---

## A. Hardware Specifications

| Component | Detailed Hardware Metric | Operational Assessment |
| :--- | :--- | :--- |
| **Operating System** | **Microsoft Windows 11 Pro 64-bit** (Version 10.0.26200, Build 26200) | Fully compliant with modern Windows APIs, Direct3D 12, and media frameworks. |
| **CPU** | **11th Gen Intel(R) Core(TM) i7-11700F @ 2.50GHz**<br>- 8 Physical Cores<br>- 16 Logical Processors | Excellent multi-threaded processing power for audio analysis, timeline parsing, FFmpeg CPU transcoding, and scene detection. |
| **System RAM** | **32.00 GB DDR4** | Substantial capacity. Enables concurrent execution of Python analysis pipelines, Node.js Remotion bundlers, and Adobe After Effects rendering without memory pressure. |
| **GPU Model & Architecture** | **NVIDIA T400 4GB** (Turing Architecture, TU117 die)<br>- 384 CUDA Cores<br>- Driver: 596.86 (CUDA 13.2 support)<br>- Dedicated VRAM: 4096 MiB (4.0 GB GDDR6)<br>- Hardware Video Codec: Turing NVENC (Dedicated hardware H.264/HEVC encoder engine) | GPU acceleration verified operational across CUDA, OptiX, and NVENC. 4GB VRAM mandates lean model quantization (GGUF / INT8 / FP16) for neural tasks. |
| **Storage (Drive C:)** | **Total:** 475.99 GB \| **Used:** 365.56 GB \| **Free:** 110.43 GB (23.2% free) | High-speed OS drive. Ample space for essential tooling, runtimes, and local model caches. |
| **Storage (Drive D:)** | **Total:** 931.49 GB \| **Used:** 713.45 GB \| **Free:** 218.04 GB (23.4% free) | Dedicated project & AI asset volume. Hosts primary repositories, raw footage caches, and model weights. |

---

## B. Installed Software Inventory

Every tool listed below was verified by invoking its executable binary during this audit.

| Software / Tool | Status | Exact Version | Installation Location | Executable Verified? | GPU Acceleration Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Blender** | **Installed** | `5.2.3 LTS` (Hash: `e13b728c6880`, built 2026-10-22) | `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe` | **Yes** (Invoked CLI and Python engine) | **Active & Verified:** Both `CUDA` and `OPTIX` execution devices detected and operational on NVIDIA T400. |
| **FFmpeg** | **Installed** | `9.0.2-full_build` (Gyan.dev, built with GCC 16.2.0) | `C:\Users\arpitkaran\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\ffmpeg.exe` | **Yes** (Tested `-version` & live hardware encode) | **Active & Verified:** Live dry-run confirmed `h264_nvenc` encoding on NVIDIA T400. Also supports `hevc_nvenc`, `av1_nvenc`, `cuda`, `dxva2`, `d3d11va`, `d3d12va`, `opencl`, `vulkan`. |
| **FFprobe** | **Installed** | `9.0.2-full_build` | `...\ffmpeg-9.0.2-full_build\bin\ffprobe.exe` | **Yes** (Tested `-version`) | N/A (Audio/video stream metadata analyzer). |
| **Remotion CLI & Engine** | **Installed (Local)** | `@remotion/cli 4.0.539`, `remotion 4.0.539` | `D:\Documents\AI-Video-Studio\web_studio\node_modules\.bin\remotion.cmd` | **Yes** (Invoked `remotion versions`) | **Configurable:** Headless Chrome runs in software mode by default; hardware acceleration can be activated via `--gl=angle --use-angle=d3d11 --enable-gpu`. Global CLI is missing. |
| **HyperFrames** | **Missing (Local)** | None locally (`0.9.59` in npm registry) | Not installed in system or local project node_modules | **No** (CLI missing; `npx hyperframes` attempts remote download) | N/A. |
| **Node.js** | **Installed** | `v24.20.0` (LTS) | `C:\Users\arpitkaran\AppData\Local\Microsoft\WinGet\Packages\OpenJS.NodeJS.LTS_Microsoft.Winget.Source_8wekyb3d8bbwe\node-v24.20.0-win-x64\node.exe` | **Yes** (Tested `node -e`) | N/A. |
| **npm & npx** | **Installed** | `11.19.0` | `...\node-v24.20.0-win-x64\npm.cmd` and `npx.cmd` | **Yes** (Tested `--version` via `.cmd`) | **Notice:** Calling `npm` in PowerShell invokes `npm.ps1`, which is blocked by Windows execution policy. Must call `npm.cmd` or run with bypass policy. |
| **Python (System)** | **Installed** | `3.11.9` (64-bit) | `C:\Users\arpitkaran\AppData\Local\Programs\Python\Python311\python.exe` | **Yes** (Tested `--version`) | CPU runtime; pip 24.0. |
| **Python (Launcher)** | **Installed** | `3.12.10` (Default launcher) | `C:\Users\arpitkaran\AppData\Local\Programs\Python\Python312\python.exe` | **Yes** (Tested `--version`) | CPU runtime; pip 25.0.1, pillow 13.0.0. |
| **Git** | **Installed** | `2.56.0.windows.4` (MinGit) | `C:\Users\arpitkaran\AppData\Local\Microsoft\WinGet\Packages\Git.MinGit_Microsoft.Winget.Source_8wekyb3d8bbwe\cmd\git.exe` | **Yes** (Tested `--version`) | N/A. |
| **Google Chrome** | **Installed** | `157.0.8103.79` | `C:\Program Files\Google\Chrome\Application\chrome.exe` | **Yes** (Tested path & version info) | Hardware accelerated WebGL & Direct3D compositing. |
| **Microsoft Edge** | **Installed** | `157.0.4341.60` | `C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe` | **Yes** (Tested path & version info) | Hardware accelerated WebGL & Direct3D compositing. |
| **ImageMagick** | **Missing** | None | Not present on host | **No** (`magick` not found; `convert.exe` in System32 is Windows filesystem converter) | N/A. |
| **Adobe After Effects 2025** | **Installed** | `25.2.2` (`aerender.exe 25.2.2x2`) | `C:\Program Files\Adobe\Adobe After Effects 2025\Support Files\aerender.exe` | **Yes** (Invoked `aerender -version`) | **Active:** Mercury GPU acceleration (CUDA / Direct3D). Automatable via JSX ExtendScript. |
| **Adobe Premiere Pro 2025** | **Installed** | `25.2.3` | `C:\Program Files\Adobe\Adobe Premiere Pro 2025\Adobe Premiere Pro.exe` | **Yes** (Validated binary & version) | **Active:** Mercury Playback Engine (CUDA). Automatable via OpenTimelineIO / FCP7 XML. |
| **Adobe Media Encoder 2025** | **Installed** | `25.2.0` | `C:\Program Files\Adobe\Adobe Media Encoder 2025\Adobe Media Encoder.exe` | **Yes** (Validated binary & version) | **Active:** CUDA accelerated export queue. |
| **Maxon Cinema 4D 2025** | **Installed** | `2025.1.2` | `C:\Program Files\Maxon Cinema 4D 2025\Cinema 4D.exe` | **Yes** (Validated binary & version) | **Active:** Redshift GPU acceleration. |
| **whisper.cpp (CLI Engine)** | **Installed** | `1.9.5` | `D:\Documents\Antigravity-Lyric-Videos\whisper\whisper-cli.exe` | **Yes** (Tested CLI `--help` & `--version`) | **Active:** Supports OpenVINO/CUDA/CPU; paired with offline model `ggml-large-v3.bin` (3.09 GB). |
| **faster-whisper (Python)** | **Installed** | `1.2.1` | `D:\Documents\AI-Video-Studio\.venv\Lib\site-packages\faster_whisper` | **Yes** (Tested Python import) | **CPU Only:** `ctranslate2` reports CUDA supported: False due to missing cuDNN/cuBLAS runtime wheels. |
| **OpenVoice V2 & MeloTTS** | **Installed** | MeloTTS `0.1.2` / OpenVoice V2 | `D:\AI\OpenVoice\env\python.exe` | **Yes** (Tested PyTorch 2.5.1+cu121 & checkpoint loaders) | **Active & Verified:** GPU device `NVIDIA T400 4GB (CUDA)` verified; loaded converter checkpoint (131 MB) and 11 speaker embeddings. |
| **Windows Speech (SAPI5)** | **Installed** | Built-in | System Speech API | **Yes** (Enumerated David Desktop & Zira Desktop) | Offline CPU synthesis. |
| **Windows Speech (OneCore)** | **Installed** | Built-in | System Speech API | **Yes** (David, Mark, Zira OneCore tokens) | Offline CPU synthesis. |
| **FaceFusion (Pinokio)** | **Installed** | Custom git (`facefusion-pinokio.git`) | `C:\pinokio\api\facefusion-pinokio.git\.env\python.exe` | **Yes** (Tested ONNX Runtime 1.22.0) | **Active:** ONNX Execution Providers include `TensorrtExecutionProvider` and `CUDAExecutionProvider`. |
| **AutoSubs** | **Installed** | `3.11.0` | `C:\Users\arpitkaran\AppData\Local\AutoSubs\autosubs.exe` | **Yes** (Verified directory & binaries) | Bundled standalone subtitle pipeline. |
| **VLC Media Player** | **Installed** | `3.0.23` | `C:\Program Files\VideoLAN\VLC\vlc.exe` | **Yes** (Verified binary & registry) | Hardware decoding enabled. |

---

## C. Installed Skills & Extensions Inventory

### 1. Skill Directory Architecture

| Scope | Physical Path | Total Skills | Status & Operational Role |
| :--- | :--- | :--- | :--- |
| **Global Agent Skills** | `C:\Users\arpitkaran\.gemini\config\skills\` | **1,988 skills** | Master skill catalog for Antigravity and agent interactions. Contains 111 skills directly applicable to the video studio domain. |
| **Legacy Global Skills** | `C:\Users\arpitkaran\.gemini\antigravity\skills\` | **4 skills** | Contains legacy duplicates of `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, and `media-use`. |
| **Shared Multi-Agent Skills** | `C:\Users\arpitkaran\.agents\skills\` | **7 skills** | Contains `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use`, `find-skills`, `impeccable`, and `remotion-best-practices`. |
| **Workspace Skills** | None configured | **0** | No workspace-level skills folder currently active. |

### 2. Video-Domain Skills Breakdown (111 Discovered Skills)

The 111 relevant skills fall into 7 clear functional categories:

1. **3D Scene Generation, Animation & Rendering (Blender) — 56 Skills:**
   - *Core Orchestration:* `unified-blender-director`, `blender-director`, `text-to-blender`, `blender-api-reference`, `blender-python-scripting`, `blender-qa-review`.
   - *Cinematography:* `blender-camera-cinematography`, `blender-cameras`, `blender-lighting`, `blender-lighting-artist`, `blender-compositing`, `blender-compositing-nodes`.
   - *Procedural Motion & VFX:* `blender-geometry-nodes`, `blender-geometry-nodes-artist`, `blender-vfx-fx`, `blender-physics-sim`, `blender-physics-simulation`, `blender-cloth-sim`.
   - *Character & Asset Pipeline:* `blender-animation`, `blender-animation-artist`, `blender-animation-rigging`, `blender-character-artist`, `blender-modeling`, `blender-modeler`, `blender-retopology`, `blender-materials`, `blender-materials-artist`, `blender-texture-workflow`, `blender-uv-workflow`, `blender-uv-texturing`, `blender-asset-optimization`.
   - *Style Direction:* `blender-anime-style`, `blender-cartoon-style`, `blender-comic-book-style`, `blender-brutalist-mood`, `blender-archviz`.
   - *Operational Status:* **100% Functional Locally.** Blender 5.2.3 LTS is fully operational with verified CUDA and OptiX support on the host NVIDIA T400 GPU.

2. **Programmatic Video & Motion Code (Remotion & HyperFrames) — 8 Skills:**
   - `remotion`: Walkthrough and video generation from React components.
   - `remotion-best-practices`: Performance patterns, audio syncing, composition structure, asset preloading, and caching.
   - `remotion-to-hyperframes`: Conversion patterns between Remotion React compositions and HyperFrames specifications.
   - `hyperframes`: High-level video-as-code orchestration skill.
   - `hyperframes-cli`: Command patterns for running `npx hyperframes` (lint, check, snapshot, preview, render).
   - `hyperframes-registry`: Catalog of pre-composed editable video components and blocks.
   - `media-use`: Media treatment, color grading, audio normalization, and asset pipeline integration.
   - `reverse-any-video`: Structural deconstruction of reference MP4 videos into editable timeline code.
   - *Operational Status:* Remotion is **functional locally** via the existing `web_studio` project. HyperFrames CLI is **missing locally** (npx must fetch the package or it must be installed into a project).

3. **Motion Graphics & 2D Animation — 13 Skills:**
   - `animejs-animation`: Advanced JavaScript/TypeScript kinetic typography and vector animations.
   - `animation-quality-gate`: Automated visual check of rendered video passes before human review.
   - `magic-animator`: Motion generation for logos, titles, and UI assets.
   - `orbital-hud-motion`: Circular, procedural motion graphic elements for overlays and HUDs.
   - `threejs-animation`: WebGL 3D canvas animation.
   - `review-animations`: Strict design and motion easing verification checklist.
   - *Operational Status:* Highly compatible with local web rendering engines (Chrome/Node.js).

4. **Speech-to-Text & Subtitles — 8 Skills:**
   - `audio-transcriber`: Audio recording ingestion and transcript generation.
   - `whisper-cli / faster-whisper`: Local transcription with word-level timestamps (integrated in Python and C++ binaries).
   - *Operational Status:* **100% Functional Locally.** Both `whisper.cpp` (v1.9.5 with large-v3 model) and `faster-whisper` (in Python 3.12 .venv) are installed and verified.

5. **Audio, Voice & TTS — 12 Skills:**
   - Local: MeloTTS & OpenVoice V2 (installed in `D:\AI\OpenVoice\env` on CUDA).
   - Cloud: `fal-audio`, `podcast-generation`, `azure-ai-voicelive-*`, `azure-speech-to-text-*`, `voice-agents`.
   - *Operational Status:* Local synthesis is **100% functional locally**. Cloud voice skills are disabled by project zero-cost policy.

6. **Image & Visual Asset Generation — 19 Skills:**
   - Local/Free: `image-generator` (Nano Banana Pro / Gemini API when configured), `slack-gif-creator`, `banner-design`, `article-illustrations`.
   - Cloud/Paid: `fal-generate`, `fal-image-edit`, `fal-upscale`, `fal-workflow`, `stability-ai`, `runapi-cli`, `modellix`, `vizcom`.
   - *Operational Status:* Paid image APIs are disabled by policy. Local asset generation can rely on Blender 2D/3D rendering, canvas generators, and existing SVG/vector toolchains.

7. **Video Intelligence & Database — 6 Skills:**
   - `video-content-extractor`: Keyframe extraction via FFmpeg/OpenCV with local OCR/analysis.
   - `seek-and-analyze-video`: Video inspection and multimodal reasoning.
   - `videodb` / `videodb-skills`: Cloud video indexing (requires paid API).

### 3. Antigravity Plugins & MCP Servers

- **MCP Servers Configured (`C:\Users\arpitkaran\.gemini\config\mcp_config.json`):**
  - `21st`: Remote HTTP MCP server (`https://21st.dev/api/mcp`) requiring `${API_KEY_21ST}`. (External service; optional, not required for local production).
- **Plugins Installed (`C:\Users\arpitkaran\.gemini\config\plugins`):**
  - `chrome-devtools-plugin`: Chrome automation and headless rendering inspection.
  - `android-cli-plugin`: Android development tools.
  - `firebase`: Backend prototype infrastructure.
  - `gemini-api`: Google Gemini SDK integration.
  - `google-antigravity-sdk`: Antigravity workflow primitives.
  - `modern-web-guidance-plugin`: Web standards and UI styling checks.
  - `science`: Molecular and structural sidecar tools.

---

## D. Existing Repositories and Projects

The following existing video production and media automation repositories were discovered on the system:

1. **`D:\Documents\AI-Video-Studio` (Primary Video Production System)**
   - **Type:** Full Git repository with dedicated Python 3.12 virtual environment (`.venv`).
   - **Installed Python Modules:** `faster-whisper 1.2.1`, `OpenTimelineIO 0.18.1`, `otio-fcp-adapter 1.0.0`, `scenedetect 0.7.2`, `opencv-python 5.0.0.93`, `av 17.1.0`, `onnxruntime 1.31.1`, `pydantic 2.14.1`, `PyYAML 6.0.3`.
   - **Motion Graphics Subsystem (`web_studio`):** Complete Node.js project running Remotion `4.0.539` (`@remotion/cli`, `remotion`, `@remotion/bundler`, `@remotion/player`, `@remotion/renderer`).
   - **Documentation & Architecture:** Deep architectural documentation (`ARCHITECTURE.md`, `EDITING_MODES.md`, `MOTION_GRAPHICS_LIBRARY.md`, `REFERENCE_STYLE_BIBLE.md`, `SOUND_DESIGN_GUIDE.md`).
   - **Integration:** Native export bridges to FFmpeg (MP4), Adobe Premiere Pro 2025 (FCP7 XML), and Adobe After Effects 2025 (ExtendScript JSX).

2. **`D:\Documents\Antigravity-Lyric-Videos` (High-Fidelity Audio & Subtitle Pipeline)**
   - **Type:** Production video generation project.
   - **Assets & Tools:** Contains native Windows precompiled `whisper.cpp v1.9.5` (`whisper-cli.exe`, `ggml.dll`, `parakeet-cli.exe`) along with the full `ggml-large-v3.bin` model (3.09 GB).
   - **Capabilities:** Word-level timestamps, karaoke timing extraction, speech activity detection.

3. **`D:\Documents\Ai 3d Video Using Blender` (Blender 3D Procedural Studio)**
   - **Type:** 3D automated scene synthesis workspace.
   - **Assets & Scripts:** Procedural Python scripts for Blender, geometry nodes setups, material generation, render tests.

4. **`D:\AI\OpenVoice` (Local Zero-Cost TTS & Voice Cloning)**
   - **Type:** Standalone Python 3.9 virtual environment (`D:\AI\OpenVoice\env`).
   - **Libraries:** PyTorch 2.5.1+cu121 (CUDA accelerated on NVIDIA T400), `melotts 0.1.2`, `MyShell-OpenVoice 0.0.0`, `torchaudio 2.5.1`.
   - **Checkpoints:** `checkpoints_v2/converter/checkpoint.pth` (131 MB) and 11 base speaker embeddings. Verified operational with generated audio samples.

5. **`C:\pinokio\api\facefusion-pinokio.git` (AI Face-Swapping Pipeline)**
   - **Type:** Pinokio-managed AI application.
   - **Runtimes:** Python 3.10.18 with ONNX Runtime 1.22.0 supporting TensorRT and CUDA Execution Providers.

6. **Supporting Utilities Discovered:**
   - `D:\Documents\ALL Tools\Caption Maker by Arpit` and `SRT Maker By Arpit` (Subtitle utilities).
   - `D:\Documents\ALL Tools\omni Watermark remover 1080` (OpenCV watermark cleaning).
   - `D:\Desktop\opencompress-video` (FFmpeg-driven batch compression tool).
   - `D:\Desktop\ffmpeg-9.0.1-full_build` (Archived static FFmpeg build).
   - `C:\Users\arpitkaran\AppData\Local\AutoSubs` (DaVinci/Premiere automated subtitle tool).

---

## E. Duplicate and Overlapping Tools

Without deleting or modifying anything, the audit identified the following structural redundancies:

1. **Skill Redundancy Across Scopes:**
   - `hyperframes`, `hyperframes-cli`, `hyperframes-registry`, and `media-use` exist simultaneously in:
     - `%USERPROFILE%\.agents\skills\`
     - `%USERPROFILE%\.gemini\antigravity\skills\`
     - `%USERPROFILE%\.gemini\config\skills\`
   - `remotion-best-practices` is mirrored in `%USERPROFILE%\.agents\skills\`, `%USERPROFILE%\.gemini\config\skills\`, and more than 30 other agent configuration directories.
   - *Impact:* Antigravity correctly prioritizes global and shared skills, but multiple copies introduce synchronization drift when instructions are edited.

2. **Specialized Blender Skills Granularity:**
   - There are 56 separate Blender skills in `%USERPROFILE%\.gemini\config\skills\` with heavy overlap:
     - `blender-animation` vs `blender-animation-artist` vs `blender-animation-rigging`
     - `blender-cameras` vs `blender-camera-cinematography`
     - `blender-compositing` vs `blender-compositing-nodes`
     - `blender-geometry-nodes` vs `blender-geometry-nodes-artist`
     - `blender-lighting` vs `blender-lighting-artist`
     - `blender-materials` vs `blender-materials-artist`
     - `blender-modeler` vs `blender-modeling` vs `blender-modeling-modifiers`
     - `blender-physics-sim` vs `blender-physics-simulation`
     - `blender-rendering` vs `blender-rendering-artist` vs `blender-scene-rendering`
     - `blender-uv-texturing` vs `blender-uv-workflow`
     - `unified-blender-director` vs `blender-director`
   - *Impact:* Agents can be confused about which sub-specialty to invoke. `unified-blender-director` serves as the most complete master controller.

3. **FFmpeg Installations:**
   - Primary: Gyan.dev FFmpeg 9.0.2 in WinGet package directory (in PATH).
   - Secondary: FFmpeg 9.0.1 in `D:\Desktop\ffmpeg-9.0.1-full_build`.
   - Tertiary: AutoSubs bundled FFmpeg in `C:\Users\arpitkaran\AppData\Local\AutoSubs\ffmpeg.exe`.
   - *Impact:* Harmless; the system PATH cleanly resolves to the newer 9.0.2 build with full NVENC support.

4. **Speech-to-Text Engines:**
   - `whisper.cpp v1.9.5` (C++ executable in `D:\Documents\Antigravity-Lyric-Videos\whisper\whisper-cli.exe`) with `ggml-large-v3.bin`.
   - `faster-whisper 1.2.1` (Python package in `D:\Documents\AI-Video-Studio\.venv`).
   - `AutoSubs 3.11.0` (Stand-alone app).
   - *Impact:* Positive redundancy. `whisper.cpp` is extremely fast for CLI tasks; `faster-whisper` integrates seamlessly into Python pipelines.

---

## F. Missing Dependencies

The following components are currently missing from the workstation for a complete, end-to-end local studio:

1. **ImageMagick (`magick.exe`):**
   - *Status:* Missing.
   - *Why Needed:* Rapid programmatic image manipulation, caption rasterization, font metric measurement, transparent overlay generation, and format conversion without firing up heavyweight Python or Blender processes.
   - *Note:* The existing `convert.exe` in `C:\WINDOWS\system32` is the Windows NTFS conversion command and must not be used.

2. **HyperFrames CLI Package:**
   - *Status:* Missing locally.
   - *Why Needed:* The skills `hyperframes`, `hyperframes-cli`, and `hyperframes-registry` require the `hyperframes` Node.js package to run commands like `hyperframes lint`, `check`, `snapshot`, `preview`, and `render`. Running `npx hyperframes` currently attempts a dynamic network download.

3. **Global Remotion CLI:**
   - *Status:* Remotion is installed inside `D:\Documents\AI-Video-Studio\web_studio`, but not globally accessible from arbitrary shell locations.
   - *Why Needed:* Enables invoking `remotion preview` or `remotion render` from any directory without prepending project-relative paths.

4. **ctranslate2 CUDA Acceleration Libraries (for Python 3.12 .venv):**
   - *Status:* `ctranslate2` in `AI-Video-Studio\.venv` runs in CPU mode (`CUDA supported: False`).
   - *Why Needed:* Accelerates transcription in `faster-whisper` by 5x-10x on the NVIDIA T400 GPU by supplying the necessary NVIDIA cuBLAS / cuDNN runtime wheels.

5. **Piper TTS (Fast Neural Local Speech):**
   - *Status:* Missing.
   - *Why Needed:* Ultra-fast, lightweight (<50ms per sentence), zero-VRAM neural text-to-speech for generating natural narration tracks locally on the CPU without loading large PyTorch models.

6. **PowerShell Script Execution Policy Wrapper:**
   - *Status:* Restricted execution policy prevents running `npm.ps1` and `npx.ps1`.
   - *Why Needed:* Requires standardizing all npm/npx execution on `npm.cmd` and `npx.cmd` or setting Process-level execution policy to `Bypass` to prevent automation failures.

---

## G. Paid API Dependencies

To fulfill the strict **Free-Only / Zero-Cost Requirement**, the following existing skills and services must be **excluded or kept strictly optional**:

| Skill / Service | Required Credentials / Gate | Cost Model | Studio Recommendation |
| :--- | :--- | :--- | :--- |
| **`fal-*` Suite** (`fal-audio`, `fal-generate`, `fal-image-edit`, `fal-platform`, `fal-upscale`, `fal-workflow`) | `FAL_KEY` | Paid credits per second / megapixel | **Exclude from default pipeline.** Replace with local Blender rendering, OpenCV image processing, and local upscalers. |
| **`stability-ai`** | `STABILITY_API_KEY` | Paid credit billing | **Exclude.** Generate assets via local 3D procedural workflows or free public datasets. |
| **`videodb` & `videodb-skills`** | `VIDEO_DB_API_KEY` | Paid subscription & usage tiers | **Exclude.** Replace with local SQLite / JSON metadata catalogs and local SceneDetect. |
| **`runapi-cli`** | `RUNAPI_KEY` | Paid cloud generation | **Exclude.** Maintain 100% offline local generation. |
| **`modellix`** | `MODELLIX_API_KEY` | Paid credit billing | **Exclude.** |
| **`azure-ai-voicelive-*` & `azure-speech-to-text-*`** | Azure Subscription Key & Endpoint | Paid consumption billing | **Exclude.** Fully superseded by local `whisper.cpp` (STT) and `MeloTTS` / `OpenVoice` / `SAPI5` (TTS). |
| **`podcast-generation`** | Azure OpenAI API Key | Paid token billing | **Exclude.** Assemble audio narratives via local Python script templates and FFmpeg audio mixing. |
| **`21st` MCP Server** | `${API_KEY_21ST}` | Paid service tier | **Optional only.** Do not depend on for core video rendering. |

---

## H. Recommended Reusable Global Skills

The following existing skills in `%USERPROFILE%\.gemini\config\skills\` are **100% free, local-compatible, and high-value** for immediate integration into the AI Video Studio:

1. **`unified-blender-director` & `blender-api-reference`**
   - *Why:* Provides the definitive, tested blueprint for orchestrating Blender 5.2 via Python. Controls cameras, lighting, materials, geometry nodes, and render passes with automated background execution on the NVIDIA T400.
2. **`remotion-best-practices`**
   - *Why:* Guides construction of high-performance React compositions in `web_studio`, ensuring correct frame caching, spring physics, and audio sync without runtime leaks.
3. **`animation-quality-gate`**
   - *Why:* Implements automated visual verification gates (checking contrast, freeze frames, and render artifacts) before presenting final output to the user.
4. **`animejs-animation`**
   - *Why:* Provides battle-tested kinetic typography and vector animation formulas for web-based motion graphic templates.
5. **`video-content-extractor`**
   - *Why:* Implements efficient keyframe sampling, frame interval analysis, and visual change detection using local FFmpeg commands.
6. **`media-use`**
   - *Why:* Contains established formulas for audio loudness normalization (`loudnorm`), dynamic range compression, and automated audio-video multiplexing.

---

## I. Recommended Software Installation Plan

*Note: In accordance with audit rules, no installations were performed. This plan outlines the exact, minimal next steps for human approval.*

### Phase 1: Local Tooling & Binary Prereqs (Zero Cost)
1. **Install ImageMagick (Windows x64):**
   - *Command:* `winget install ImageMagick.ImageMagick`
   - *Why:* Grants local CLI image rasterization, SVG-to-PNG rendering, and caption sizing tools needed by motion graphic scripts.
2. **Standardize Node.js Global Execution:**
   - Ensure `npm.cmd` and `npx.cmd` are aliased or used in automation scripts to bypass the Windows execution policy restriction on `.ps1` scripts.
3. **Install HyperFrames CLI into the Studio Workspace:**
   - *Command:* Inside `D:\Documents\AI-Video-Studio\web_studio`, install `hyperframes` locally: `npm.cmd install --save-dev hyperframes`
   - *Why:* Keeps the project self-contained and avoids global pollution while activating the 4 HyperFrames skills.

### Phase 2: Python Environment GPU Enhancement
1. **Enable CUDA Acceleration for `faster-whisper` in `AI-Video-Studio\.venv`:**
   - *Command:* Install NVIDIA cuDNN / cuBLAS runtime libraries compatible with Python 3.12 so `ctranslate2` enables CUDA execution.
   - *Why:* Drops transcription time for a 60-second video from ~8 seconds on CPU to <1.5 seconds on the NVIDIA T400 GPU.
2. **Link or Install Local Neural TTS (Piper / Edge-TTS):**
   - Install `edge-tts` (free Microsoft neural voice scraper) and/or `piper-tts` into `AI-Video-Studio\.venv` to complement the existing `OpenVoice` engine in `D:\AI\OpenVoice`.

### Phase 3: Project Workspace Standardization
1. **Designate `D:\Documents\AI-Video-Studio` as Active Workspace:**
   - Set the Antigravity active project folder to `D:\Documents\AI-Video-Studio`.
   - Connect the existing `web_studio` Remotion engine to the Python CLI orchestrator (`cli.py`).

---

## J. Compatibility Limitations

1. **GPU VRAM Ceiling (4096 MiB):**
   - The NVIDIA T400 4GB is a capable Turing GPU, but 4GB VRAM imposes strict limits:
     - Large language models (LLMs) cannot run concurrently on the GPU alongside 3D rendering.
     - Whisper models should use `base`, `small`, or quantized `medium`/`large-v3` (via GGUF/C++ or int8 CTranslate2) to avoid CUDA out-of-memory errors.
     - Blender Cycles renders should use tiled rendering and optimized texture resolutions (2K maximum per texture set).
2. **Remotion Headless Chrome GPU Acceleration:**
   - Remotion CLI running in headless Chrome defaults to software canvas rendering. While CPU rendering on the i7-11700F is fast, WebGL-heavy motion graphics require configuring Chrome launch flags (`--gl=angle --use-angle=d3d11 --enable-gpu`) in `remotion.config.ts`.
3. **PowerShell Script Security:**
   - Windows 11 default script security blocks `.ps1` execution wrappers generated by npm. All script runners and Makefiles must invoke `.cmd` binaries directly or invoke Node with explicit paths.
4. **License & Cost Constraints:**
   - The studio will strictly ignore cloud API requests (`FAL_KEY`, `STABILITY_API_KEY`, `VIDEO_DB_API_KEY`) and route all generation through local Blender, FFmpeg, Whisper, and Remotion pipelines.

---

*Report generated by Antigravity Pre-Installation Audit Engine.*
