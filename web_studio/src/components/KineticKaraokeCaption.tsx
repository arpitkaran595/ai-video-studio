import React from "react";
import {
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CaptionCue, WordCue } from "../types/manifest";

export type KaraokeMode = "PREMIUM_HIGH_RETENTION" | "CLEAN_TESTIMONIAL";

export interface KineticKaraokeCaptionProps {
  cues: CaptionCue[];
  activeColor?: string;
  inactiveColor?: string;
  keywordColor?: string;
  mode?: KaraokeMode;
  bottomOffset?: number;
}

export const KineticKaraokeCaption: React.FC<KineticKaraokeCaptionProps> = ({
  cues,
  activeColor = "#FFE600", // Electric Yellow
  inactiveColor = "#FFFFFF",
  keywordColor = "#FFE600",
  mode = "PREMIUM_HIGH_RETENTION",
  bottomOffset = 540, // Baseline at Y=1380 (540px above bottom in 1080x1920)
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Find active caption cue
  const activeCue = cues.find(
    (c) => frame >= c.startFrame && frame < c.endFrame
  );

  if (!activeCue) {
    return null;
  }

  // Progress within the active cue
  const cueProgress = frame - activeCue.startFrame;

  // Spring entrance animation
  const entrance = spring({
    frame: cueProgress,
    fps,
    config: {
      damping: 16,
      stiffness: 180,
      mass: 0.5,
    },
  });

  const entranceScale = interpolate(entrance, [0, 1], [0.95, 1.0]);
  const entranceOpacity = interpolate(entrance, [0, 1], [0, 1]);

  // Clean fade out on final 3 frames
  const fadeOut = interpolate(
    frame,
    [activeCue.endFrame - 3, activeCue.endFrame],
    [1, 0],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );

  const rawWords: WordCue[] =
    activeCue.words && activeCue.words.length > 0
      ? activeCue.words
      : activeCue.text.split(" ").map((w, idx) => ({
          word: w,
          startFrame: activeCue.startFrame + idx * 4,
          endFrame: activeCue.startFrame + (idx + 1) * 4,
        }));

  const isTestimonial = mode === "CLEAN_TESTIMONIAL";

  // Stop words filter to prevent single-letter or common function words from being highlighted
  const STOP_WORDS = new Set([
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to", "for", "of",
    "with", "by", "from", "as", "is", "was", "are", "were", "it", "its", "that",
  ]);

  const HIGH_SALIENCE = new Set([
    "boyfriend", "fighting", "crystals", "fire", "opal", "venus", "stone",
    "passion", "tarot", "cards", "magic", "ridiculous", "flat", "patch", "store",
  ]);

  // Merge split acronym tokens (e.g. "p" + ".m." -> "P.M.")
  interface MergedWordItem {
    displayText: string;
    startFrame: number;
    endFrame: number;
    isKeyword: boolean;
  }

  const mergedWords: MergedWordItem[] = [];
  for (let i = 0; i < rawWords.length; i++) {
    const curr = rawWords[i];
    const cleanCurr = curr.word.replace(/[^\w]/g, "").toLowerCase();

    // Check if acronym ligature
    if (
      i + 1 < rawWords.length &&
      (cleanCurr === "p" || cleanCurr === "a") &&
      ["m", "pm", "am"].includes(rawWords[i + 1].word.replace(/[^\w]/g, "").toLowerCase())
    ) {
      const nextWord = rawWords[i + 1];
      const mergedText = isTestimonial ? `${cleanCurr}.m.` : `${cleanCurr.toUpperCase()}.M.`;
      mergedWords.push({
        displayText: mergedText,
        startFrame: curr.startFrame,
        endFrame: nextWord.endFrame,
        isKeyword: false,
      });
      i++; // Skip next word
      continue;
    }

    // Exact keyword check
    let isKw = false;
    if (cleanCurr.length > 1 && !STOP_WORDS.has(cleanCurr)) {
      if (HIGH_SALIENCE.has(cleanCurr)) {
        isKw = true;
      } else if (activeCue.highlightWord) {
        const hlTokens = activeCue.highlightWord
          .toLowerCase()
          .replace(/[^\w\s]/g, "")
          .split(/\s+/);
        if (hlTokens.includes(cleanCurr)) {
          isKw = true;
        }
      }
    }

    mergedWords.push({
      displayText: isTestimonial ? curr.word : curr.word.toUpperCase(),
      startFrame: curr.startFrame,
      endFrame: curr.endFrame,
      isKeyword: isKw,
    });
  }

  return (
    <div
      style={{
        position: "absolute",
        bottom: bottomOffset,
        left: 0,
        width: 1080,
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        padding: "0 60px",
        boxSizing: "border-box",
        transform: `scale(${entranceScale})`,
        opacity: entranceOpacity * fadeOut,
        pointerEvents: "none",
        zIndex: 50,
      }}
    >
      <div
        style={{
          display: "inline-flex",
          flexWrap: "wrap",
          justifyContent: "center",
          alignItems: "center",
          gap: isTestimonial ? "12px" : "18px",
          backgroundColor: isTestimonial ? "rgba(15, 23, 42, 0.78)" : "transparent",
          backdropFilter: isTestimonial ? "blur(12px)" : "none",
          borderRadius: isTestimonial ? 16 : 0,
          padding: isTestimonial ? "14px 28px" : "8px 16px",
          boxShadow: isTestimonial ? "0 8px 30px rgba(0, 0, 0, 0.35)" : "none",
          maxWidth: 980,
          textAlign: "center",
        }}
      >
        {mergedWords.map((item, idx) => {
          // Word stays active until the next word starts or cue ends
          const isWordActive =
            frame >= item.startFrame &&
            (idx === mergedWords.length - 1
              ? frame < activeCue.endFrame
              : frame < mergedWords[idx + 1].startFrame);

          // Color selection
          let wordColor = inactiveColor;
          if (isWordActive) {
            wordColor = item.isKeyword ? keywordColor : activeColor;
          } else if (isTestimonial) {
            wordColor = "#94A3B8"; // Muted slate in testimonial mode
          }

          return (
            <span
              key={`${item.displayText}-${idx}`}
              style={{
                fontFamily: "Poppins-SemiBold, 'Montserrat', sans-serif",
                fontSize: isTestimonial ? 48 : 78,
                fontWeight: isTestimonial ? 600 : 700,
                color: wordColor,
                letterSpacing: isTestimonial ? 0.0 : 0.5,
                lineHeight: 1.22,
                transform: "scale(1.00)", // Fixed 1.00x scale: zero horizontal line jitter
                display: "inline-block",
                transition: "color 0.06s ease-out",
                textShadow: isTestimonial
                  ? "0 2px 8px rgba(0,0,0,0.6)"
                  : "0 4px 14px rgba(0,0,0,0.9), 0 2px 4px rgba(0,0,0,0.95)",
                WebkitTextStroke: isTestimonial
                  ? "none"
                  : "4px rgba(0, 0, 0, 0.90)",
              }}
            >
              {item.displayText}
            </span>
          );
        })}
      </div>
    </div>
  );
};
