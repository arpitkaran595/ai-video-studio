# AI Video Studio — Comprehensive Technology, Dependency & Usage Audit

**Audit Date**: 2026-10-30  
**Host PC**: Intel Core i7-11700F (8C/16T) | 32 GB RAM | NVIDIA T400 (4GB VRAM, Driver 596.86) | Windows 11 Pro (x64)  
**Project Root**: `D:\Documents\AI-Video-Studio`  
**Environments Inspected**:
- Python Virtual Environment: `D:\Documents\AI-Video-Studio\.venv` (Python 3.12.10)
- Node.js Studio Environment: `D:\Documents\AI-Video-Studio\web_studio` (Node.js v24.20.0, npm 11.19.0)
- System PATH & WinGet Binaries: `C:\Users\arpitkaran\AppData\Local\Microsoft\WinGet\Packages\...`

---

## 1. Executive Summary & Technology Matrix

| Technology | Category | Status Classification | Exact Version | Location | Imported / Used in Code? | Test / Build Proof |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **FFmpeg** | Video & Compositing | **Installed and actively used** | `9.0.2-full_build` | WinGet System PATH | Yes (CLI invocation via `subprocess`) | `render_preview_creative_v3.mp4`, bitstream null check PASS |
| **ffprobe** | Video & Compositing | **Installed and actively used** | `9.0.2-full_build` | WinGet System PATH | Yes (`core/analyzer/probing.py`) | 152 / 152 tests PASS |
| **OpenCV (`cv2`)** | Video & Compositing | **Installed and actively used** | `5.0.0.93` (`cv2==5.0.0`) | Project `.venv` | Yes (88+ files across `core/`, `scripts/`, `tests/`) | B-roll generation, style analyzer, bilateral filter |
| **PySceneDetect** | Video & Compositing | **Installed and actively used** | `0.7.2` | Project `.venv` | Yes (`core/analyzer/scene_detector.py`) | `tests/test_refiner.py` PASS |
| **OpenTimelineIO** | Video & Compositing | **Installed and actively used (Test Validation)** | `0.18.1` | Project `.venv` | Yes (`tests/test_fcp7_xml_builder.py`, `tests/test_timeline_compatibility.py`) | OTIO XML validation PASS |
| **RVM (MobileNetV3)** | Video & Compositing | **Installed and actively used** | `v1.0.0` (FP32 ONNX) | Project `assets/models/` | Yes (Scripts & compositing pipelines) | 32-frame benchmark, 44s preview v3 render PASS |
| **Pillow (`PIL`)** | Video & Compositing | **Missing (Not needed)** | N/A (Not installed) | N/A | No (0 files; OpenCV/NumPy handles all image tasks) | N/A |
| **PyAV (`av`)** | Video & Compositing | **Installed and actively used (Internal)** | `17.1.0` | Project `.venv` | Yes (Direct backend of `faster-whisper`) | Audio extraction & transcription PASS |
| **faster-whisper** | AI & Media Processing | **Installed and actively used** | `1.2.1` | Project `.venv` | Yes (`core/analyzer/transcriber.py`) | `tests/test_transcriber.py` PASS |
| **CTranslate2** | AI & Media Processing | **Installed and actively used (Internal)** | `4.8.4` | Project `.venv` | Yes (Quantized inference engine inside `faster-whisper`) | Transcribes speech @ 15x realtime on CPU |
| **ONNX Runtime** | AI & Media Processing | **Installed and actively used** | `1.31.1` (`CPUExecutionProvider`) | Project `.venv` | Yes (`scripts/benchmark_rvm_32frames.py`, `scripts/render_preview_creative_v3.py`) | RVM inference @ 114.96ms/frame on CPU |
| **Pydantic** | AI & Media Processing | **Installed and actively used** | `2.14.1` (`pydantic_core 2.50.1`) | Project `.venv` | Yes (12 core models across `core/analyzer/`, `core/timeline/`, `core/style_engine/`) | Full test suite validation |
| **NumPy** | Numerical & Compositing | **Installed and actively used** | `2.5.4` | Project `.venv` | Yes (88+ files across `core/`, `scripts/`, `tests/`) | Array operations, alpha blending, motion math |
| **Remotion** | Animation & Motion Graphics | **Installed and actively used** | `4.0.539` | `web_studio/node_modules/` | Yes (`web_studio/src/`, `core/exporters/remotion_manifest_builder.py`) | `npm.cmd --prefix web_studio run build` PASS |
| **React** | Animation & Motion Graphics | **Installed and actively used** | `19.3.1` (`react-dom 19.3.1`) | `web_studio/node_modules/` | Yes (`web_studio/src/components/`, `compositions/`) | Remotion React component tree compiles cleanly |
| **TypeScript** | Animation & Motion Graphics | **Installed and actively used** | `5.9.3` | `web_studio/node_modules/` | Yes (`web_studio/tsconfig.json`, `src/**/*.ts*`) | `npx.cmd tsc --noEmit` PASS (0 errors) |
| **GSAP** | Animation & Motion Graphics | **Missing** | N/A (Not installed) | N/A | No (0 files) | N/A |
| **Hyperframe (HeyGen)**| Animation & Motion Graphics | **Missing** | N/A (Not installed) | N/A | No (0 files) | N/A |
| **Three.js** | Animation & Motion Graphics | **Missing** | N/A (Not installed) | N/A | No (0 files) | N/A |

