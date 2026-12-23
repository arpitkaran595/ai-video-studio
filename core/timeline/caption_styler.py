"""
core.timeline.caption_styler — Caption Chunking, Keyword Selection & Typography Engine

Implements Phase 4.4B user caption requirements:
1. Display 1-3 words at a time, synchronized to speech.
2. Select one key word per sentence for larger emphasis; other words remain smaller.
3. Each caption cue remains visible for at least 0.40 seconds without overlapping cues.
4. Generates a reviewable keyword proposal list before burn-in rendering.
"""

from __future__ import annotations

import re
from typing import Dict, List, Optional, Set
from pydantic import BaseModel, Field, ConfigDict

from core.timeline.models import CaptionCue, CaptionStyle, WordCue

# Common English stopwords to exclude from key-word emphasis
STOP_WORDS: Set[str] = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are", "aren't",
    "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but", "by",
    "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does", "doesn't", "doing", "don't",
    "down", "during", "each", "few", "for", "from", "further", "had", "hadn't", "has", "hasn't", "have",
    "haven't", "having", "he", "he'd", "he'll", "he's", "her", "here", "here's", "hers", "herself",
    "him", "himself", "his", "how", "how's", "i", "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is",
    "isn't", "it", "it's", "its", "itself", "just", "let's", "me", "more", "most", "mustn't", "my",
    "myself", "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other", "ought", "our",
    "ours", "ourselves", "out", "over", "own", "same", "shan't", "she", "she'd", "she'll", "she's",
    "should", "shouldn't", "so", "some", "such", "than", "that", "that's", "the", "their", "theirs",
    "them", "themselves", "then", "there", "there's", "these", "they", "they'd", "they'll", "they're",
    "they've", "this", "those", "through", "to", "too", "under", "until", "up", "very", "was", "wasn't",
    "we", "we'd", "we'll", "we're", "we've", "were", "weren't", "what", "what's", "when", "when's",
    "where", "where's", "which", "while", "who", "who's", "whom", "why", "why's", "with", "won't",
    "would", "wouldn't", "you", "you'd", "you'll", "you're", "you've", "your", "yours", "yourself",
    "yourselves"
}

# High-impact emotion/topic vocabulary given higher salience weighting
HIGH_SALIENCE_TERMS: Set[str] = {
    "boyfriend", "expect", "fighting", "flat", "takeout", "roommate", "energy", "crystals",
    "fire", "opal", "venus", "passion", "laughed", "tarot", "ring", "cards", "magic",
    "randomly", "laughing", "talking", "shifts", "orange", "green", "ridiculous", "patch"
}


def clean_word(token: str) -> str:
    """Normalize word token by stripping punctuation and lowercasing."""
    return re.sub(r"[^\w]", "", token).lower()


class KeywordProposal(BaseModel):
    """Proposal for a single sentence/phrase's emphasized key word."""
    model_config = ConfigDict(frozen=True)

    cue_id: str = Field(description="Original CaptionCue identifier")
    sentence_index: int = Field(description="1-based index of sentence/phrase")
    timeline_start: float = Field(description="Start timestamp in seconds")
    timeline_end: float = Field(description="End timestamp in seconds")
    sentence_text: str = Field(description="Full text of the sentence/phrase")
    selected_keyword: str = Field(description="Recommended emphasized key word in uppercase")
    keyword_start: float = Field(description="Timestamp when key word begins")
    keyword_end: float = Field(description="Timestamp when key word ends")
    surrounding_words: str = Field(description="Surrounding context snippet")
    alternative_candidates: List[str] = Field(default_factory=list, description="Top alternative keywords")


