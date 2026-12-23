"""
tests/test_speech_transcription.py — Speech Transcription Test Suite

Verifies:
1. Successful CPU transcription (INT8 quantized Faster-Whisper).
2. Segment and word-level timestamp accuracy, ordering, and validation.
3. Automatic language detection and explicit language selection.
4. Video input automatic audio extraction and temporary file cleanup.
5. In-memory model caching without repeated initialization overhead.
6. Error handling for non-existent, corrupt, empty, and audio-less media.
"""

import os
import pathlib
import subprocess
import unittest

from core.analyzer.audio_extractor import NoAudioStreamError
from core.analyzer.models import (
    MediaMetadata,
    SegmentInfo,
    TranscriptionResult,
    TranscriptionSettings,
    WordInfo,
)
from core.analyzer.probing import CorruptMediaError, MediaNotFoundError
from core.analyzer.transcriber import (
    EmptyAudioError,
    Transcriber,
    TranscriberModelError,
    transcribe,
)


class TestSpeechTranscription(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_dir = pathlib.Path("jobs/test_phase3_2").resolve()
        cls.test_dir.mkdir(parents=True, exist_ok=True)

        cls.speech_wav = cls.test_dir / "speech_sample.wav"
        cls.video_with_speech = cls.test_dir / "video_with_speech.mp4"
        cls.no_audio_video = pathlib.Path("jobs/test_phase3_1/synthetic_no_audio.mp4").resolve()
        cls.empty_wav = cls.test_dir / "empty_audio.wav"
        cls.corrupt_media = cls.test_dir / "corrupted.wav"

        # Generate empty WAV (0 bytes)
        cls.empty_wav.write_bytes(b"")

        # Generate corrupt media (plain text)
        cls.corrupt_media.write_bytes(b"NOT A REAL RIFF WAVE AUDIO FILE\n")

        # Reusable transcriber instance
        cls.transcriber = Transcriber(TranscriptionSettings(model_size="base", device="cpu", compute_type="int8"))

    def test_01_successful_speech_transcription_from_wav(self):
        """Transcribe speech WAV and verify text, segments, and word cues."""
        settings = TranscriptionSettings(model_size="base", word_timestamps=True)
        res = self.transcriber.transcribe(self.speech_wav, settings=settings)

        self.assertIsInstance(res, TranscriptionResult)
        self.assertIn("intelligence", res.text.lower())
        self.assertGreater(len(res.segments), 0)
        self.assertGreater(res.word_count, 0)
        self.assertEqual(res.language, "en")
        self.assertIsNotNone(res.language_probability)
        self.assertGreater(res.duration_seconds, 0.0)
        self.assertGreater(res.execution_time_seconds, 0.0)

    def test_02_segment_and_word_timestamp_integrity(self):
        """Verify that segments and words have finite, non-negative, ordered timestamps."""
        res = self.transcriber.transcribe(self.speech_wav)

        for seg in res.segments:
            self.assertIsInstance(seg, SegmentInfo)
            self.assertGreaterEqual(seg.start, 0.0)
            self.assertLessEqual(seg.start, seg.end)
            self.assertTrue(len(seg.text) > 0)

            for w in seg.words:
                self.assertIsInstance(w, WordInfo)
                self.assertGreaterEqual(w.start, 0.0)
                self.assertLessEqual(w.start, w.end)
                self.assertTrue(len(w.word) > 0)
                if w.probability is not None:
                    self.assertGreaterEqual(w.probability, 0.0)
                    self.assertLessEqual(w.probability, 1.0)

    def test_03_transcribe_video_with_audio_and_cleanup(self):
        """Transcribe a video container, verifying auto-extraction and temporary file cleanup."""
        settings = TranscriptionSettings(model_size="base", keep_extracted_audio=False)
        res = self.transcriber.transcribe(self.video_with_speech, settings=settings)

        self.assertIsInstance(res, TranscriptionResult)
        self.assertIn("studio", res.text.lower())
        self.assertIsNone(res.audio_path)  # Audio was temporary and cleaned up

        # Verify no temporary transcription WAV remains in the default proxies directory
        temp_files = list(pathlib.Path("media/proxies").glob("*transcription*.wav"))
        self.assertEqual(temp_files, [], f"Lingering temporary WAV files found: {temp_files}")

    def test_04_transcribe_video_keep_extracted_audio(self):
        """Verify keep_extracted_audio=True retains the extracted WAV file on disk."""
        settings = TranscriptionSettings(model_size="base", keep_extracted_audio=True)
        res = self.transcriber.transcribe(self.video_with_speech, settings=settings, job_dir=self.test_dir)

        self.assertIsNotNone(res.audio_path)
        self.assertTrue(res.audio_path.exists())
        self.assertEqual(res.audio_path.suffix.lower(), ".wav")

        # Clean up test artifact
        try:
            res.audio_path.unlink()
        except OSError:
            pass

    def test_05_explicit_language_selection(self):
        """Verify explicit language enforcement."""
        settings = TranscriptionSettings(model_size="base", language="en")
        res = self.transcriber.transcribe(self.speech_wav, settings=settings)
        self.assertEqual(res.language, "en")

    def test_06_model_reuse_no_repeated_init(self):
        """Verify subsequent calls reuse the loaded WhisperModel instance with 0.0 init time."""
        settings = TranscriptionSettings(model_size="base")

        # First call ensures model is in memory
        _ = self.transcriber.transcribe(self.speech_wav, settings=settings)

        # Second call must reuse cached model
        res2 = self.transcriber.transcribe(self.speech_wav, settings=settings)
        self.assertEqual(res2.model_init_time_seconds, 0.0)

    def test_07_audio_less_video_raises_no_audio_stream_error(self):
        """Transcribing video without audio streams must raise NoAudioStreamError."""
        with self.assertRaises(NoAudioStreamError):
            self.transcriber.transcribe(self.no_audio_video)

    def test_08_empty_audio_raises_empty_audio_error(self):
        """Transcribing empty audio must raise EmptyAudioError."""
        with self.assertRaises(EmptyAudioError):
            self.transcriber.transcribe(self.empty_wav)

    def test_09_corrupt_file_raises_corrupt_media_error(self):
        """Transcribing a corrupted container must raise CorruptMediaError."""
        with self.assertRaises(CorruptMediaError):
            self.transcriber.transcribe(self.corrupt_media)

    def test_10_non_existent_file_raises_media_not_found(self):
        """Transcribing a missing file path must raise MediaNotFoundError."""
        ghost = self.test_dir / "does_not_exist.wav"
        with self.assertRaises(MediaNotFoundError):
            self.transcriber.transcribe(ghost)


if __name__ == "__main__":
    unittest.main()
