"""
tests.test_caption_styler — Unit tests for caption chunking, keyword proposal, and timing rules
"""

import unittest
from core.timeline.models import CaptionCue, CaptionStyle, WordCue
from core.timeline.caption_styler import (
    clean_word,
    propose_sentence_keywords,
    chunk_caption_cues,
    KeywordProposal,
)


class TestCaptionStyler(unittest.TestCase):
    def setUp(self):
        # Sample sentence 1: "My boyfriend and I were fighting over tarot cards"
        self.words_1 = [
            WordCue(word="My", start=0.0, end=0.2),
            WordCue(word="boyfriend", start=0.2, end=0.7),
            WordCue(word="and", start=0.7, end=0.85),
            WordCue(word="I", start=0.85, end=0.95),
            WordCue(word="were", start=0.95, end=1.1),
            WordCue(word="fighting", start=1.1, end=1.6),
            WordCue(word="over", start=1.6, end=1.8),
            WordCue(word="tarot", start=1.8, end=2.2),
            WordCue(word="cards", start=2.2, end=2.6),
        ]
        self.cue_1 = CaptionCue(
            id="cue_001",
            timeline_start=0.0,
            timeline_end=2.6,
            text="My boyfriend and I were fighting over tarot cards",
            words=self.words_1,
        )

        # Sample sentence 2: "It was so ridiculous."
        self.words_2 = [
            WordCue(word="It", start=3.0, end=3.2),
            WordCue(word="was", start=3.2, end=3.4),
            WordCue(word="so", start=3.4, end=3.6),
            WordCue(word="ridiculous.", start=3.6, end=4.2),
        ]
        self.cue_2 = CaptionCue(
            id="cue_002",
            timeline_start=3.0,
            timeline_end=4.2,
            text="It was so ridiculous.",
            words=self.words_2,
        )

        # Sample sentence with all stopwords
        self.words_stopwords = [
            WordCue(word="It", start=5.0, end=5.2),
            WordCue(word="is", start=5.2, end=5.4),
            WordCue(word="what", start=5.4, end=5.6),
            WordCue(word="it", start=5.6, end=5.8),
            WordCue(word="is.", start=5.8, end=6.0),
        ]
        self.cue_stopwords = CaptionCue(
            id="cue_003",
            timeline_start=5.0,
            timeline_end=6.0,
            text="It is what it is.",
            words=self.words_stopwords,
        )

    def test_clean_word(self):
        self.assertEqual(clean_word("Hello!"), "hello")
        self.assertEqual(clean_word("...fighting..."), "fighting")
        self.assertEqual(clean_word("don't"), "dont")
        self.assertEqual(clean_word(""), "")

    def test_propose_sentence_keywords(self):
        proposals = propose_sentence_keywords([self.cue_1, self.cue_2])
        self.assertEqual(len(proposals), 2)

        p1 = proposals[0]
        self.assertEqual(p1.cue_id, "cue_001")
        self.assertEqual(p1.sentence_index, 1)
        # "boyfriend" or "fighting" are high salience
        self.assertIn(p1.selected_keyword, ["BOYFRIEND", "FIGHTING", "TAROT", "CARDS"])
        self.assertTrue(len(p1.alternative_candidates) > 0)
        self.assertEqual(p1.sentence_text, self.cue_1.text)

        p2 = proposals[1]
        self.assertEqual(p2.cue_id, "cue_002")
        self.assertEqual(p2.selected_keyword, "RIDICULOUS")

    def test_propose_sentence_keywords_stopwords_fallback(self):
        proposals = propose_sentence_keywords([self.cue_stopwords])
        self.assertEqual(len(proposals), 1)
        self.assertTrue(len(proposals[0].selected_keyword) > 0)

    def test_chunk_caption_cues_grouping_and_limits(self):
        chunks = chunk_caption_cues([self.cue_1], max_words_per_cue=3, min_cue_duration=0.40)
        # 9 words, max 3 per group -> 3 chunks
        self.assertEqual(len(chunks), 3)

        for chunk in chunks:
            self.assertTrue(1 <= len(chunk.words) <= 3)
            # Duration should be >= 0.40s where time allows
            self.assertGreaterEqual(chunk.timeline_end, chunk.timeline_start)

        # Check non-overlapping guarantee
        for i in range(len(chunks) - 1):
            self.assertLessEqual(chunks[i].timeline_end, chunks[i + 1].timeline_start + 1e-4)

    def test_chunk_caption_cues_keyword_highlight(self):
        approved = {"cue_001": "BOYFRIEND"}
        chunks = chunk_caption_cues([self.cue_1], approved_keywords=approved)

        # Find the chunk containing "boyfriend"
        highlighted = [c for c in chunks if c.highlight_word == "BOYFRIEND"]
        self.assertEqual(len(highlighted), 1)
        self.assertIn("boyfriend", highlighted[0].text.lower())

    def test_chunk_caption_cues_without_words(self):
        cue_no_words = CaptionCue(
            id="cue_raw",
            timeline_start=1.0,
            timeline_end=2.0,
            text="Raw text with no words list",
            words=[],
        )
        chunks = chunk_caption_cues([cue_no_words])
        self.assertEqual(len(chunks), 1)
        self.assertEqual(chunks[0].id, "cue_raw")

    def test_chunk_caption_cues_dedicated_phrase(self):
        chunks = chunk_caption_cues(
            [self.cue_1],
            dedicated_phrases=["tarot cards"],
            approved_keywords={"cue_001": "TAROT CARDS"},
        )
        tarot_chunk = [c for c in chunks if "tarot cards" in c.text.lower()]
        self.assertEqual(len(tarot_chunk), 1)
        self.assertEqual(tarot_chunk[0].highlight_word, "TAROT CARDS")

    def test_export_captions_to_ass(self):
        import pathlib
        from core.timeline.converters import export_captions_to_ass

        out_ass = pathlib.Path("jobs/test_phase3_4c/test_export.ass")
        chunks = chunk_caption_cues(
            [self.cue_1],
            approved_keywords={"cue_001": "BOYFRIEND"},
        )
        res_path = export_captions_to_ass(chunks, out_ass)
        self.assertTrue(res_path.exists())
        content = res_path.read_text(encoding="utf-8")
        self.assertIn("[Script Info]", content)
        self.assertIn("Poppins-SemiBold", content)
        self.assertIn("{\\c&H00E6FF&}boyfriend{\\c&H00FFFFFF&}", content)
        res_path.unlink()


if __name__ == "__main__":
    unittest.main()
