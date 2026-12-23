import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
  OffthreadVideo,
} from "remotion";
import { KineticCaption } from "../components/KineticCaption";
import { CaptionCue } from "../types/manifest";

export interface DiwaliVsIsroProps {
  launchVideoPath?: string;
  heroImagePath?: string;
  captions?: CaptionCue[];
  title?: string;
  subtitle?: string;
}

export const DiwaliVsIsro: React.FC<DiwaliVsIsroProps> = ({
  launchVideoPath = staticFile("blender_rocket_launch.mp4"),
  heroImagePath = staticFile("blender_rocket_hero.png"),
  captions = [],
  title = "दिवाली रॉकेट vs ISRO रॉकेट",
  subtitle = "एक ही नियम, दो अलग दुनिया!",
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();

  // Scene timing boundaries @ 30 FPS (Total: 900 frames / 30.00 seconds):
  // Scene 1: Hook & Title Entrance (0 - 165) -> 0.0s to 5.5s
  // Scene 2: 3D Rocket Launch & Physics (165 - 455) -> 5.5s to 15.17s
  // Scene 3: Sequential Engineering Comparison (455 - 715) -> 15.17s to 23.83s
  // Scene 4: Concise Outro & ISRO Salute (715 - 900) -> 23.83s to 30.0s

  // Global final fade-out at the tail (frames 885 to 900)
  const masterFade = interpolate(frame, [885, 900], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#050814",
        fontFamily: "'Segoe UI', 'Nirmala UI', system-ui, sans-serif",
        color: "#ffffff",
        overflow: "hidden",
        opacity: masterFade,
      }}
    >
      {/* Background Starfield / Cosmic Nebula Gradient */}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(circle at 50% 25%, #1e1b4b 0%, #0c0a1f 45%, #030712 100%)",
        }}
      />

      {/* Floating Space Dust / Star Specks */}
      <div style={{ position: "absolute", inset: 0, pointerEvents: "none" }}>
        {[...Array(24)].map((_, i) => {
          const speed = 0.4 + (i % 5) * 0.2;
          const yPos = ((frame * speed * 2 + i * 80) % height);
          const xPos = (i * 47) % width;
          const size = (i % 3) + 2;
          const opacity = 0.2 + (Math.sin(frame * 0.05 + i) + 1) * 0.25;
          return (
            <div
              key={i}
              style={{
                position: "absolute",
                top: yPos,
                left: xPos,
                width: size,
                height: size,
                borderRadius: "50%",
                backgroundColor: i % 2 === 0 ? "#fbbf24" : "#60a5fa",
                opacity,
                boxShadow: `0 0 8px ${i % 2 === 0 ? "#fbbf24" : "#60a5fa"}`,
              }}
            />
          );
        })}
      </div>

      {/* ======================================================== */}
      {/* --- SCENE 1: HOOK & DYNAMIC TITLE (0 - 165 frames) --- */}
      {/* ======================================================== */}
      {frame < 165 && (() => {
        const titleSpring = spring({
          frame,
          fps,
          config: { damping: 13, stiffness: 100, mass: 0.8 },
        });

        // Exit transition: zoom in slightly and wipe fade to launchpad
        const exitProgress = interpolate(frame, [145, 165], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
        const sceneScale = interpolate(exitProgress, [0, 1], [titleSpring, 1.15]);
        const sceneOpacity = interpolate(exitProgress, [0, 1], [1, 0]);

        return (
          <AbsoluteFill
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              padding: "0 60px",
              textAlign: "center",
              transform: `scale(${sceneScale})`,
              opacity: sceneOpacity,
            }}
          >
            {/* Category / Pill Badge */}
            <div
              style={{
                padding: "12px 32px",
                borderRadius: "50px",
                background: "rgba(249, 115, 22, 0.16)",
                border: "1.5px solid rgba(249, 115, 22, 0.5)",
                color: "#ff9838",
                fontSize: 26,
                fontWeight: 800,
                letterSpacing: "4px",
                textTransform: "uppercase",
                marginBottom: 36,
                boxShadow: "0 0 30px rgba(249, 115, 22, 0.25)",
              }}
            >
              PHYSICS EXPLAINER • 60-SEC SCIENCE
            </div>

            {/* Main Headline */}
            <h1
              style={{
                fontSize: 76,
                fontWeight: 900,
                lineHeight: 1.22,
                margin: "0 0 24px 0",
                background:
                  "linear-gradient(135deg, #ffffff 20%, #fed7aa 60%, #f97316 100%)",
                WebkitBackgroundClip: "text",
                WebkitTextFillColor: "transparent",
                filter: "drop-shadow(0 4px 16px rgba(249, 115, 22, 0.3))",
              }}
            >
              {title}
            </h1>

            {/* Subtitle */}
            <p
              style={{
                fontSize: 38,
                color: "#e2e8f0",
                margin: 0,
                fontWeight: 600,
                letterSpacing: "1px",
              }}
            >
              {subtitle}
            </p>

            {/* Dual Icon Callout */}
            <div
              style={{
                display: "flex",
                alignItems: "center",
                gap: 28,
                marginTop: 54,
              }}
            >
              <div
                style={{
                  padding: "14px 28px",
                  borderRadius: 20,
                  backgroundColor: "rgba(255, 255, 255, 0.06)",
                  border: "1px solid rgba(249, 115, 22, 0.3)",
                  fontSize: 24,
                  fontWeight: 700,
                  color: "#fb923c",
                }}
              >
                दिवाली रॉकेट (3s बर्न)
              </div>
              <span style={{ fontSize: 28, color: "#64748b", fontWeight: 800 }}>
                VS
              </span>
              <div
                style={{
                  padding: "14px 28px",
                  borderRadius: 20,
                  backgroundColor: "rgba(255, 255, 255, 0.06)",
                  border: "1px solid rgba(56, 189, 248, 0.3)",
                  fontSize: 24,
                  fontWeight: 700,
                  color: "#38bdf8",
                }}
              >
                ISRO LVM3 (ऑर्बिटल)
              </div>
            </div>
          </AbsoluteFill>
        );
      })()}

      {/* ====================================================================== */}
      {/* --- SCENE 2: 3D ROCKET LAUNCH & NEWTON'S 3RD LAW (165 - 455 frames) --- */}
      {/* ====================================================================== */}
      {frame >= 165 && frame < 455 && (() => {
        const sceneFrame = frame - 165;
        const entranceSpring = spring({
          frame: sceneFrame,
          fps,
          config: { damping: 14, stiffness: 90 },
        });

        // Loop the 90-frame Blender 3D render seamlessly across Scene 2
        const videoLocalFrame = sceneFrame % 90;

        // Dynamic camera thrust vibration
        const rumbleY = Math.sin(frame * 0.8) * 3;
        const rumbleX = Math.cos(frame * 0.9) * 2;

        return (
          <AbsoluteFill
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              opacity: entranceSpring,
            }}
          >
            {/* Active 3D Render Video Clip Layer */}
            <div
              style={{
                position: "absolute",
                inset: 0,
                transform: `translate(${rumbleX}px, ${rumbleY}px)`,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              <OffthreadVideo
                src={launchVideoPath}
                style={{
                  width: "100%",
                  height: "100%",
                  objectFit: "contain",
                }}
              />
            </div>

            {/* Top Physics HUD Banner */}
            <div
              style={{
                position: "absolute",
                top: 140,
                padding: "14px 34px",
                borderRadius: "40px",
                background: "rgba(15, 23, 42, 0.88)",
                border: "1.5px solid rgba(56, 189, 248, 0.6)",
                boxShadow: "0 8px 32px rgba(56, 189, 248, 0.25)",
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                gap: 6,
              }}
            >
              <div
                style={{
                  fontSize: 22,
                  fontWeight: 800,
                  color: "#38bdf8",
                  letterSpacing: "3px",
                  textTransform: "uppercase",
                }}
              >
                NEWTON'S 3RD LAW OF MOTION
              </div>
              <div
                style={{
                  fontSize: 28,
                  fontWeight: 700,
                  color: "#ffffff",
                }}
              >
                हर क्रिया की बराबर और विपरीत प्रतिक्रिया
              </div>
            </div>

            {/* Upward Force Vector (Thrust / Reaction) */}
            <div
              style={{
                position: "absolute",
                right: 90,
                top: 480,
                display: "flex",
                alignItems: "center",
                gap: 16,
                padding: "12px 24px",
                borderRadius: 20,
                backgroundColor: "rgba(34, 197, 94, 0.18)",
                border: "1.5px solid #22c55e",
                boxShadow: "0 0 20px rgba(34, 197, 94, 0.3)",
              }}
            >
              <span style={{ fontSize: 36, color: "#22c55e", fontWeight: 900 }}>
                ↑
              </span>
              <div>
                <div style={{ fontSize: 24, fontWeight: 800, color: "#22c55e" }}>
                  प्रतिक्रिया (REACTION)
                </div>
                <div style={{ fontSize: 18, color: "#cbd5e1" }}>
                  ऊपर की ओर थ्रस्ट फ़ोर्स
                </div>
              </div>
            </div>

            {/* Downward Force Vector (Exhaust / Action) */}
            <div
              style={{
                position: "absolute",
                left: 90,
                bottom: 440,
                display: "flex",
                alignItems: "center",
                gap: 16,
                padding: "12px 24px",
                borderRadius: 20,
                backgroundColor: "rgba(249, 115, 22, 0.18)",
                border: "1.5px solid #f97316",
                boxShadow: "0 0 20px rgba(249, 115, 22, 0.3)",
              }}
            >
              <span style={{ fontSize: 36, color: "#f97316", fontWeight: 900 }}>
                ↓
              </span>
              <div>
                <div style={{ fontSize: 24, fontWeight: 800, color: "#f97316" }}>
                  क्रिया (ACTION)
                </div>
                <div style={{ fontSize: 18, color: "#cbd5e1" }}>
                  नीचे निकलती गर्म गैस
                </div>
              </div>
            </div>
          </AbsoluteFill>
        );
      })()}

      {/* ================================================================================= */}
      {/* --- SCENE 3: SEQUENTIAL ENGINEERING COMPARISON (455 - 715 frames) --- */}
      {/* ================================================================================= */}
      {frame >= 455 && frame < 715 && (() => {
        const sceneFrame = frame - 455;

        // Step 1: Diwali Rocket takes stage (frame 455 - 570)
        const diwaliSpring = spring({
          frame: sceneFrame,
          fps,
          config: { damping: 14, stiffness: 90 },
        });

        // Step 2: ISRO Rocket enters at frame 570 (sceneFrame = 115)
        const isroEnterFrame = Math.max(0, sceneFrame - 115);
        const isroSpring = spring({
          frame: isroEnterFrame,
          fps,
          config: { damping: 14, stiffness: 90 },
        });

        // Sequential item pop-ins for Diwali (relative to sceneFrame)
        const diwaliItem1 = spring({ frame: Math.max(0, sceneFrame - 10), fps });
        const diwaliItem2 = spring({ frame: Math.max(0, sceneFrame - 40), fps });
        const diwaliItem3 = spring({ frame: Math.max(0, sceneFrame - 70), fps });

        // Sequential item pop-ins for ISRO (relative to sceneFrame - 115)
        const isroItem1 = spring({ frame: Math.max(0, isroEnterFrame - 10), fps });
        const isroItem2 = spring({ frame: Math.max(0, isroEnterFrame - 45), fps });
        const isroItem3 = spring({ frame: Math.max(0, isroEnterFrame - 80), fps });

        return (
          <AbsoluteFill
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "flex-start",
              padding: "130px 60px 0 60px",
            }}
          >
            {/* Header Badge */}
            <div
              style={{
                fontSize: 24,
                fontWeight: 800,
                color: "#38bdf8",
                letterSpacing: "4px",
                textTransform: "uppercase",
                marginBottom: 16,
              }}
            >
              ENGINEERING COMPARISON
            </div>

            <div
              style={{
                fontSize: 44,
                fontWeight: 900,
                color: "#ffffff",
                marginBottom: 44,
                textAlign: "center",
              }}
            >
              {sceneFrame < 115
                ? "चरण १: दिवाली रॉकेट की सीमाएं"
                : "चरण २: ISRO LVM3 का अंतरिक्ष सफर"}
            </div>

            {/* Comparison Cards Stack */}
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                gap: 32,
                width: "100%",
              }}
            >
              {/* CARD 1: DIWALI ROCKET */}
              <div
                style={{
                  padding: "32px 36px",
                  borderRadius: 24,
                  background:
                    sceneFrame < 115
                      ? "rgba(249, 115, 22, 0.14)"
                      : "rgba(255, 255, 255, 0.04)",
                  border: `2px solid ${
                    sceneFrame < 115
                      ? "rgba(249, 115, 22, 0.7)"
                      : "rgba(255, 255, 255, 0.12)"
                  }`,
                  borderLeft: "10px solid #f97316",
                  transform: `scale(${diwaliSpring})`,
                  boxShadow:
                    sceneFrame < 115
                      ? "0 12px 40px rgba(249, 115, 22, 0.25)"
                      : "none",
                  transition: "all 0.3s ease",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    marginBottom: 16,
                  }}
                >
                  <div
                    style={{
                      fontSize: 34,
                      fontWeight: 900,
                      color: "#f97316",
                    }}
                  >
                    दिवाली रॉकेट
                  </div>
                  <div
                    style={{
                      fontSize: 18,
                      fontWeight: 700,
                      padding: "6px 16px",
                      borderRadius: 12,
                      backgroundColor: "rgba(249, 115, 22, 0.2)",
                      color: "#fed7aa",
                    }}
                  >
                    SOLID GUNPOWDER
                  </div>
                </div>

                <div
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    gap: 12,
                  }}
                >
                  {/* Metric 1: Propellant */}
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 12,
                      fontSize: 26,
                      color: "#e2e8f0",
                      opacity: diwaliItem1,
                      transform: `translateX(${(1 - diwaliItem1) * 20}px)`,
                    }}
                  >
                    <span style={{ color: "#f97316" }}>•</span>
                    <span>
                      <strong>ईंधन:</strong> ठोस बारूद (चारकोल + सल्फर + नाइट्रेट)
                    </span>
                  </div>

                  {/* Metric 2: Burn Duration */}
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 12,
                      fontSize: 26,
                      color: "#e2e8f0",
                      opacity: diwaliItem2,
                      transform: `translateX(${(1 - diwaliItem2) * 20}px)`,
                    }}
                  >
                    <span style={{ color: "#f97316" }}>•</span>
                    <span>
                      <strong>बर्न टाइम:</strong> सिर्फ ३ सेकंड (एक बार जला तो नियंत्रण नहीं)
                    </span>
                  </div>

                  {/* Metric 3: Altitude */}
                  <div
                    style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 12,
                      fontSize: 26,
                      color: "#e2e8f0",
                      opacity: diwaliItem3,
                      transform: `translateX(${(1 - diwaliItem3) * 20}px)`,
                    }}
                  >
                    <span style={{ color: "#f97316" }}>•</span>
                    <span>
                      <strong>ऊंचाई:</strong> केवल १०० मीटर (वायुमंडल के भीतर)
                    </span>
                  </div>
                </div>
              </div>

              {/* CARD 2: ISRO LVM3 ROCKET */}
              {sceneFrame >= 115 && (
                <div
                  style={{
                    padding: "32px 36px",
                    borderRadius: 24,
                    background: "rgba(56, 189, 248, 0.14)",
                    border: "2px solid rgba(56, 189, 248, 0.7)",
                    borderLeft: "10px solid #38bdf8",
                    transform: `scale(${isroSpring})`,
                    boxShadow: "0 12px 40px rgba(56, 189, 248, 0.25)",
                  }}
                >
                  <div
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      marginBottom: 16,
                    }}
                  >
                    <div
                      style={{
                        fontSize: 34,
                        fontWeight: 900,
                        color: "#38bdf8",
                      }}
                    >
                      ISRO LVM3
                    </div>
                    <div
                      style={{
                        fontSize: 18,
                        fontWeight: 700,
                        padding: "6px 16px",
                        borderRadius: 12,
                        backgroundColor: "rgba(56, 189, 248, 0.2)",
                        color: "#bae6fd",
                      }}
                    >
                      CRYOGENIC ENGINE (-253°C)
                    </div>
                  </div>

                  <div
                    style={{
                      display: "flex",
                      flexDirection: "column",
                      gap: 12,
                    }}
                  >
                    {/* Metric 1: Engine & Fuel */}
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 12,
                        fontSize: 26,
                        color: "#e2e8f0",
                        opacity: isroItem1,
                        transform: `translateX(${(1 - isroItem1) * 20}px)`,
                      }}
                    >
                      <span style={{ color: "#38bdf8" }}>•</span>
                      <span>
                        <strong>इंजन:</strong> क्रायोजेनिक (लिक्विड हाइड्रोजन + ऑक्सीजन)
                      </span>
                    </div>

                    {/* Metric 2: Multi-stage */}
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 12,
                        fontSize: 26,
                        color: "#e2e8f0",
                        opacity: isroItem2,
                        transform: `translateX(${(1 - isroItem2) * 20}px)`,
                      }}
                    >
                      <span style={{ color: "#38bdf8" }}>•</span>
                      <span>
                        <strong>नियंत्रण:</strong> मल्टीपल स्टेजेस और कंप्यूटर गाइडेंस
                      </span>
                    </div>

                    {/* Metric 3: Destination */}
                    <div
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 12,
                        fontSize: 26,
                        color: "#e2e8f0",
                        opacity: isroItem3,
                        transform: `translateX(${(1 - isroItem3) * 20}px)`,
                      }}
                    >
                      <span style={{ color: "#38bdf8" }}>•</span>
                      <span>
                        <strong>गंतव्य:</strong> अंतरिक्ष कक्षा (२८,००० किमी/घंटा रफ्तार)
                      </span>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </AbsoluteFill>
        );
      })()}

      {/* ========================================================================= */}
      {/* --- SCENE 4: CONCISE OUTRO & SALUTE TO ISRO (715 - 900 frames) --- */}
      {/* ========================================================================= */}
      {frame >= 715 && (() => {
        const outroFrame = frame - 715;
        const outroSpring = spring({
          frame: outroFrame,
          fps,
          config: { damping: 14, stiffness: 85 },
        });

        return (
          <AbsoluteFill
            style={{
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
              textAlign: "center",
              padding: "0 60px",
              transform: `scale(${outroSpring})`,
            }}
          >
            {/* Custom Indian Tricolor Badge (SVG Emblem - Zero Stray "IN" Text!) */}
            <div
              style={{
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
                width: 120,
                height: 80,
                borderRadius: 16,
                boxShadow: "0 8px 30px rgba(0, 0, 0, 0.5)",
                overflow: "hidden",
                marginBottom: 36,
                border: "2px solid rgba(255, 255, 255, 0.3)",
              }}
            >
              <div
                style={{
                  display: "flex",
                  flexDirection: "column",
                  width: "100%",
                  height: "100%",
                }}
              >
                {/* Saffron band */}
                <div style={{ flex: 1, backgroundColor: "#FF9933" }} />
                {/* White band with Ashoka Chakra Wheel */}
                <div
                  style={{
                    flex: 1,
                    backgroundColor: "#FFFFFF",
                    display: "flex",
                    alignItems: "center",
                    justifyContent: "center",
                  }}
                >
                  <svg width="24" height="24" viewBox="0 0 24 24">
                    <circle
                      cx="12"
                      cy="12"
                      r="9"
                      fill="none"
                      stroke="#000080"
                      strokeWidth="1.5"
                    />
                    <circle cx="12" cy="12" r="2" fill="#000080" />
                    {[...Array(12)].map((_, idx) => (
                      <line
                        key={idx}
                        x1="12"
                        y1="12"
                        x2={12 + 9 * Math.cos((idx * Math.PI) / 6)}
                        y2={12 + 9 * Math.sin((idx * Math.PI) / 6)}
                        stroke="#000080"
                        strokeWidth="0.8"
                      />
                    ))}
                  </svg>
                </div>
                {/* Green band */}
                <div style={{ flex: 1, backgroundColor: "#138808" }} />
              </div>
            </div>

            {/* Salutation Title */}
            <div
              style={{
                fontSize: 68,
                fontWeight: 900,
                background:
                  "linear-gradient(135deg, #f97316 0%, #ffffff 50%, #22c55e 100%)",
                WebkitBackgroundClip: "text",
                WebkitTextFillColor: "transparent",
                marginBottom: 24,
                letterSpacing: "1px",
              }}
            >
              SALUTE TO ISRO
            </div>

            {/* Tribute Text (Devanagari, 100% clean, no emoji) */}
            <div
              style={{
                fontSize: 38,
                color: "#f8fafc",
                fontWeight: 700,
                maxWidth: 860,
                lineHeight: 1.4,
                marginBottom: 40,
              }}
            >
              अंतरिक्ष अनुसंधान केंद्र के वैज्ञानिकों को नमन!
            </div>

            {/* Studio Watermark & Call to Action */}
            <div
              style={{
                fontSize: 22,
                color: "#94a3b8",
                fontWeight: 600,
                letterSpacing: "2px",
                textTransform: "uppercase",
              }}
            >
              OpenMONTAGE Autonomous Studio
            </div>
          </AbsoluteFill>
        );
      })()}

      {/* ============================================================= */}
      {/* --- KINETIC SUBTITLES / CAPTIONS OVERLAY (Always active!) --- */}
      {/* ============================================================= */}
      {captions.length > 0 && (
        <KineticCaption cues={captions} accentColor="#f97316" />
      )}
    </AbsoluteFill>
  );
};
