"""
Unit & Integration Tests for Procedural Sound Design Engine
AI Video Studio — Phase 5.1
"""

import json
from pathlib import Path
import unittest

from core.analyzer.probing import probe_media
from core.timeline.audio_designer import (
    AudioDesigner,
    SFXEvent,
    SFXEventType,
    SelectedSFXTrack,
    SoundDesignPlan,
    SoundDesignProfile,
)
from core.timeline.models import (
    AudioTrackPlan,
    CaptionCue,
    ClipPlan,
    EditPlan,
    MediaReference,
    OverlayPlan,
    Resolution,
    TimelineSettings,
    WordCue,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TestAudioDesigner(unittest.TestCase):
    """Test suite for AudioDesigner, profile loading, and restraint logic."""

    def setUp(self):
        self.designer = AudioDesigner()
        self.settings = TimelineSettings(
            target_resolution=Resolution(width=1080, height=1920),
            fps=30.0,
            sample_rate_hz=48000
        )
        self.dummy_media = MediaReference(
            media_id="media_test",
            file_path=Path("media/test_inputs/test.mp4"),
            file_name="test.mp4",
            duration_seconds=30.0,
            has_video=True,
            has_audio=True
        )

    def _create_sample_plan(self) -> EditPlan:
        """Helper to create a 15-second sample EditPlan with clips and captions."""
        clips = [
            ClipPlan(
                id="clip_01",
                media_id="media_test",
                source_in=0.0,
                source_out=5.0,
                timeline_start=0.0,
                duration=5.0,
                track="V1"
            ),
            ClipPlan(
                id="clip_02",
                media_id="media_test",
                source_in=5.0,
                source_out=10.0,
                timeline_start=5.0,
                duration=5.0,
                track="V1"
            ),
            ClipPlan(
                id="clip_03",
                media_id="media_test",
                source_in=10.0,
                source_out=15.0,
                timeline_start=10.0,
                duration=5.0,
                track="V1"
            ),
        ]
        captions = [
            CaptionCue(
                id="cap_01",
                timeline_start=1.2,
                timeline_end=3.0,
                text="This is a TOTAL game changer.",
                words=[
                    WordCue(word="This", start=1.2, end=1.4),
                    WordCue(word="is", start=1.4, end=1.6),
                    WordCue(word="a", start=1.6, end=1.8),
                    WordCue(word="TOTAL", start=1.8, end=2.3),
                    WordCue(word="game", start=2.3, end=2.6),
                    WordCue(word="changer.", start=2.6, end=3.0),
                ]
            ),
            CaptionCue(
                id="cap_02",
                timeline_start=6.5,
                timeline_end=8.5,
                text="Honestly that's RIDICULOUS right now.",
                words=[
                    WordCue(word="Honestly", start=6.5, end=7.0),
                    WordCue(word="that's", start=7.0, end=7.3),
                    WordCue(word="RIDICULOUS", start=7.3, end=8.0),
                    WordCue(word="right", start=8.0, end=8.2),
                    WordCue(word="now.", start=8.2, end=8.5),
                ]
            )
        ]
        return EditPlan(
            plan_id="plan_sample_test",
            settings=self.settings,
            media_references={"media_test": self.dummy_media},
            clips=clips,
            audio_tracks=[],
            captions=captions
        )

    def test_sfx_manifest_and_library_files(self):
        """Verifies that all procedural SFX assets exist and are cataloged."""
        manifest_path = PROJECT_ROOT / "assets" / "audio" / "sfx" / "sfx_manifest.json"
        self.assertTrue(manifest_path.exists(), "sfx_manifest.json must exist")

        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)

        self.assertIn("assets", manifest)
        self.assertGreaterEqual(manifest["total_assets"], 10)

        for filename, info in manifest["assets"].items():
            sfx_file = PROJECT_ROOT / "assets" / "audio" / "sfx" / filename
            self.assertTrue(sfx_file.exists(), f"SFX file {filename} must physically exist")
            self.assertEqual(info["sample_rate_hz"], 48000)
            self.assertEqual(info["channels"], 2)
            self.assertGreater(info["duration_seconds"], 0.0)
            self.assertTrue(info["commercial_use_permitted"])

    def test_load_profile_premium(self):
        """Loads and validates the premium high-retention preset."""
        profile = self.designer.load_profile("podcast_high_retention_sfx")
        self.assertEqual(profile.preset_id, "podcast_high_retention_sfx")
        self.assertEqual(profile.mode, "premium")
        self.assertEqual(profile.master_lufs, -14.0)
        self.assertEqual(profile.true_peak_dbtp, -1.0)
        self.assertEqual(profile.lead_time_seconds, 0.033)
        self.assertIn("transition", profile.sfx_mapping)
        self.assertIn("keyword_emphasis", profile.sfx_mapping)
        self.assertIn("graphic_reveal", profile.sfx_mapping)
        self.assertEqual(profile.music_profile["formant_carve_hz"], 1800)

    def test_load_profile_testimonial(self):
        """Loads and validates the clean testimonial preset."""
        profile = self.designer.load_profile("clean_testimonial_audio")
        self.assertEqual(profile.preset_id, "clean_testimonial_audio")
        self.assertEqual(profile.mode, "testimonial")
        self.assertEqual(profile.master_lufs, -16.0)
        self.assertLessEqual(profile.target_density_per_sec, 0.2)
        self.assertGreaterEqual(profile.min_spacing_same_type_seconds, 2.5)

    def test_load_profile_not_found(self):
        """Raises FileNotFoundError for invalid profile names."""
        with self.assertRaises(FileNotFoundError):
            self.designer.load_profile("non_existent_preset_xyz")

    def test_analyze_events_cuts_keywords_visuals(self):
        """Tests that dialogue, cuts, and visual cards are accurately converted to events."""
        plan = self._create_sample_plan()
        visual_events = [
            {
                "id": "event_card_01",
                "title": "Mexican Fire Opal",
                "t_in": 3.5,
                "t_out": 5.8
            }
        ]

        events = self.designer.analyze_events(plan, visual_events=visual_events)

        # Cuts @ 5.0 and 10.0
        cut_events = [e for e in events if e.event_type in (SFXEventType.TRANSITION, SFXEventType.WHOOSH_TRANSITION) and "cut" in e.event_id]
        self.assertEqual(len(cut_events), 2)
        self.assertEqual(cut_events[0].target_time_seconds, 5.0)
        self.assertEqual(cut_events[1].target_time_seconds, 10.0)

        # Keywords "TOTAL" @ 1.8 and "RIDICULOUS" @ 7.3
        kw_events = [e for e in events if e.event_type == SFXEventType.KEYWORD_EMPHASIS]
        self.assertGreaterEqual(len(kw_events), 2)
        self.assertEqual(kw_events[0].target_time_seconds, 1.8)

        # Graphic reveal @ 3.5s + shimmer @ 4.0s + exit @ 5.8s
        rev_events = [e for e in events if e.event_type in (SFXEventType.GRAPHIC_REVEAL, SFXEventType.CARD_ENTRANCE)]
        self.assertEqual(len(rev_events), 1)
        self.assertEqual(rev_events[0].target_time_seconds, 3.5)

        shimmer_events = [e for e in events if e.event_type in (SFXEventType.ACCENT_SHIMMER, SFXEventType.LIGHT_SWEEP_SHIMMER)]
        self.assertEqual(len(shimmer_events), 1)
        self.assertEqual(shimmer_events[0].target_time_seconds, 4.15)

    def test_apply_creative_restraint_spacing_and_silence(self):
        """Tests that closely packed events are pruned to allow acoustic breathing."""
        profile = self.designer.load_profile("podcast_high_retention_sfx")

        # Two events with same type spaced 0.3s apart (min spacing is 1.0s)
        events = [
            SFXEvent(
                event_id="trans_1",
                event_type=SFXEventType.TRANSITION,
                target_time_seconds=2.0,
                trigger_reason="Transition 1",
                priority=2
            ),
            SFXEvent(
                event_id="trans_2",
                event_type=SFXEventType.TRANSITION,
                target_time_seconds=2.3,  # Too close
                trigger_reason="Transition 2",
                priority=2
            ),
            SFXEvent(
                event_id="trans_3",
                event_type=SFXEventType.TRANSITION,
                target_time_seconds=3.8,  # Sufficient spacing
                trigger_reason="Transition 3",
                priority=2
            )
        ]

        retained, warnings = self.designer.apply_creative_restraint(events, profile, total_duration=10.0)
        self.assertEqual(len(retained), 2)
        self.assertEqual(retained[0].event_id, "trans_1")
        self.assertEqual(retained[1].event_id, "trans_3")
        self.assertTrue(any("Violates" in w for w in warnings))

    def test_testimonial_mode_filters_pops_and_clicks(self):
        """Verifies that clean testimonial mode strictly suppresses gaming/pop elements."""
        profile = self.designer.load_profile("clean_testimonial_audio")

        events = [
            SFXEvent(
                event_id="kw_1",
                event_type=SFXEventType.KEYWORD_EMPHASIS,
                target_time_seconds=2.0,
                trigger_reason="Keyword emphasis",
                priority=3
            ),
            SFXEvent(
                event_id="click_1",
                event_type=SFXEventType.UI_INTERACTION,
                target_time_seconds=3.0,
                trigger_reason="Click",
                priority=3
            ),
            SFXEvent(
                event_id="rev_1",
                event_type=SFXEventType.GRAPHIC_REVEAL,
                target_time_seconds=5.0,
                trigger_reason="Gentle lower-third",
                priority=1
            )
        ]

        retained, _ = self.designer.apply_creative_restraint(events, profile, total_duration=10.0)
        # Should only retain the gentle graphic reveal
        self.assertEqual(len(retained), 1)
        self.assertEqual(retained[0].event_type, SFXEventType.GRAPHIC_REVEAL)

    def test_synthesize_sound_design_timeline(self):
        """Verifies end-to-end timeline generation into AudioTrackPlan instances."""
        plan = self._create_sample_plan()
        profile = self.designer.load_profile("podcast_high_retention_sfx")
        visual_events = [
            {"id": "ev1", "title": "Fire Opal", "t_in": 3.0, "t_out": 5.0}
        ]

        sound_plan = self.designer.synthesize_sound_design_timeline(plan, profile, visual_events=visual_events)

        self.assertIsInstance(sound_plan, SoundDesignPlan)
        self.assertEqual(sound_plan.profile_id, "podcast_high_retention_sfx")
        self.assertEqual(sound_plan.mode, "premium")
        self.assertGreater(sound_plan.events_detected, 0)
        self.assertGreater(sound_plan.events_retained, 0)
        self.assertLessEqual(sound_plan.sfx_density_per_sec, profile.max_density_per_sec)

        # Check tracks
        self.assertEqual(len(sound_plan.tracks), len(sound_plan.selected_sfx))
        for track in sound_plan.tracks:
            self.assertEqual(track.track, "A2")
            self.assertGreater(track.duration, 0.0)
            self.assertGreaterEqual(track.timeline_start, 0.0)
            self.assertEqual(round(track.source_out - track.source_in, 4), track.duration)

        # Verify lead time (0.033s)
        for sfx in sound_plan.selected_sfx:
            if sfx.event_type != SFXEventType.RISER:
                self.assertEqual(sfx.lead_time_seconds, 0.033)

    def test_build_ffmpeg_mix_command(self):
        """Verifies that the constructed FFmpeg command contains essential filters."""
        plan = self._create_sample_plan()
        profile = self.designer.load_profile("podcast_high_retention_sfx")
        sound_plan = self.designer.synthesize_sound_design_timeline(plan, profile)

        dialogue_path = PROJECT_ROOT / "jobs" / "test_phase3_1" / "audio" / "synthetic_speech_test.wav"
        bgm_path = PROJECT_ROOT / "assets" / "audio" / "Chill_Wave_Kevin_MacLeod.mp3"
        out_wav = PROJECT_ROOT / "scratch" / "test_mix_output.wav"

        cmd = self.designer.build_ffmpeg_mix_command(dialogue_path, sound_plan, bgm_path, out_wav, profile)

        cmd_str = " ".join(cmd)
        self.assertIn("alimiter=limit=-1.0dB", cmd_str)
        self.assertIn("loudnorm=I=-14.0", cmd_str)
        self.assertIn("equalizer=f=1800", cmd_str)
        self.assertIn("sidechaincompress=", cmd_str)
        self.assertIn("adelay=", cmd_str)
        self.assertIn("amix=", cmd_str)

    def test_render_mix_execution(self):
        """Executes actual FFmpeg audio mixing on a short test fixture and validates loudness."""
        dialogue_path = PROJECT_ROOT / "jobs" / "test_phase3_1" / "audio" / "synthetic_speech_test.wav"
        if not dialogue_path.exists():
            self.skipTest(f"Test fixture not found: {dialogue_path}")

        diag_meta = probe_media(dialogue_path)
        diag_dur = diag_meta.duration_seconds

        # Create clip plan matching the dialogue duration
        clip = ClipPlan(
            id="clip_01",
            media_id="media_test",
            source_in=0.0,
            source_out=diag_dur,
            timeline_start=0.0,
            duration=diag_dur,
            track="V1"
        )
        caption = CaptionCue(
            id="cap_01",
            timeline_start=1.0,
            timeline_end=2.5,
            text="Antigravity Artificial Intelligence TOTAL.",
            words=[
                WordCue(word="Antigravity", start=1.0, end=1.5),
                WordCue(word="Artificial", start=1.5, end=1.8),
                WordCue(word="Intelligence", start=1.8, end=2.2),
                WordCue(word="TOTAL.", start=2.2, end=2.5),
            ]
        )
        plan = EditPlan(
            plan_id="plan_render_test",
            settings=self.settings,
            media_references={"media_test": self.dummy_media},
            clips=[clip],
            audio_tracks=[],
            captions=[caption]
        )
        profile = self.designer.load_profile("podcast_high_retention_sfx")
        sound_plan = self.designer.synthesize_sound_design_timeline(plan, profile)

        out_wav = PROJECT_ROOT / "jobs" / "test_phase5_1" / "render_test_mix.wav"
        bgm_path = PROJECT_ROOT / "assets" / "audio" / "Chill_Wave_Kevin_MacLeod.mp3"

        result = self.designer.render_mix(dialogue_path, out_wav, sound_plan, bgm_path=bgm_path, profile=profile)

        self.assertTrue(out_wav.exists())
        self.assertGreater(result["file_size_bytes"], 0)
        self.assertAlmostEqual(result["duration_seconds"], diag_dur, delta=0.2)
        self.assertEqual(result["sample_rate_hz"], 48000)
        self.assertEqual(result["channels"], 2)
        self.assertIsNotNone(result["measured_integrated_lufs"])
        self.assertIsNotNone(result["measured_true_peak_dbtp"])
        # True peak should not exceed -1.0 dBTP (within 0.3 dB margin due to limiter inter-sample interpolation)
        self.assertLessEqual(result["measured_true_peak_dbtp"], -0.7)

    def test_expanded_sfx_library_categories(self):
        """Verifies Phase 5.1B expanded categories: WHOOSH, MOTION, TYPOGRAPHY, CINEMATIC."""
        manifest_path = PROJECT_ROOT / "assets" / "audio" / "sfx" / "sfx_manifest.json"
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)["assets"]

        required_categories = {
            "whoosh_airy_smooth.wav": "SFX_WHOOSH_AIRY",
            "whoosh_cinematic_slow.wav": "SFX_WHOOSH_CINEMATIC",
            "whoosh_deep_soft.wav": "SFX_WHOOSH_DEEP",
            "whoosh_reverse_swell.wav": "SFX_WHOOSH_REVERSE",
            "whoosh_transition_short.wav": "SFX_WHOOSH_SHORT",
            "whoosh_directional_swipe.wav": "SFX_WHOOSH_DIRECTIONAL",
            "motion_slide_slow.wav": "SFX_MOTION_SLIDE",
            "motion_sweep_soft.wav": "SFX_MOTION_SWEEP",
            "motion_light_sweep.wav": "SFX_MOTION_LIGHT_SWEEP",
            "motion_reverse_pull.wav": "SFX_MOTION_REVERSE_PULL",
            "motion_transition_swell.wav": "SFX_MOTION_SWELL",
            "typo_pop_soft.wav": "SFX_TYPO_POP_SOFT",
            "typo_pop_bubble.wav": "SFX_TYPO_POP_BUBBLE",
            "typo_pop_punchy.wav": "SFX_TYPO_POP_PUNCHY",
            "typo_click_text.wav": "SFX_TYPO_CLICK_TEXT",
            "typo_click_tactile.wav": "SFX_TYPO_CLICK_TACTILE",
            "typo_tick_reveal.wav": "SFX_TYPO_TICK_REVEAL",
            "cinematic_glass_shimmer.wav": "SFX_CINEMATIC_SHIMMER",
            "cinematic_crystal_chime.wav": "SFX_CINEMATIC_CHIME",
            "cinematic_impact_soft.wav": "SFX_CINEMATIC_IMPACT_SOFT",
            "cinematic_sub_impact_deep.wav": "SFX_CINEMATIC_SUB_IMPACT",
            "cinematic_riser_airy.wav": "SFX_CINEMATIC_RISER",
            "cinematic_sparkle_delicate.wav": "SFX_CINEMATIC_SPARKLE",
        }

        for filename, sfx_class in required_categories.items():
            self.assertIn(filename, manifest, f"Missing {filename} in sfx_manifest.json")
            self.assertEqual(manifest[filename]["sfx_class"], sfx_class)
            sfx_file = PROJECT_ROOT / "assets" / "audio" / "sfx" / filename
            self.assertTrue(sfx_file.exists(), f"Physical file missing: {filename}")

    def test_impact_spacing_restraint(self):
        """Verifies that heavy impacts occurring closer than 1.5s are pruned."""
        profile = self.designer.load_profile("podcast_high_retention_sfx")
        events = [
            SFXEvent(
                event_id="imp_01",
                event_type=SFXEventType.CARD_LANDING_IMPACT,
                target_time_seconds=2.0,
                trigger_reason="Card 1 impact",
                priority=1
            ),
            SFXEvent(
                event_id="imp_02",
                event_type=SFXEventType.CARD_LANDING_IMPACT,
                target_time_seconds=2.8,  # Only 0.8s later (violates 1.5s min impact spacing)
                trigger_reason="Card 2 impact",
                priority=2
            ),
        ]
        retained, warnings = self.designer.apply_creative_restraint(events, profile, total_duration=10.0)
        self.assertEqual(len(retained), 1)
        self.assertEqual(retained[0].event_id, "imp_01")
        self.assertTrue(any("impact spacing" in w for w in warnings))


if __name__ == "__main__":
    unittest.main()