---

## 2. In-Depth Verification of Every Technology

### A. Animation & Motion Graphics

#### 1. Remotion (`remotion` & `@remotion/cli`)
1. **Installed or Missing**: Installed.
2. **Exact Version**: `4.0.539`.
3. **Installation Location**: Project-local inside `web_studio/node_modules/remotion` and `web_studio/node_modules/@remotion/cli`.
4. **Imported or Used**: Yes, imported throughout `web_studio/src/` and orchestrated via `core/exporters/remotion_manifest_builder.py`.
5. **Source Files**:
   - `web_studio/src/index.ts`
   - `web_studio/src/Root.tsx`
   - `web_studio/src/compositions/VerticalPromo.tsx`
   - `web_studio/src/components/Background.tsx`
   - `web_studio/src/components/TitleCard.tsx`
   - `web_studio/src/components/KineticCaption.tsx`
   - `core/exporters/remotion_manifest_builder.py`
   - `core/cli.py`
6. **Actual Feature Performed**: Programmatic React-based vertical motion graphics rendering, procedural animated gradients, kinetic spring title cards, and time-synchronized word captions.
7. **Proof of Functionality**: `npm.cmd --prefix web_studio run build` bundles bundle without error (`remotion bundle`); tested in test suite (`tests/test_cli.py`).
8. **Classification**: **Installed and actively used**.

#### 2. React & React DOM (`react`, `react-dom`)
1. **Installed or Missing**: Installed.
2. **Exact Version**: `19.3.1` (types `@types/react@19.3.0`, `@types/react-dom@19.3.0`).
3. **Installation Location**: Project-local inside `web_studio/node_modules/`.
4. **Imported or Used**: Yes, imported in all TSX components in `web_studio/src/`.
5. **Source Files**: `web_studio/src/Root.tsx`, `VerticalPromo.tsx`, `Background.tsx`, `TitleCard.tsx`, `KineticCaption.tsx`.
6. **Actual Feature Performed**: UI component tree rendering, reactive state interpolation, and DOM tree construction for Remotion headless Chrome rasterization.
7. **Proof of Functionality**: Remotion bundle passes with zero compilation or runtime errors.
8. **Classification**: **Installed and actively used**.

#### 3. TypeScript (`typescript`)
1. **Installed or Missing**: Installed.
2. **Exact Version**: `5.9.3`.
3. **Installation Location**: Project-local inside `web_studio/node_modules/typescript`.
4. **Imported or Used**: Yes, provides static type checking across `web_studio/src/**/*.ts*` and interfaces in `web_studio/src/types/manifest.ts`.
5. **Source Files**: `web_studio/tsconfig.json`, `web_studio/src/types/manifest.ts`, etc.
6. **Actual Feature Performed**: Type validation for props, motion states, edit manifest inputs, and Remotion composition interfaces.
7. **Proof of Functionality**: `npx.cmd tsc --noEmit` inside `web_studio/` executes cleanly with exit code 0.
8. **Classification**: **Installed and actively used**.

#### 4. GSAP (GreenSock Animation Platform)
1. **Installed or Missing**: **Missing** (Not installed).
2. **Exact Version**: None.
3. **Installation Location**: N/A.
4. **Imported or Used**: No (0 files).
5. **Source Files**: None.
6. **Actual Feature Performed**: None in current code. Current animations use Remotion springs (`spring()`, `interpolate()`) in React and mathematical bicubic easing (`smoothstep`) in Python (`core/timeline/motion.py`).
7. **Proof of Functionality**: N/A.
8. **Classification**: **Missing**.

