import React from "react";
import {
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { CaptionCue } from "../types/manifest";

interface KineticCaptionProps {
  cues: CaptionCue[];
  accentColor: string;
}

export const KineticCaption: React.FC<KineticCaptionProps> = ({
  cues,
  accentColor,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Find active cue
  const activeCue = cues.find(
    (c) => frame >= c.startFrame && frame < c.endFrame
  );

  if (!activeCue) {
    return null;
  }

  // Calculate progress within cue
  const cueProgress = frame - activeCue.startFrame;

  // Spring entrance for this specific cue
  const entrance = spring({
    frame: cueProgress,
    fps,
    config: {
      damping: 14,
      stiffness: 140,
      mass: 0.6,
    },
  });

  const scale = interpolate(entrance, [0, 1], [0.85, 1.0]);
  const opacity = interpolate(entrance, [0, 1], [0, 1]);

  // Fade out on last 4 frames
  const fadeOut = interpolate(
    frame,
    [activeCue.endFrame - 4, activeCue.endFrame],
    [1, 0],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    }
  );

  // Split text into words and highlight targeted word
  const words = activeCue.text.split(" ");

  return (
    <div
      style={{
        position: "absolute",
        bottom: 340, // Safe margin in vertical 9:16 layout
        left: 0,
        width: 1080,
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        padding: "0 60px",
        boxSizing: "border-box",
        transform: `scale(${scale})`,
        opacity: opacity * fadeOut,
      }}
    >
      <div
        style={{
          backgroundColor: "rgba(15, 23, 42, 0.85)",
          border: "2px solid rgba(255, 255, 255, 0.12)",
          backdropFilter: "blur(16px)",
          borderRadius: 24,
          padding: "24px 44px",
          maxWidth: 960,
          boxShadow: "0 12px 40px rgba(0, 0, 0, 0.4)",
          textAlign: "center",
        }}
      >
        <span
          style={{
            fontFamily:
              "'Segoe UI', 'Nirmala UI', system-ui, -apple-system, Roboto, sans-serif",
            fontSize: 42,
            fontWeight: 800,
            lineHeight: 1.35,
            color: "#F8FAFC",
            letterSpacing: -0.2,
          }}
        >
          {words.map((w, idx) => {
            const isHighlight =
              activeCue.highlightWord &&
              w.toLowerCase().includes(activeCue.highlightWord.toLowerCase());

            return (
              <span
                key={`${w}-${idx}`}
                style={{
                  color: isHighlight ? accentColor : "#F8FAFC",
                  backgroundColor: isHighlight
                    ? `${accentColor}26`
                    : "transparent",
                  padding: isHighlight ? "2px 8px" : "0 4px",
                  borderRadius: isHighlight ? 8 : 0,
                  display: "inline-block",
                }}
              >
                {w}{" "}
              </span>
            );
          })}
        </span>
      </div>
    </div>
  );
};
