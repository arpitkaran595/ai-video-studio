"""
tests/test_media_probing_and_proxy.py — Media Probing & Proxy Generation Test Suite

Covers:
1. FFprobe metadata extraction on portrait, landscape, and video-only containers.
2. Pydantic model validation and computed properties (is_portrait, has_audio, etc.).
3. Pure math aspect ratio scaling with even dimension guarantees.
4. H.264 CPU proxy generation for 540p and 720p targets.
5. Audio-less video proxy generation without audio muxing errors.
6. Safe proxy caching and overwrite policies.
7. 16 kHz mono WAV audio extraction for Faster-Whisper.
8. Error handling for non-existent, corrupt, and audio-less media.
"""

import os
import pathlib
import subprocess
import unittest

from core.analyzer.audio_extractor import (
    AudioExtractionError,
    NoAudioStreamError,
    extract_audio_for_transcription,
)
from core.analyzer.models import (
    AudioExtractionResult,
    MediaMetadata,
    ProxyResult,
    ProxySettings,
)
from core.analyzer.probing import (
    CorruptMediaError,
    MediaNotFoundError,
    get_ffprobe_executable,
    parse_rational_rate,
    probe_media,
)
from core.analyzer.proxy_generator import (
    ProxyGenerationError,
    calculate_proxy_dimensions,
    generate_proxy,
    get_ffmpeg_executable,
)