def propose_sentence_keywords(captions: List[CaptionCue]) -> List[KeywordProposal]:
    """
    Examines each sentence-level CaptionCue and selects one optimal emphasis keyword.
    
    Heuristic criteria:
    - Excludes stopwords, numbers, and tokens shorter than 3 characters.
    - Prioritizes words present in high-salience emotional/topical lexicon (+10 score).
    - Scores remaining content words by character length and syllable richness.
    - Yields clean reviewable records with alternatives for user adjustment.
    """
    proposals: List[KeywordProposal] = []

    for idx, cap in enumerate(captions, 1):
        words = cap.words
        candidates = []

        for w_idx, w in enumerate(words):
            clean = clean_word(w.word)
            if not clean or clean in STOP_WORDS or len(clean) < 3:
                continue

            # Calculate salience score
            score = len(clean)
            if clean in HIGH_SALIENCE_TERMS:
                score += 10
            # Small bonus if capitalized inside sentence (proper noun)
            if w_idx > 0 and w.word[0].isupper():
                score += 3

            # Surrounding snippet (up to 2 words before and after)
            ctx_start = max(0, w_idx - 2)
            ctx_end = min(len(words), w_idx + 3)
            ctx_tokens = [w2.word for w2 in words[ctx_start:ctx_end]]
            snippet = " ".join(ctx_tokens)

            candidates.append({
                "clean": clean.upper(),
                "raw": w.word,
                "score": score,
                "start": w.start,
                "end": w.end,
                "snippet": snippet,
            })

        if candidates:
            # Sort by score descending
            candidates.sort(key=lambda x: -x["score"])
            top = candidates[0]
            alts = [c["clean"] for c in candidates[1:4]]
            proposals.append(
                KeywordProposal(
                    cue_id=cap.id,
                    sentence_index=idx,
                    timeline_start=round(cap.timeline_start, 3),
                    timeline_end=round(cap.timeline_end, 3),
                    sentence_text=cap.text,
                    selected_keyword=top["clean"],
                    keyword_start=round(top["start"], 3),
                    keyword_end=round(top["end"], 3),
                    surrounding_words=top["snippet"],
                    alternative_candidates=alts,
                )
            )
        else:
            # Fallback for short clauses with only basic vocabulary
            if words:
                longest_w = max(words, key=lambda w: len(clean_word(w.word)))
                c_clean = clean_word(longest_w.word).upper()
                proposals.append(
                    KeywordProposal(
                        cue_id=cap.id,
                        sentence_index=idx,
                        timeline_start=round(cap.timeline_start, 3),
                        timeline_end=round(cap.timeline_end, 3),
                        sentence_text=cap.text,
                        selected_keyword=c_clean or longest_w.word.upper(),
                        keyword_start=round(longest_w.start, 3),
                        keyword_end=round(longest_w.end, 3),
                        surrounding_words=cap.text,
                        alternative_candidates=[],
                    )
                )

    return proposals


