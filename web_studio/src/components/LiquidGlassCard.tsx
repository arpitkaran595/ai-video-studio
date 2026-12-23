import React from "react";
import { interpolate, spring, useCurrentFrame, useVideoConfig } from "remotion";

export interface LiquidGlassCardProps {
  title: string;
  subtitle: string;
  pillText: string;
  accentColor: string;
  align?: "left" | "right";
  imageSrc?: string;
}

/**
 * LiquidGlassCard (Phase 4.4K Cinematic Glass UI & Motion Design):
 * - Clear liquid glass with subtle neutral dark-tinted obsidian substrate for enhanced readability.
 * - Continuous subtle floating movement (Lissajous sin/cos drift + restrained 3D perspective tilt).
 * - Multi-stage entrance with directional specular light sweep.
 * - Typography placed at TOP in safe negative space (100% unoccluded).
 * - Photographic specimen asset placed at BOTTOM (recessed with subtle parallax depth).
 * - Sheer 8.5% grid watermark underneath for visible optical bending.
 * - SVG displacement filter (feTurbulence into feDisplacementMap) as backdrop-filter.
 * - saturate(180%), 5% white tint, 1.5px top highlight.
 * - NEVER put filter, opacity or clip-path on the card's parent container.
 */
export const LiquidGlassCard: React.FC<LiquidGlassCardProps> = ({
  title,
  subtitle,
  pillText,
  accentColor,
  align = "left",
  imageSrc,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // Sliding motion spring (entrance)
  const spr = spring({
    frame,
    fps,
    config: {
      damping: 14,
      stiffness: 80,
      mass: 0.9,
    },
  });

  // Slide offset: 32px translation settling into resting position
  const slideOffset = interpolate(spr, [0, 1], [32, 0]);

  // Continuous subtle floating drift (Lissajous curves)
  const floatX = Math.sin((frame / fps) * 2 * Math.PI * 0.22) * 3.2;
  const floatY = Math.cos((frame / fps) * 2 * Math.PI * 0.27) * 4.2;
  const tiltDeg = Math.sin((frame / fps) * 2 * Math.PI * 0.20) * 0.65;

  // Directional specular light sweep during entrance (frames 10 to 28)
  const sweepProgress = interpolate(frame, [8, 28], [-100, 200], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const sweepOpacity = interpolate(frame, [8, 16, 28], [0, 0.35, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const filterId = `liquid-glass-filter-${title.replace(/\s+/g, "-").toLowerCase()}`;

  return (
    <div
      style={{
        position: "relative",
        width: 340,
        height: 440,
        // Card parent has NO filter, NO opacity, NO clip-path as strictly mandated
      }}
    >
      {/* 1. Busy Detail Underneath (Sheer 8.5% Grid for visible optical bending) */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: 340,
          height: 440,
          pointerEvents: "none",
          overflow: "hidden",
        }}
      >
        {/* Fine measurement grid (sheer 8.5% opacity, no grey haze) */}
        <div
          style={{
            position: "absolute",
            inset: 0,
            backgroundImage: `
              linear-gradient(to right, rgba(255,255,255,0.085) 1px, transparent 1px),
              linear-gradient(to bottom, rgba(255,255,255,0.085) 1px, transparent 1px)
            `,
            backgroundSize: "32px 32px",
          }}
        />
      </div>

      {/* 2. SVG Displacement Filter Definition */}
      <svg
        style={{
          position: "absolute",
          width: 0,
          height: 0,
          pointerEvents: "none",
        }}
      >
        <defs>
          <filter id={filterId} x="-20%" y="-20%" width="140%" height="140%">
            <feTurbulence
              type="fractalNoise"
              baseFrequency="0.035"
              numOctaves="2"
              result="turbulence"
            />
            <feDisplacementMap
              in="SourceGraphic"
              in2="turbulence"
              scale="26"
              xChannelSelector="R"
              yChannelSelector="G"
              result="displaced"
            />
          </filter>
        </defs>
      </svg>

      {/* 3. The Cinematic Floating Liquid Glass Panel */}
      <div
        style={{
          position: "absolute",
          top: 0,
          left: 0,
          width: 340,
          height: 440,
          transform: `translate3d(${floatX}px, ${slideOffset + floatY}px, 0) rotate(${tiltDeg}deg)`,
          borderRadius: 24,
          overflow: "hidden",
          // Neutral dark-tinted obsidian substrate for enhanced typography readability
          background: `
            linear-gradient(
              to bottom,
              rgba(18, 22, 28, 0.22) 0%,
              rgba(18, 22, 28, 0.12) 35%,
              rgba(255, 255, 255, 0.04) 100%
            )
          `,
          // CSS backdrop filter: SVG displacement filter into saturate(180%)
          backdropFilter: `url(#${filterId}) saturate(180%)`,
          WebkitBackdropFilter: `url(#${filterId}) saturate(180%)`,
          // 1.5px highlight on the top edge (Fresnel specular reflection)
          borderTop: "1.5px solid rgba(255, 255, 255, 0.95)",
          // Subtle side and bottom glass boundary
          borderLeft: "1px solid rgba(255, 255, 255, 0.22)",
          borderRight: "1px solid rgba(255, 255, 255, 0.22)",
          borderBottom: "1px solid rgba(255, 255, 255, 0.15)",
          padding: 20,
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
        }}
      >
        {/* Specular Light Sweep Beam on Entrance */}
        {sweepOpacity > 0 ? (
          <div
            style={{
              position: "absolute",
              inset: 0,
              background: `linear-gradient(135deg, transparent ${sweepProgress - 25}%, rgba(255,255,255,${sweepOpacity}) ${sweepProgress}%, transparent ${sweepProgress + 25}%)`,
              pointerEvents: "none",
            }}
          />
        ) : null}

        {/* TOP SECTION: Typography in Safe Negative Space (100% Unoccluded!) */}
        <div
          style={{
            position: "relative",
            display: "flex",
            flexDirection: "column",
            alignItems: align === "left" ? "flex-start" : "flex-end",
            textAlign: align,
            marginBottom: 14,
          }}
        >
          {/* Subtle localized dark contrast shadow behind text */}
          <div
            style={{
              position: "absolute",
              inset: -10,
              background: "radial-gradient(ellipse at center, rgba(12, 16, 22, 0.35) 0%, transparent 80%)",
              filter: "blur(12px)",
              pointerEvents: "none",
            }}
          />

          {/* Pill Badge */}
          <div
            style={{
              position: "relative",
              display: "inline-block",
              padding: "4px 14px",
              borderRadius: 16,
              backgroundColor: `${accentColor}25`,
              border: `1.5px solid ${accentColor}`,
              color: "#FFFFFF",
              fontSize: 11.5,
              fontWeight: 700,
              letterSpacing: 1.8,
              textTransform: "uppercase",
              marginBottom: 8,
              textShadow: "0 1px 3px rgba(0,0,0,0.6)",
            }}
          >
            {pillText}
          </div>

          {/* Title */}
          <h2
            style={{
              position: "relative",
              fontSize: 25,
              fontWeight: 800,
              color: "#FFFFFF",
              lineHeight: 1.16,
              margin: 0,
              letterSpacing: -0.3,
              textShadow: "0 2px 4px rgba(0,0,0,0.8), 0 4px 14px rgba(0,0,0,0.5)",
            }}
          >
            {title}
          </h2>

          {/* Subtitle */}
          <p
            style={{
              position: "relative",
              fontSize: 15.5,
              fontWeight: 600,
              color: "rgba(248, 248, 248, 0.98)",
              marginTop: 6,
              marginBottom: 0,
              letterSpacing: 0.2,
              textShadow: "0 1px 3px rgba(0,0,0,0.8), 0 2px 8px rgba(0,0,0,0.4)",
            }}
          >
            {subtitle}
          </p>
        </div>

        {/* BOTTOM SECTION: Photographic Specimen Asset (with Parallax Offset) */}
        {imageSrc ? (
          <div
            style={{
              position: "relative",
              width: "100%",
              height: 240,
              borderRadius: 16,
              overflow: "hidden",
              border: "1px solid rgba(255, 255, 255, 0.20)",
              transform: `translate3d(${-floatX * 0.4}px, ${-floatY * 0.4}px, 0)`,
            }}
          >
            <img
              src={imageSrc}
              alt={title}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
              }}
            />
          </div>
        ) : null}
      </div>
    </div>
  );
};
