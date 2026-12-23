import React from "react";
import {
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

interface TitleCardProps {
  title: string;
  subtitle: string;
  brandTag: string;
  primaryColor: string;
}

export const TitleCard: React.FC<TitleCardProps> = ({
  title,
  subtitle,
  brandTag,
  primaryColor,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Entrance spring (frames 0 to 45)
  const entrance = spring({
    frame,
    fps,
    config: {
      damping: 12,
      stiffness: 90,
      mass: 0.8,
    },
  });

  // Scale: 0.8 -> 1.0 on entrance
  const scale = interpolate(entrance, [0, 1], [0.8, 1.0]);
  const opacity = interpolate(entrance, [0, 1], [0, 1]);

  // Subtle drift upward after frame 90 to make space for captions
  const translateY = interpolate(frame, [80, 120], [0, -220], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Scale reduction when drifting: 1.0 -> 0.85
  const compactScale = interpolate(frame, [80, 120], [1.0, 0.85], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        top: "40%",
        left: 0,
        width: 1080,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        transform: `translateY(${translateY}px) scale(${scale * compactScale})`,
        opacity,
        fontFamily: "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif",
        textAlign: "center",
        padding: "0 60px",
        boxSizing: "border-box",
      }}
    >
      {/* Category Pill Tag */}
      <div
        style={{
          display: "inline-block",
          padding: "10px 24px",
          borderRadius: 24,
          backgroundColor: `${primaryColor}26`,
          border: `1px solid ${primaryColor}66`,
          color: "#E0E7FF",
          fontSize: 22,
          fontWeight: 700,
          letterSpacing: 3,
          textTransform: "uppercase",
          marginBottom: 24,
        }}
      >
        {brandTag}
      </div>

      {/* Main Headline */}
      <h1
        style={{
          fontSize: 72,
          fontWeight: 900,
          color: "#FFFFFF",
          lineHeight: 1.15,
          margin: 0,
          letterSpacing: -1,
          textShadow: "0 4px 20px rgba(0,0,0,0.6)",
        }}
      >
        {title}
      </h1>

      {/* Subtitle */}
      <p
        style={{
          fontSize: 32,
          fontWeight: 500,
          color: "#94A3B8",
          marginTop: 20,
          marginBottom: 0,
          letterSpacing: 0.5,
        }}
      >
        {subtitle}
      </p>

      {/* Decorative Accent Bar */}
      <div
        style={{
          marginTop: 32,
          width: interpolate(entrance, [0, 1], [0, 140]),
          height: 6,
          borderRadius: 3,
          background: `linear-gradient(90deg, ${primaryColor}, #A855F7)`,
        }}
      />
    </div>
  );
};
