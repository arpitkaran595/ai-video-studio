import React from "react";
import { interpolate, useCurrentFrame } from "remotion";

interface BackgroundProps {
  primaryColor: string;
  secondaryColor: string;
}

export const Background: React.FC<BackgroundProps> = ({
  primaryColor,
  secondaryColor,
}) => {
  const frame = useCurrentFrame();

  // Subtle angle rotation: 120deg to 180deg over 360 frames
  const angle = interpolate(frame, [0, 360], [135, 175], {
    extrapolateRight: "clamp",
  });

  // Gentle radial glow pulse
  const glowScale = interpolate(
    Math.sin((frame / 30) * Math.PI),
    [-1, 1],
    [0.85, 1.15]
  );

  return (
    <div
      style={{
        position: "absolute",
        width: 1080,
        height: 1920,
        backgroundColor: "#0B0F19",
        backgroundImage: `linear-gradient(${angle}deg, #090D16 0%, #111827 50%, #0F172A 100%)`,
        overflow: "hidden",
      }}
    >
      {/* Dynamic Ambient Glow 1 */}
      <div
        style={{
          position: "absolute",
          top: "20%",
          left: "50%",
          width: 800,
          height: 800,
          transform: `translate(-50%, -50%) scale(${glowScale})`,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${primaryColor}22 0%, transparent 70%)`,
          filter: "blur(80px)",
        }}
      />

      {/* Dynamic Ambient Glow 2 */}
      <div
        style={{
          position: "absolute",
          bottom: "15%",
          right: "10%",
          width: 700,
          height: 700,
          transform: `scale(${1.2 - glowScale * 0.2})`,
          borderRadius: "50%",
          background: `radial-gradient(circle, ${secondaryColor}18 0%, transparent 70%)`,
          filter: "blur(90px)",
        }}
      />

      {/* Subtle Geometric Overlay: Vertical Grid Lines */}
      <svg
        width="1080"
        height="1920"
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          opacity: 0.12,
        }}
      >
        <defs>
          <pattern
            id="studio-grid"
            width="80"
            height="80"
            patternUnits="userSpaceOnUse"
          >
            <path
              d="M 80 0 L 0 0 0 80"
              fill="none"
              stroke="#FFFFFF"
              strokeWidth="1"
            />
          </pattern>
        </defs>
        <rect width="1080" height="1920" fill="url(#studio-grid)" />
      </svg>
    </div>
  );
};