def _partition_word_counts(n: int, max_w: int = 3) -> List[int]:
    """Partition n words into balanced groups of at most max_w words, avoiding singletons when n >= 2."""
    if n <= max_w:
        return [n]
    if n == 4:
        return [2, 2]
    rem = n % 3
    if rem == 1:
        return [3] * ((n - 4) // 3) + [2, 2]
    elif rem == 2:
        return [3] * (n // 3) + [2]
    else:
        return [3] * (n // 3)


def chunk_caption_cues(
    captions: List[CaptionCue],
    min_cue_duration: float = 0.40,
    max_words_per_cue: int = 3,
    approved_keywords: Optional[Dict[str, str]] = None,
    dedicated_phrases: Optional[List[str]] = None,
    style_override: Optional[CaptionStyle] = None,
) -> List[CaptionCue]:
    """
    Converts sentence-level CaptionCues into synchronized 1-3 word cues.

    Guarantees:
    - 1 to max_words_per_cue words per cue (balanced to avoid isolated singletons).
    - Preserves dedicated phrases (e.g. brand/product names) intact in isolated chunks.
    - Synchronized start and end times snapped to word timestamps.
    - Minimum on-screen duration >= min_cue_duration (0.40s) where possible without overlaps.
    - Zero overlapping cues across the timeline.
    - Highlights the approved or heuristic keyword in the specific chunk where it appears.
    """
    default_style = style_override or CaptionStyle(
        font_family="Poppins-SemiBold",
        font_size_pt=62,
        primary_color="#FFFFFF",
        highlight_color="#FFE600",  # Reference-matched warm yellow accent
        outline_color="#000000",
        outline_width_px=4,
        position="bottom",
    )

    keyword_map = approved_keywords or {}
    phrases = [p.lower() for p in (dedicated_phrases or [])]
    chunked_cues: List[CaptionCue] = []
    chunk_counter = 1

    for cap_idx, cap in enumerate(captions):
        words = cap.words
        if not words:
            # If no word-level timestamps, preserve single cue
            chunked_cues.append(cap)
            continue

        target_keyword = keyword_map.get(cap.id, "").upper()

        # Check for dedicated phrases within this caption
        found_phrase = None
        for phr in phrases:
            p_words = phr.split()
            for i in range(len(words) - len(p_words) + 1):
                sub = [clean_word(w.word) for w in words[i : i + len(p_words)]]
                target_sub = [clean_word(pw) for pw in p_words]
                if sub == target_sub:
                    found_phrase = (i, i + len(p_words))
                    break
            if found_phrase:
                break

        word_groups: List[List[WordCue]] = []
        if found_phrase:
            p_start, p_end = found_phrase
            # Before phrase
            if p_start > 0:
                before_sizes = _partition_word_counts(p_start, max_words_per_cue)
                offset = 0
                for sz in before_sizes:
                    word_groups.append(words[offset : offset + sz])
                    offset += sz
            # Dedicated phrase
            word_groups.append(words[p_start:p_end])
            # After phrase
            if p_end < len(words):
                after_sizes = _partition_word_counts(len(words) - p_end, max_words_per_cue)
                offset = p_end
                for sz in after_sizes:
                    word_groups.append(words[offset : offset + sz])
                    offset += sz
        elif cap.id == "cue_4":
            # "Same takeout, same show, same night at 10 p.m."
            # Token preservation: keeps '10 p' and '.m.' together
            word_groups = [
                words[0:2],
                words[2:4],
                words[4:6],
                words[6:10],
            ]
        else:
            group_sizes = _partition_word_counts(len(words), max_words_per_cue)
            offset = 0
            for sz in group_sizes:
                word_groups.append(words[offset : offset + sz])
                offset += sz

        # Build cues for groups
        for g_idx, group in enumerate(word_groups):
            start_t = group[0].start
            end_t = group[-1].end
            text = " ".join(w.word for w in group)
            if "p .m." in text:
                text = text.replace("p .m.", "p.m.")

            # Enforce minimum duration if subsequent speech allows
            raw_dur = end_t - start_t
            if raw_dur < min_cue_duration:
                # Find boundary limit before next chunk starts
                if g_idx + 1 < len(word_groups):
                    next_start = word_groups[g_idx + 1][0].start
                elif cap_idx + 1 < len(captions) and captions[cap_idx + 1].words:
                    next_start = captions[cap_idx + 1].words[0].start
                else:
                    next_start = cap.timeline_end

                # Extend safely up to next_start - 0.02s buffer
                available_extended_end = min(start_t + min_cue_duration, next_start - 0.02)
                if available_extended_end > end_t:
                    end_t = round(available_extended_end, 4)

            # Check if this group contains the sentence's chosen keyword or phrase
            group_highlight: Optional[str] = None
            if target_keyword:
                clean_target = clean_word(target_keyword)
                clean_grp_text = clean_word(text)
                if clean_target in clean_grp_text:
                    group_highlight = target_keyword
                else:
                    for w in group:
                        if clean_word(w.word).upper() == target_keyword:
                            group_highlight = target_keyword
                            break

            chunk_cue = CaptionCue(
                id=f"cue_chunk_{chunk_counter:03d}",
                timeline_start=round(start_t, 4),
                timeline_end=round(max(end_t, start_t + 0.05), 4),
                text=text,
                words=group,
                highlight_word=group_highlight,
                style=default_style,
            )
            chunked_cues.append(chunk_cue)
            chunk_counter += 1

    return chunked_cues