class TestMediaProbingAndProxy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_dir = pathlib.Path("jobs/test_phase3_1").resolve()
        cls.test_dir.mkdir(parents=True, exist_ok=True)
        cls.proxies_dir = cls.test_dir / "proxies"
        cls.proxies_dir.mkdir(parents=True, exist_ok=True)
        cls.audio_dir = cls.test_dir / "audio"
        cls.audio_dir.mkdir(parents=True, exist_ok=True)

        cls.ffmpeg_bin = get_ffmpeg_executable()
        cls.ffprobe_bin = get_ffprobe_executable()

        # 1. Synthetic Portrait Video with Audio (1080x1920, 30fps, 2.0s, stereo audio)
        cls.portrait_file = cls.test_dir / "synthetic_portrait.mp4"
        if not cls.portrait_file.exists():
            subprocess.run(
                [
                    cls.ffmpeg_bin,
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc=duration=2:size=1080x1920:rate=30",
                    "-f",
                    "lavfi",
                    "-i",
                    "sine=frequency=440:sample_rate=48000:duration=2",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "128k",
                    "-ac",
                    "2",
                    str(cls.portrait_file),
                ],
                check=True,
                capture_output=True,
            )

        # 2. Synthetic Landscape Video with Audio (1920x1080, 25fps, 2.0s, mono audio)
        cls.landscape_file = cls.test_dir / "synthetic_landscape.mp4"
        if not cls.landscape_file.exists():
            subprocess.run(
                [
                    cls.ffmpeg_bin,
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc=duration=2:size=1920x1080:rate=25",
                    "-f",
                    "lavfi",
                    "-i",
                    "sine=frequency=880:sample_rate=44100:duration=2",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-b:a",
                    "96k",
                    "-ac",
                    "1",
                    str(cls.landscape_file),
                ],
                check=True,
                capture_output=True,
            )

        # 3. Synthetic Video with No Audio (1280x720, 30fps, 1.5s)
        cls.no_audio_file = cls.test_dir / "synthetic_no_audio.mp4"
        if not cls.no_audio_file.exists():
            subprocess.run(
                [
                    cls.ffmpeg_bin,
                    "-y",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc=duration=1.5:size=1280x720:rate=30",
                    "-an",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    str(cls.no_audio_file),
                ],
                check=True,
                capture_output=True,
            )

        # 4. Corrupt File (text bytes)
        cls.corrupt_file = cls.test_dir / "corrupted_media.mp4"
        cls.corrupt_file.write_bytes(b"This is completely invalid non-media content.\n")

    def test_01_parse_rational_rate(self):
        """Test rational frame rate parsing for various inputs."""
        self.assertEqual(parse_rational_rate("30/1"), 30.0)
        self.assertAlmostEqual(parse_rational_rate("30000/1001"), 29.97002997, places=4)
        self.assertEqual(parse_rational_rate("25/1"), 25.0)
        self.assertIsNone(parse_rational_rate("0/0"))
        self.assertIsNone(parse_rational_rate("0"))
        self.assertIsNone(parse_rational_rate("N/A"))
        self.assertIsNone(parse_rational_rate(""))
        self.assertIsNone(parse_rational_rate(None))

    def test_02_probe_portrait_with_audio(self):
        """Probe portrait video and verify video and audio stream attributes."""
        meta = probe_media(self.portrait_file)
        self.assertIsInstance(meta, MediaMetadata)
        self.assertEqual(meta.file_name, "synthetic_portrait.mp4")
        self.assertTrue(meta.has_video)
        self.assertTrue(meta.has_audio)
        self.assertTrue(meta.is_portrait)
        self.assertFalse(meta.is_landscape)

        # Video stream checks
        self.assertEqual(len(meta.video_streams), 1)
        video = meta.video_streams[0]
        self.assertEqual(video.width, 1080)
        self.assertEqual(video.height, 1920)
        self.assertEqual(video.fps, 30.0)
        self.assertEqual(video.codec_name, "h264")
        self.assertEqual(video.pixel_format, "yuv420p")
        self.assertTrue(video.is_portrait)

        # Audio stream checks
        self.assertEqual(len(meta.audio_streams), 1)
        audio = meta.audio_streams[0]
        self.assertEqual(audio.codec_name, "aac")
        self.assertEqual(audio.sample_rate, 48000)
        self.assertEqual(audio.channels, 2)

        # Duration within 0.1s tolerance
        self.assertIsNotNone(meta.duration_seconds)
        self.assertAlmostEqual(meta.duration_seconds, 2.0, delta=0.15)

    def test_03_probe_landscape_with_audio(self):
        """Probe landscape video and verify 16:9 dimensions and mono audio."""
        meta = probe_media(self.landscape_file)
        self.assertTrue(meta.has_video)
        self.assertTrue(meta.has_audio)
        self.assertTrue(meta.is_landscape)
        self.assertFalse(meta.is_portrait)

        video = meta.primary_video
        self.assertIsNotNone(video)
        self.assertEqual(video.width, 1920)
        self.assertEqual(video.height, 1080)
        self.assertEqual(video.fps, 25.0)

        audio = meta.primary_audio
        self.assertIsNotNone(audio)
        self.assertEqual(audio.sample_rate, 44100)
        self.assertEqual(audio.channels, 1)

    def test_04_probe_video_no_audio(self):
        """Probe audio-less video and verify has_audio is False with empty streams."""
        meta = probe_media(self.no_audio_file)
        self.assertTrue(meta.has_video)
        self.assertFalse(meta.has_audio)
        self.assertEqual(len(meta.audio_streams), 0)
        self.assertIsNone(meta.primary_audio)
        self.assertEqual(meta.primary_video.width, 1280)
        self.assertEqual(meta.primary_video.height, 720)

    def test_05_probe_non_existent_file(self):
        """Ensure probing a non-existent file raises MediaNotFoundError."""
        ghost_path = self.test_dir / "does_not_exist_file.mp4"
        with self.assertRaises(MediaNotFoundError):
            probe_media(ghost_path)

    def test_06_probe_corrupt_file(self):
        """Ensure probing an invalid/corrupt container raises CorruptMediaError."""
        with self.assertRaises(CorruptMediaError):
            probe_media(self.corrupt_file)

    def test_07_dimension_calculation_pure_math(self):
        """Verify proportional scaling and even dimension guarantees."""
        # Portrait (1080x1920) scaling
        w, h = calculate_proxy_dimensions(1080, 1920, target_short_edge=540)
        self.assertEqual((w, h), (540, 960))
        self.assertEqual(w % 2, 0)
        self.assertEqual(h % 2, 0)

        w, h = calculate_proxy_dimensions(1080, 1920, target_short_edge=720)
        self.assertEqual((w, h), (720, 1280))

        # Landscape (1920x1080) scaling
        w, h = calculate_proxy_dimensions(1920, 1080, target_short_edge=540)
        self.assertEqual((w, h), (960, 540))

        w, h = calculate_proxy_dimensions(1920, 1080, target_short_edge=720)
        self.assertEqual((w, h), (1280, 720))

        # Square (1080x1080)
        w, h = calculate_proxy_dimensions(1080, 1080, target_short_edge=540)
        self.assertEqual((w, h), (540, 540))

        # Odd dimensions (1920x1079) -> rounded to even numbers
        w, h = calculate_proxy_dimensions(1920, 1079, target_short_edge=540)
        self.assertEqual(w % 2, 0)
        self.assertEqual(h % 2, 0)

        # Invalid source dimensions
        with self.assertRaises(ValueError):
            calculate_proxy_dimensions(0, 1080)
        with self.assertRaises(ValueError):
            calculate_proxy_dimensions(1920, -100)

    def test_08_generate_proxy_portrait_540p(self):
        """Generate a 540p proxy for portrait video and verify dimensions, timing, and streams."""
        settings = ProxySettings(target_short_edge=540, overwrite=True)
        result = generate_proxy(
            source_path=self.portrait_file,
            output_dir=self.proxies_dir,
            settings=settings,
        )
        self.assertIsInstance(result, ProxyResult)
        self.assertEqual(result.target_width, 540)
        self.assertEqual(result.target_height, 960)
        self.assertTrue(result.proxy_path.exists())
        self.assertFalse(result.reused_existing)
        self.assertTrue(result.has_audio)
        self.assertGreater(result.file_size_bytes, 0)

        # Probe the generated proxy
        meta = probe_media(result.proxy_path)
        self.assertEqual(meta.primary_video.width, 540)
        self.assertEqual(meta.primary_video.height, 960)
        self.assertEqual(meta.primary_video.codec_name, "h264")
        self.assertTrue(meta.has_audio)
        self.assertAlmostEqual(meta.duration_seconds, 2.0, delta=0.15)

        # Bitstream decode check
        decode_check = subprocess.run(
            [self.ffmpeg_bin, "-v", "error", "-i", str(result.proxy_path), "-f", "null", "-"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(decode_check.returncode, 0, f"Decode error: {decode_check.stderr}")

    def test_09_generate_proxy_landscape_720p(self):
        """Generate a 720p proxy for landscape video and verify 1280x720 output."""
        settings = ProxySettings(target_short_edge=720, overwrite=True)
        result = generate_proxy(
            source_path=self.landscape_file,
            output_dir=self.proxies_dir,
            settings=settings,
        )
        self.assertEqual(result.target_width, 1280)
        self.assertEqual(result.target_height, 720)
        self.assertTrue(result.proxy_path.exists())

        meta = probe_media(result.proxy_path)
        self.assertEqual(meta.primary_video.width, 1280)
        self.assertEqual(meta.primary_video.height, 720)

    def test_10_generate_proxy_video_no_audio(self):
        """Generate a proxy from audio-less footage without muxing errors."""
        settings = ProxySettings(target_short_edge=540, overwrite=True)
        result = generate_proxy(
            source_path=self.no_audio_file,
            output_dir=self.proxies_dir,
            settings=settings,
        )
        self.assertFalse(result.has_audio)
        meta = probe_media(result.proxy_path)
        self.assertFalse(meta.has_audio)
        self.assertEqual(len(meta.audio_streams), 0)

    def test_11_proxy_caching_and_overwrite_policy(self):
        """Verify that overwrite=False reuses existing proxy and overwrite=True forces re-render."""
        settings_cache = ProxySettings(target_short_edge=540, overwrite=False)
        result_cached = generate_proxy(
            source_path=self.portrait_file,
            output_dir=self.proxies_dir,
            settings=settings_cache,
        )
        self.assertTrue(result_cached.reused_existing)
        self.assertEqual(result_cached.command, [])

        # Now force overwrite
        settings_overwrite = ProxySettings(target_short_edge=540, overwrite=True)
        result_rendered = generate_proxy(
            source_path=self.portrait_file,
            output_dir=self.proxies_dir,
            settings=settings_overwrite,
        )
        self.assertFalse(result_rendered.reused_existing)
        self.assertGreater(len(result_rendered.command), 0)

    def test_12_extract_audio_for_transcription_16k_mono(self):
        """Extract 16kHz mono WAV from video and verify audio specs."""
        result = extract_audio_for_transcription(
            source_path=self.portrait_file,
            output_dir=self.audio_dir,
            overwrite=True,
        )
        self.assertIsInstance(result, AudioExtractionResult)
        self.assertEqual(result.sample_rate_hz, 16000)
        self.assertEqual(result.channels, 1)
        self.assertEqual(result.codec, "pcm_s16le")
        self.assertTrue(result.output_path.exists())
        self.assertFalse(result.reused_existing)

        # Validate with FFprobe
        meta = probe_media(result.output_path)
        self.assertTrue(meta.has_audio)
        self.assertEqual(len(meta.audio_streams), 1)
        audio = meta.audio_streams[0]
        self.assertEqual(audio.sample_rate, 16000)
        self.assertEqual(audio.channels, 1)
        self.assertEqual(audio.codec_name, "pcm_s16le")
        self.assertAlmostEqual(meta.duration_seconds, 2.0, delta=0.15)

    def test_13_extract_audio_from_audio_less_video_raises_error(self):
        """Attempting to extract audio from video without audio streams raises NoAudioStreamError."""
        with self.assertRaises(NoAudioStreamError):
            extract_audio_for_transcription(
                source_path=self.no_audio_file,
                output_dir=self.audio_dir,
                overwrite=True,
            )

    def test_14_audio_extraction_caching_policy(self):
        """Verify audio extraction reuses existing file when overwrite=False."""
        result_cached = extract_audio_for_transcription(
            source_path=self.portrait_file,
            output_dir=self.audio_dir,
            overwrite=False,
        )
        self.assertTrue(result_cached.reused_existing)
        self.assertEqual(result_cached.command, [])


if __name__ == "__main__":
    unittest.main()
