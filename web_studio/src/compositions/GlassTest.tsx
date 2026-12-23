import React from "react";
import { AbsoluteFill, useCurrentFrame } from "remotion";

export const GlassTest: React.FC = () => {
  const frame = useCurrentFrame();
  const slideX = 200 + frame * 5;

  return (
    <AbsoluteFill style={{ backgroundColor: "#1e293b" }}>
      {/* Busy detail underneath: high-contrast grid, text, colored shapes */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: 1080,
          height: 1920,
          display: "flex",
          flexDirection: "column",
          gap: 40,
          padding: 80,
        }}
      >
        <h1 style={{ fontSize: 64, color: "#38bdf8", margin: 0 }}>
          BUSY DETAIL UNDERNEATH FOR REFRACTION TESTING
        </h1>
        <p style={{ fontSize: 36, color: "#f43f5e", lineHeight: 1.6 }}>
          The quick brown fox jumps over the lazy dog. 1234567890. Fine geometric grid lines and dense high-contrast patterns.
        </p>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(6, 1fr)",
            gap: 20,
            width: "100%",
            height: 600,
          }}
        >
          {Array.from({ length: 24 }).map((_, i) => (
            <div
              key={i}
              style={{
                backgroundColor: i % 2 === 0 ? "#4ade80" : "#fbbf24",
                border: "2px solid #ffffff",
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                fontSize: 28,
                fontWeight: "bold",
                color: "#0f172a",
              }}
            >
              #{i + 1}
            </div>
          ))}
        </div>
      </div>

      {/* SVG Displacement Filter Definition */}
      <svg
        style={{
          position: "absolute",
          width: 0,
          height: 0,
          pointerEvents: "none",
        }}
      >
        <defs>
          <filter id="liquidGlassFilter" x="-20%" y="-20%" width="140%" height="140%">
            <feTurbulence
              type="fractalNoise"
              baseFrequency="0.04"
              numOctaves="2"
              result="turbulence"
            />
            <feDisplacementMap
              in="SourceGraphic"
              in2="turbulence"
              scale="35"
              xChannelSelector="R"
              yChannelSelector="G"
              result="displaced"
            />
          </filter>
        </defs>
      </svg>

      {/* Clear Liquid Glass Card Sliding Over Busy Detail */}
      {/* Specification: No filter, opacity or clip-path on the card's parent */}
      <div
        style={{
          position: "absolute",
          top: 350,
          left: slideX,
          width: 500,
          height: 650,
          borderRadius: 24,
          backgroundColor: "rgba(255, 255, 255, 0.05)", // 5% white tint
          borderTop: "1px solid rgba(255, 255, 255, 0.9)", // 1px highlight on top edge
          borderLeft: "1px solid rgba(255, 255, 255, 0.2)",
          borderRight: "1px solid rgba(255, 255, 255, 0.2)",
          borderBottom: "1px solid rgba(255, 255, 255, 0.15)",
          backdropFilter: "url(#liquidGlassFilter) saturate(180%)",
          WebkitBackdropFilter: "url(#liquidGlassFilter) saturate(180%)",
          boxShadow: "0 20px 40px rgba(0, 0, 0, 0.25)",
          padding: 30,
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
        }}
      >
        <div style={{ color: "#ffffff", fontSize: 24, fontWeight: "bold" }}>
          LIQUID GLASS CARD
        </div>
        <div style={{ color: "rgba(255,255,255,0.8)", fontSize: 18 }}>
          Clear glass: no blur, 5% white tint, saturate(180%), 1px top highlight
        </div>
      </div>
    </AbsoluteFill>
  );
};
