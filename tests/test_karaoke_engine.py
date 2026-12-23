"""
tests.test_karaoke_engine — Unit Tests for Kinetic Karaoke Caption Engine (Phase 5.2)

Verifies:
1. Bit-for-bit transcript invariance (zero rephrasing, additions, or omissions).
2. Word-level synchronization and continuous sub-interval timing without gaps.
3. 1-3 words per chunk with dedicated phrase preservation.
4. Detection and logging of short-duration speech conflicts (< 0.12s).
5. Safe zone compliance and face clearance (> 450px clearance below speaker face).
6. Dual-mode formatting (PREMIUM_HIGH_RETENTION vs CLEAN_TESTIMONIAL).
7. Valid ASS subtitle syntax and JSON timing manifest output.
"""

import json
from pathlib import Path
import unittest

from core.timeline.models import CaptionCue, WordCue
from core.timeline.karaoke_engine import (
    KaraokeChunk,
    KaraokeStyleConfig,
    KaraokeStyleMode,
    KaraokeTimelinePlan,
    KaraokeWord,
    build_karaoke_timeline_plan,
    export_karaoke_ass,
    export_karaoke_timing_json,
    hex_to_ass_color,
    validate_transcript_equality,
)


class TestKaraokeEngine(unittest.TestCase):
    def setUp(self):
        # Sample realistic captions matching edit plan dialogue
        self.words_1 = [
            WordCue(word="My", start=0.000, end=0.100),  # short word < 0.12s
            WordCue(word="friend", start=0.100, end=0.350),
            WordCue(word="Mia", start=0.350, end=0.600),
            WordCue(word="is", start=0.600, end=0.750),
            WordCue(word="super", start=0.750, end=1.100),
            WordCue(word="into", start=1.100, end=1.350),
            WordCue(word="crystals", start=1.350, end=1.900),
        ]
        self.cue_1 = CaptionCue(
            id="cue_001",
            timeline_start=0.000,
            timeline_end=1.900,
            text="My friend Mia is super into crystals",
            words=self.words_1,
        )

        self.words_2 = [
            WordCue(word="and", start=2.100, end=2.300),
            WordCue(word="she", start=2.300, end=2.500),
            WordCue(word="goes", start=2.500, end=2.800),
            WordCue(word="where", start=2.800, end=3.100),
            WordCue(word="fire", start=3.100, end=3.450),
            WordCue(word="opal?", start=3.450, end=3.900),
        ]
        self.cue_2 = CaptionCue(
            id="cue_002",
            timeline_start=2.100,
            timeline_end=3.900,
            text="and she goes where fire opal?",
            words=self.words_2,
        )

    def test_hex_to_ass_color(self):
        # Yellow #FFE600 -> &H0000E6FF&
        self.assertEqual(hex_to_ass_color("#FFE600"), "&H0000E6FF&")
        # White #FFFFFF -> &H00FFFFFF&
        self.assertEqual(hex_to_ass_color("#FFFFFF"), "&H00FFFFFF&")
        # Black #000000 -> &H00000000&
        self.assertEqual(hex_to_ass_color("#000000"), "&H00000000&")
        # Slate #94A3B8 -> R=94, G=A3, B=B8 -> &H00B8A394&
        self.assertEqual(hex_to_ass_color("#94A3B8"), "&H00B8A394&")

    def test_transcript_invariance_and_equality(self):
        plan = build_karaoke_timeline_plan(
            [self.cue_1, self.cue_2],
            plan_id="test_plan",
            mode=KaraokeStyleMode.PREMIUM_HIGH_RETENTION,
            dedicated_phrases=["fire opal"],
        )
        report = plan.validation_report

        self.assertTrue(report.word_count_matches)
        self.assertTrue(report.text_equality_matches)
        self.assertTrue(report.word_sequence_identical)
        self.assertTrue(report.timing_monotonic)
        self.assertEqual(report.total_source_words, len(self.words_1) + len(self.words_2))
        self.assertEqual(report.total_karaoke_words, len(self.words_1) + len(self.words_2))

    def test_short_duration_conflict_flagging(self):
        plan = build_karaoke_timeline_plan(
            [self.cue_1],
            plan_id="test_plan_short",
            mode=KaraokeStyleMode.PREMIUM_HIGH_RETENTION,
        )
        report = plan.validation_report

        # Word "My" was 0.100s, so it should be flagged
        flagged_words = [c.word for c in report.short_duration_conflicts]
        self.assertIn("My", flagged_words)
        self.assertEqual(report.short_duration_conflicts[0].duration, 0.100)
        # Verify true timestamp was NOT synthetically altered
        kw_my = plan.chunks[0].words[0]
        self.assertEqual(kw_my.start, 0.000)
        self.assertEqual(kw_my.end, 0.100)
        self.assertTrue(kw_my.is_short_duration)

    def test_chunking_bounds_and_phrase_isolation(self):
        plan = build_karaoke_timeline_plan(
            [self.cue_1, self.cue_2],
            dedicated_phrases=["fire opal"],
            max_words_per_cue=3,
        )

        for chunk in plan.chunks:
            self.assertTrue(1 <= len(chunk.words) <= 3)

        # "fire opal?" must be kept in its own dedicated chunk
        fire_opal_chunks = [c for c in plan.chunks if "fire opal" in c.text.lower()]
        self.assertEqual(len(fire_opal_chunks), 1)
        self.assertEqual(len(fire_opal_chunks[0].words), 2)
        self.assertEqual([w.clean_token for w in fire_opal_chunks[0].words], ["fire", "opal"])

    def test_sub_intervals_continuity_within_chunk(self):
        plan = build_karaoke_timeline_plan([self.cue_1])
        first_chunk = plan.chunks[0]

        self.assertTrue(len(first_chunk.sub_intervals) == len(first_chunk.words))
        # Intervals should connect seamlessly
        for idx in range(len(first_chunk.sub_intervals) - 1):
            curr_iv = first_chunk.sub_intervals[idx]
            next_iv = first_chunk.sub_intervals[idx + 1]
            self.assertEqual(curr_iv.interval_end, next_iv.interval_start)

        # Last interval should extend to chunk.timeline_end
        last_iv = first_chunk.sub_intervals[-1]
        self.assertEqual(last_iv.interval_end, first_chunk.timeline_end)

    def test_face_safe_zone_clearance(self):
        plan = build_karaoke_timeline_plan([self.cue_1])
        report = plan.validation_report
        self.assertTrue(report.face_safe_zone_verified)

    def test_clean_testimonial_mode(self):
        plan = build_karaoke_timeline_plan(
            [self.cue_1],
            mode=KaraokeStyleMode.CLEAN_TESTIMONIAL,
        )
        self.assertEqual(plan.mode, KaraokeStyleMode.CLEAN_TESTIMONIAL)
        self.assertFalse(plan.style.all_uppercase)
        self.assertTrue(plan.style.pill_background)
        self.assertEqual(plan.style.active_scale_multiplier, 1.00)
        self.assertEqual(plan.style.margin_v_px, 540)

        # Words should preserve original case
        first_word = plan.chunks[0].words[0]
        self.assertEqual(first_word.display_text, "My")

    def test_phase_5_2c_parameters_and_acronym_merging(self):
        # Verify font size 78pt, margin_v_px 540, scale 1.00x
        plan = build_karaoke_timeline_plan([self.cue_1])
        self.assertEqual(plan.style.font_size_pt, 78)
        self.assertEqual(plan.style.font_size_keyword_pt, 78)
        self.assertEqual(plan.style.margin_v_px, 540)
        self.assertEqual(plan.style.active_scale_multiplier, 1.00)
        self.assertEqual(plan.style.keyword_scale_multiplier, 1.00)

        # Test acronym merging ("p" + ".m." -> "P.M.") in cue_4
        cue_4 = CaptionCue(
            id="cue_4",
            timeline_start=9.500,
            timeline_end=12.200,
            text="Same takeout, same show, same night at 10 p .m.",
            words=[
                WordCue(word="Same", start=9.500, end=9.700),
                WordCue(word="takeout,", start=9.700, end=10.000),
                WordCue(word="same", start=10.000, end=10.200),
                WordCue(word="show,", start=10.200, end=10.500),
                WordCue(word="same", start=10.500, end=10.700),
                WordCue(word="night", start=10.700, end=10.950),
                WordCue(word="at", start=10.950, end=11.100),
                WordCue(word="10", start=11.100, end=11.350),
                WordCue(word="p", start=11.350, end=11.500),
                WordCue(word=".m.", start=11.500, end=11.700),
            ],
        )
        plan_4 = build_karaoke_timeline_plan([cue_4])
        # Underlying 10 words preserved for exact transcript equality
        self.assertEqual(plan_4.total_words, 10)
        self.assertTrue(plan_4.validation_report.word_count_matches)

        # Test keyword matching excludes single-letter articles like "a"
        cue_patch = CaptionCue(
            id="cue_patch",
            timeline_start=40.0,
            timeline_end=42.0,
            text="and we hit a flat patch",
            words=[
                WordCue(word="and", start=40.0, end=40.2),
                WordCue(word="we", start=40.2, end=40.4),
                WordCue(word="hit", start=40.4, end=40.7),
                WordCue(word="a", start=40.7, end=40.85),
                WordCue(word="flat", start=40.85, end=41.2),
                WordCue(word="patch", start=41.2, end=41.7),
            ],
        )
        plan_patch = build_karaoke_timeline_plan(
            [cue_patch],
            approved_keywords={"cue_patch": "a flat patch"},
        )
        # Find words in chunks
        all_kw_words = [w for c in plan_patch.chunks for w in c.words]
        w_a = next(w for w in all_kw_words if w.clean_token == "a")
        w_flat = next(w for w in all_kw_words if w.clean_token == "flat")
        w_patch = next(w for w in all_kw_words if w.clean_token == "patch")

        self.assertFalse(w_a.is_keyword, "Single-letter article 'a' must NOT be flagged as keyword")
        self.assertTrue(w_flat.is_keyword, "'flat' must be flagged as keyword")
        self.assertTrue(w_patch.is_keyword, "'patch' must be flagged as keyword")

    def test_ass_and_json_export(self):
        import tempfile
        plan = build_karaoke_timeline_plan([self.cue_1, self.cue_2])

        with tempfile.TemporaryDirectory() as tmpdir:
            ass_path = Path(tmpdir) / "test_karaoke.ass"
            json_path = Path(tmpdir) / "test_karaoke.json"

            export_karaoke_ass(plan, ass_path)
            export_karaoke_timing_json(plan, json_path)

            self.assertTrue(ass_path.exists())
            self.assertTrue(json_path.exists())

            # Validate ASS contents
            ass_content = ass_path.read_text(encoding="utf-8")
            self.assertIn("[Script Info]", ass_content)
            self.assertIn("Style: Default,Poppins-SemiBold", ass_content)
            self.assertIn("Dialogue: 0,", ass_content)
            # Verify no double ampersands
            self.assertNotIn("&&", ass_content)

            # Validate JSON contents
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.assertEqual(data["total_words"], len(self.words_1) + len(self.words_2))
            self.assertTrue(data["validation_report"]["word_count_matches"])


if __name__ == "__main__":
    unittest.main()