#### 5. Hyperframe / HyperFrames
1. **Installed or Missing**: **Missing** (Not installed).
2. **Exact Version**: None.
3. **Installation Location**: N/A.
4. **Imported or Used**: No (0 files).
5. **Source Files**: None.
6. **Actual Product Identification**:
   - **Product**: HeyGen's open-source **HyperFrames** framework (Apache 2.0).
   - **Distinction from other tools**: HyperFrames is an agent-native, code-driven video engine that renders raw HTML/CSS/JavaScript and GSAP timelines into MP4 videos via headless Chrome and FFmpeg without requiring React. It should not be confused with proprietary UI wireframing plugins or unrelated optical frame interpolators.
7. **Proof of Functionality**: N/A.
8. **Classification**: **Missing** (Remotion currently fills the programmatic web video rendering role).

#### 6. Three.js (`three`)
1. **Installed or Missing**: **Missing** (Not installed).
2. **Exact Version**: None.
3. **Installation Location**: N/A.
4. **Imported or Used**: No (0 files; string occurrences in code were descriptive English labels like "three-layer sandwich").
5. **Source Files**: None.
6. **Actual Feature Performed**: None.
7. **Proof of Functionality**: N/A.
8. **Classification**: **Missing**.

---

### B. Video & Compositing

#### 1. FFmpeg & ffprobe
1. **Installed or Missing**: Installed globally via WinGet Gyan full build.
2. **Exact Version**: `9.0.2-full_build-www.gyan.dev` (built with gcc 16.2.0, MSYS2).
3. **Installation Location**: `C:\Users\arpitkaran\AppData\Local\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-9.0.2-full_build\bin\`.
4. **Imported or Used**: Yes, invoked via `core/analyzer/probing.py`, `core/analyzer/proxy_generator.py`, `core/analyzer/audio_extractor.py`, `core/exporters/ffmpeg_builder.py`, and rendering scripts.
5. **Source Files**: 29+ files in `core/` and `scripts/`.
6. **Actual Feature Performed**: Video probing, format inspection, 16kHz mono audio extraction, multi-stream demuxing, bicubic subpixel zoom motion synthesis, audio sidechain ducking, ASS subtitle burning, and H.264/AAC MP4 encoding.
7. **Proof of Functionality**: Rendered all previews (`preview_creative_v1.mp4`, `v2.mp4`, `v3.mp4`, `three_layer_poc.mp4`); null bitstream decode passes with 0 errors.
8. **Classification**: **Installed and actively used**.

#### 2. OpenCV (`cv2` / `opencv-python`)
1. **Installed or Missing**: Installed.
2. **Exact Version**: `5.0.0.93` (`cv2.__version__ == '5.0.0'`).
3. **Installation Location**: Project-local inside `.venv\Lib\site-packages\cv2\`.
4. **Imported or Used**: Yes, heavily imported across 88+ files.
5. **Source Files**: `core/style_engine/analyzer.py`, `core/timeline/broll_engine.py`, `scripts/render_preview_creative_v3.py`, `scripts/create_editorial_broll_cards.py`, etc.
6. **Actual Feature Performed**:
   - Frame-by-frame video reading and writing.
   - Bilateral edge filtering for alpha matte refinement (`cv2.bilateralFilter`).
   - Connected component analysis and contour suppression.
   - 2x Supersampled Anti-Aliasing (SSAA) downsampling via `cv2.INTER_AREA`.
   - Editorial card typography, borders, and drop shadow generation.
   - Color grading, histogram calculation, and brightness extraction in Style Engine.
7. **Proof of Functionality**: Verified in `tests/test_broll_engine.py`, `tests/test_style_engine.py`, and all checkpoint rendering scripts.
8. **Classification**: **Installed and actively used**.

#### 3. PySceneDetect (`scenedetect`)
1. **Installed or Missing**: Installed.
2. **Exact Version**: `0.7.2`.
3. **Installation Location**: Project-local inside `.venv\Lib\site-packages\scenedetect\`.
4. **Imported or Used**: Yes, imported in `core/analyzer/scene_detector.py`.
5. **Source Files**: `core/analyzer/scene_detector.py`, `core/orchestrator/engine.py`, `core/timeline/refiner.py`.
6. **Actual Feature Performed**: Content-aware scene boundary detection (`ContentDetector`) on raw footage to prevent edit cuts from disrupting speech or natural visual cuts.
7. **Proof of Functionality**: Tested in `tests/test_refiner.py` and `tests/test_cli.py`.
8. **Classification**: **Installed and actively used**.

#### 4. OpenTimelineIO (`opentimelineio` & `otio-fcp-adapter`)
1. **Installed or Missing**: Installed.
2. **Exact Version**: `opentimelineio==0.18.1`, `otio-fcp-adapter==1.0.0`.
3. **Installation Location**: Project-local inside `.venv\Lib\site-packages\opentimelineio\`.
4. **Imported or Used**: Used as an independent external validator in test suites. `core/exporters/fcp7_xml_builder.py` produces standard FCP7 XML via Python's native `xml.etree.ElementTree` for maximum speed and exact tag adherence.
5. **Source Files**: `tests/test_fcp7_xml_builder.py`, `tests/test_timeline_compatibility.py`.
6. **Actual Feature Performed**: Parses and validates the generated FCP7 XML sequence to prove schema compliance and cross-NLE compatibility.
7. **Proof of Functionality**: `test_fcp7_xml_builder.py` and `test_timeline_compatibility.py` pass 100%.
8. **Classification**: **Installed and actively used (Test Validation)**.

#### 5. Robust Video Matting (RVM) Model
1. **Installed or Missing**: Installed.
2. **Exact Version**: MobileNetV3 FP32 ONNX Release v1.0.0 (SHA-256 verified: `88d4531297118f595bf2fd60f6f566aec2e559393802d1f436c380f0cbbd2828`).
3. **Installation Location**: Project-local inside `assets/models/rvm_mobilenetv3_fp32.onnx` (14,975,696 bytes).
4. **Imported or Used**: Yes, loaded into ONNX Runtime in scripts.
5. **Source Files**: `scripts/benchmark_rvm_32frames.py`, `scripts/phase_4_4e_three_layer_poc.py`, `scripts/render_preview_creative_v3.py`.
6. **Actual Feature Performed**: Real-time recurrent background segmentation and high-definition alpha matte extraction for foreground subject holdouts.
7. **Proof of Functionality**: Processed 381 frames in 44s preview; benchmarked @ 114.96ms/frame with zero GPU VRAM usage.
8. **Classification**: **Installed and actively used**.

#### 6. Pillow (`PIL` / `Pillow`)
1. **Installed or Missing**: **Missing** (Not installed in `.venv`).
2. **Exact Version**: None.
3. **Installation Location**: N/A.
4. **Imported or Used**: No (0 files).
5. **Source Files**: None.
6. **Actual Feature Performed**: None. All image rasterization, vector geometry, antialiased downsampling, and alpha compositing are handled by OpenCV (`cv2`) and NumPy.
7. **Proof of Functionality**: N/A.
8. **Classification**: **Not needed for this workflow** (OpenCV + NumPy provide superior speed and C++ vectorized operations).

#### 7. PyAV (`av`)
1. **Installed or Missing**: Installed.
2. **Exact Version**: `17.1.0` (Pinned strictly `<18`).
3. **Installation Location**: Project-local inside `.venv\Lib\site-packages\av\`.
4. **Imported or Used**: Used directly by `faster-whisper` for demuxing container audio into memory.
5. **Source Files**: Dependency of `faster_whisper`.
6. **Actual Feature Performed**: Low-level C-binding multimedia decoding without spawning external child processes.
7. **Proof of Functionality**: Verified during transcription pipeline execution.
8. **Classification**: **Installed and actively used (Internal)**.

---

### C. AI & Media Processing

#### 1. faster-whisper
1. **Installed or Missing**: Installed.
2. **Exact Version**: `1.2.1`.
3. **Installation Location**: Project-local inside `.venv\Lib\site-packages\faster_whisper\`.
4. **Imported or Used**: Yes, imported in `core/analyzer/transcriber.py`.
5. **Source Files**: `core/analyzer/transcriber.py`.
6. **Actual Feature Performed**: Local automatic speech recognition (ASR) with word-level timestamps, silence detection, and confidence scoring using quantized `base` or `small` models.
7. **Proof of Functionality**: Tested in `tests/test_transcriber.py` and `tests/test_cli.py`.
8. **Classification**: **Installed and actively used**.

#### 2. CTranslate2
1. **Installed or Missing**: Installed.
2. **Exact Version**: `4.8.4`.
3. **Installation Location**: Project-local inside `.venv\Lib\site-packages\ctranslate2\`.
4. **Imported or Used**: Yes, acts as the accelerated C++ backend engine for `faster-whisper`.
5. **Source Files**: Loaded dynamically by `faster_whisper`.
6. **Actual Feature Performed**: Multi-threaded INT8 quantized transformer execution on CPU with AVX2 instruction acceleration.
7. **Proof of Functionality**: Transcribes full audio track in under 3 seconds.
8. **Classification**: **Installed and actively used (Internal)**.

#### 3. ONNX Runtime (`onnxruntime`)
1. **Installed or Missing**: Installed.
2. **Exact Version**: `1.31.1`.
3. **Installation Location**: Project-local inside `.venv\Lib\site-packages\onnxruntime\`.
4. **Imported or Used**: Yes, imported in matting and benchmark scripts (`import onnxruntime as ort`).
5. **Source Files**: `scripts/benchmark_rvm_32frames.py`, `scripts/render_preview_creative_v3.py`, etc.
6. **Actual Feature Performed**: Execution of the recurrent neural network model `rvm_mobilenetv3_fp32.onnx` with state tensor caching (`r1i`, `r2i`, `r3i`, `r4i`).
7. **Proof of Functionality**: 32-frame benchmark and full 44s preview rendering.
8. **Classification**: **Installed and actively used**.

#### 4. Pydantic (`pydantic` & `pydantic_core`)
1. **Installed or Missing**: Installed.
2. **Exact Version**: `2.14.1` (core `2.50.1`).
3. **Installation Location**: Project-local inside `.venv\Lib\site-packages\pydantic\`.
4. **Imported or Used**: Yes, used across 12 core architecture files.
5. **Source Files**: `core/analyzer/models.py`, `core/timeline/models.py`, `core/orchestrator/models.py`, `core/style_engine/models.py`, etc.
6. **Actual Feature Performed**: Strict data contract enforcement, type validation, schema serialization/deserialization, and edit plan manifest generation.
7. **Proof of Functionality**: Validated across all 152 test suite assertions.
8. **Classification**: **Installed and actively used**.

#### 5. NumPy (`numpy`)
1. **Installed or Missing**: Installed.
2. **Exact Version**: `2.5.4`.
3. **Installation Location**: Project-local inside `.venv\Lib\site-packages\numpy\`.
4. **Imported or Used**: Yes, imported in 88+ files across the repository.
5. **Source Files**: `core/style_engine/`, `core/timeline/motion.py`, `scripts/render_preview_creative_v3.py`, etc.
6. **Actual Feature Performed**: Array operations, alpha composite calculations, color space transformations, smoothstep motion evaluation, and matrix slicing.
7. **Proof of Functionality**: Core math engine of the entire studio.
8. **Classification**: **Installed and actively used**.

---

## 3. Analysis of Missing Capabilities & Proposed Ecosystem Enhancements

| Capability / Library | Intended Purpose & Value | License / Cost | Compatibility | Hardware Footprint & Recommendation |
| :--- | :--- | :--- | :--- | :--- |
| **GSAP (GreenSock)** | Complex multi-stage easing, choreographed timeline sequencing, and deterministic tweening for web overlays. | Standard Web license (Free for most commercial use; Business Green for commercial club features). | Seamless with React / Remotion in `web_studio/`. | Minimal CPU footprint. Not strictly needed today because Remotion's native `spring()` and `interpolate()` handle vertical motion cards cleanly. |
| **HyperFrames (HeyGen)** | Agent-native, vanilla HTML/CSS/JS programmatic video engine with zero React dependency overhead. | Open Source (**Apache 2.0**, 100% Free). | Runs via headless Chrome and FFmpeg on Windows 11. | Consumes similar CPU/RAM to Remotion. Excellent candidate for future micro-renderers or AI-generated HTML card layouts, but currently redundant with installed Remotion 4. |
| **Three.js / WebGL** | True optical glass refraction, 3D normal-map light bending, chromatic aberration shaders, and real-time physical simulation. | Open Source (**MIT**, 100% Free). | Runs inside Remotion via `<ThreeCanvas>` or WebGL canvas contexts in headless Chrome. | May stress CPU software rasterization on headless Chrome if GPU hardware acceleration is disabled. Direct 2D compositing or SVG displacement maps are lighter on this PC. |
| **Pillow (PIL)** | Python Imaging Library for standard crop, paste, and metadata extraction. | Historical PIL License / Open Source. | Fully compatible with Python 3.12. | **Not needed**. OpenCV (`cv2`) and NumPy already perform all image manipulation tasks with higher throughput and C++ hardware acceleration. |

---

## 4. Audit Conclusions & Guardrail Compliance

1. **Zero Extraneous Tools**: The project is tightly scoped. There are zero broken, corrupted, or incompatible packages in `.venv` or `web_studio/`.
2. **PyAV Version Stability**: PyAV `17.1.0` is correctly pinned and stable.
3. **Decoupled Architecture**: Python handles heavy video analysis, neural matting, and final encoding; Node/Remotion handles programmatic kinetic graphics.
4. **Read-Only Verification**: No packages were installed, uninstalled, or updated during this audit.
