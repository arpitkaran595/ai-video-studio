import React from "react";
import {
  AbsoluteFill,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
  OffthreadVideo,
  Audio,
  Easing,
  Sequence,
} from "remotion";

export interface WordToken {
  word: string;
  start: number;
  end: number;
  startFrame: number;
  endFrame: number;
}

export interface SubtitleCue {
  id: string;
  startFrame: number;
  endFrame: number;
  text: string;
  words: WordToken[];
}

export interface Thumba1963RocketProps {
  captions?: SubtitleCue[];
  audioPath?: string;
  sceneBVideoPath?: string;
}

export const Thumba1963Rocket: React.FC<Thumba1963RocketProps> = ({
  captions = [],
  audioPath = staticFile("thumba_narration.wav"),
  sceneBVideoPath = staticFile("scene_b_3d_render_v2.mp4"),
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // -------------------------------------------------------------
  // Timeline Boundaries @ 30 FPS (Total: 685 frames / 22.83s):
  // Scene A: 0 to 228 (0.0s – 7.6s) -> Editorial 2.5D Archival Parallax
  // Scene B: 228 to 462 (7.6s – 15.4s) -> High-Quality 3D Beach Launch Rail
  // Scene C: 462 to 685 (15.4s – 22.83s) -> Character-Driven Animation & Triumph
  // -------------------------------------------------------------

  const isSceneA = frame < 228;
  const isSceneB = frame >= 228 && frame < 462;
  const isSceneC = frame >= 462;

  // Scene transition fades
  const sceneAToBFade = interpolate(frame, [222, 228], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const sceneBToCFade = interpolate(frame, [458, 462], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const masterOutroFade = interpolate(frame, [675, 685], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // =============================================================
  // SCENE A: Editorial 2.5D Archival Parallax & Annotations
  // =============================================================
  // Layer 1: Deep Map Parallax (moves slowly left)
  const mapTranslateX = interpolate(frame, [0, 228], [0, -65], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Layer 2: Church & Bicycle Plate Entrance (spring glide from left)
  const plateEntrance = spring({
    frame,
    fps,
    config: { mass: 1.2, stiffness: 120, damping: 16 },
  });
  const plateTranslateX = interpolate(plateEntrance, [0, 1], [-180, 0]) - frame * 0.12;

  // Layer 3: Technical Annotations & Callout Lines (draws at frame 25)
  const lineDrawProgress = interpolate(frame, [25, 55], [0, 1], {
    easing: Easing.bezier(0.16, 1, 0.3, 1),
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // =============================================================
  // SCENE B: High-Quality 3D Environment Overlays
  // =============================================================
  // Frame relative to Scene B start
  const sceneBFrame = Math.max(0, frame - 228);
  const hudBadgeEntrance = spring({
    frame: sceneBFrame,
    fps,
    config: { mass: 0.8, stiffness: 220, damping: 14 },
  });

  // =============================================================
  // SCENE C: Character-Driven Animation & Physical Dynamics
  // =============================================================
  const sceneCFrame = Math.max(0, frame - 462);

  // Character Animation Phases:
  // Phase 1 (0 to 75 / frames 462 to 537): Anticipation (tense lean, breathing, hand trembling above lever)
  // Phase 2 (75 to 105 / frames 537 to 567): Lever Slam (squash, arm down, mechanical lever snap)
  // Phase 3 (105 to 223 / frames 567 to 685): Exhaust Flash & Double Fist Victory Celebration!

  const isAnticipation = sceneCFrame < 75;
  const isLeverThrow = sceneCFrame >= 75 && sceneCFrame < 105;
  const isTriumph = sceneCFrame >= 105;

  // Torso squash and stretch
  let charScaleY = 1.0;
  let charTranslateY = 0;
  let charRotate = -3; // slight forward lean
  let armRightAngle = 20; // hovering above switch
  let armLeftAngle = -15;
  let switchAngle = -30; // switch in OFF position (upwards)
  let flashOpacity = 0.0;
  let windowRocketY = 320;

  if (isAnticipation) {
    // Subtle breathing + tense hand tremble
    charTranslateY = Math.sin(sceneCFrame * 0.18) * 3;
    armRightAngle = 22 + Math.sin(sceneCFrame * 0.4) * 4;
  } else if (isLeverThrow) {
    // Squash down and arm drives downward
    const throwProgress = interpolate(sceneCFrame, [75, 88], [0, 1], {
      easing: Easing.bezier(0.05, 0.9, 0.1, 1),
      extrapolateRight: "clamp",
    });
    charScaleY = interpolate(throwProgress, [0, 0.6, 1], [1.0, 0.91, 1.02]);
    charTranslateY = interpolate(throwProgress, [0, 0.5, 1], [0, 18, 4]);
    armRightAngle = interpolate(throwProgress, [0, 1], [22, -45]);
    switchAngle = interpolate(throwProgress, [0.4, 1], [-30, 35]); // slammed down!
  } else {
    // Triumphant Celebration!
    switchAngle = 35; // locked down
    const triumphProgress = spring({
      frame: sceneCFrame - 105,
      fps,
      config: { mass: 1.0, stiffness: 180, damping: 12 },
    });
    // Chest expands upwards (stretch)
    charScaleY = interpolate(triumphProgress, [0, 1], [0.95, 1.08]);
    charTranslateY = interpolate(triumphProgress, [0, 1], [4, -35]);
    charRotate = interpolate(triumphProgress, [0, 1], [-3, 4]); // head throws back in joy!
    // Both arms raise in victory!
    armRightAngle = interpolate(triumphProgress, [0, 1], [-45, 135]);
    armLeftAngle = interpolate(triumphProgress, [0, 1], [-15, -135]);

    // Blinding rocket flame reflection washing over bunker
    flashOpacity = interpolate(sceneCFrame, [105, 125, 223], [0, 0.85, 0.4], {
      extrapolateRight: "clamp",
    });
    // Rocket streaks upward through the window
    windowRocketY = interpolate(sceneCFrame, [105, 223], [320, -140], {
      extrapolateRight: "clamp",
    });
  }

  // Find active subtitle cue
  const activeCue = captions.find(
    (c) => frame >= c.startFrame && frame < c.endFrame
  );

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#000000",
        fontFamily: "'Inter', 'Segoe UI', system-ui, sans-serif",
        color: "#ffffff",
        overflow: "hidden",
        opacity: masterOutroFade,
      }}
    >
      {/* ------------------------------------------------------------- */}
      {/* SCENE A: Editorial 2.5D Archival Parallax                      */}
      {/* ------------------------------------------------------------- */}
      {isSceneA && (
        <AbsoluteFill style={{ opacity: sceneAToBFade }}>
          {/* Base Parchment Texture & Subtle Vignette */}
          <AbsoluteFill style={{ backgroundColor: "#F4EFEA" }} />

          {/* Layer 1: Archival Kerala Maritime Map (Deep Background Parallax) */}
          <div
            style={{
              position: "absolute",
              top: 0,
              left: 0,
              width: 1080,
              height: 1920,
              transform: `translateX(${mapTranslateX}px) scale(1.06)`,
              opacity: 0.82,
            }}
          >
            <img
              src={staticFile("thumba_map_archive.svg")}
              alt="Thumba Maritime Map"
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          </div>

          {/* Layer 2: Midground Church & Bicycle Plate */}
          <div
            style={{
              position: "absolute",
              top: 360,
              left: 60,
              width: 960,
              height: 1200,
              transform: `translateX(${plateTranslateX}px)`,
              filter: "drop-shadow(0 14px 28px rgba(43, 36, 30, 0.22))",
            }}
          >
            <img
              src={staticFile("thumba_church_bicycle.svg")}
              alt="Thumba Church and Rocket on Bicycle"
              style={{ width: "100%", height: "100%", objectFit: "contain" }}
            />
          </div>

          {/* Layer 3: Foreground Animated Callouts & Hairline Leader Lines */}
          <div
            style={{
              position: "absolute",
              top: 140,
              left: 70,
              right: 70,
              opacity: lineDrawProgress,
            }}
          >
            {/* Top Archival Header Card */}
            <div
              style={{
                background: "rgba(244, 239, 234, 0.95)",
                border: "2px solid #2B241E",
                borderRadius: 8,
                padding: "16px 24px",
                boxShadow: "0 6px 16px rgba(43, 36, 30, 0.15)",
                display: "inline-block",
              }}
            >
              <div
                style={{
                  fontFamily: "Georgia, serif",
                  fontSize: 18,
                  fontWeight: "bold",
                  letterSpacing: "0.2em",
                  color: "#C5A059",
                  textTransform: "uppercase",
                }}
              >
                TERLS • Kerala Coast
              </div>
              <div
                style={{
                  fontFamily: "Georgia, serif",
                  fontSize: 42,
                  fontWeight: 900,
                  color: "#1A1715",
                  marginTop: 4,
                  lineHeight: 1.1,
                }}
              >
                21 NOVEMBER 1963
              </div>
              <div
                style={{
                  fontFamily: "Courier, monospace",
                  fontSize: 19,
                  fontWeight: "bold",
                  color: "#524334",
                  marginTop: 6,
                }}
              >
                St. Mary Magdalene Church • Thumba Beach
              </div>
            </div>

            {/* Hairline Technical Drafting Callout Line to Bicycle */}
            <svg
              width="500"
              height="260"
              style={{ position: "absolute", top: 120, left: 160 }}
            >
              <path
                d="M 20 20 L 220 20 L 320 200"
                fill="none"
                stroke="#C5A059"
                strokeWidth="2.5"
                strokeDasharray="400"
                strokeDashoffset={interpolate(lineDrawProgress, [0, 1], [400, 0])}
              />
              <circle cx="320" cy="200" r="5" fill="#2B241E" />
            </svg>
          </div>
        </AbsoluteFill>
      )}

      {/* ------------------------------------------------------------- */}
      {/* SCENE B: High-Quality 3D Beach Launch Rail (Blender Render)   */}
      {/* ------------------------------------------------------------- */}
      {isSceneB && (
        <AbsoluteFill style={{ opacity: sceneBToCFade }}>
          {/* 3D Video Render from Blender */}
          <Sequence from={228} durationInFrames={234}>
            <OffthreadVideo
              src={sceneBVideoPath}
              muted
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          </Sequence>

          {/* Top Technical Telemetry HUD Badge */}
          <div
            style={{
              position: "absolute",
              top: 140,
              left: 60,
              right: 60,
              transform: `translateY(${interpolate(hudBadgeEntrance, [0, 1], [-40, 0])}px)`,
              opacity: hudBadgeEntrance,
            }}
          >
            <div
              style={{
                background: "rgba(10, 12, 18, 0.82)",
                backdropFilter: "blur(12px)",
                border: "1px solid rgba(255, 255, 255, 0.15)",
                borderLeft: "6px solid #FF9900",
                borderRadius: 10,
                padding: "16px 22px",
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
              }}
            >
              <div>
                <div
                  style={{
                    fontSize: 16,
                    fontWeight: 800,
                    letterSpacing: "0.15em",
                    color: "#00D4FF",
                    textTransform: "uppercase",
                  }}
                >
                  Arabian Sea Shore • Thumba Launch Rail
                </div>
                <div
                  style={{
                    fontSize: 34,
                    fontWeight: 900,
                    color: "#FFFFFF",
                    marginTop: 2,
                  }}
                >
                  NIKE-APACHE SOUNDING ROCKET
                </div>
              </div>
              <div
                style={{
                  fontFamily: "Courier, monospace",
                  fontSize: 18,
                  fontWeight: "bold",
                  color: "#FFD700",
                  textAlign: "right",
                }}
              >
                STAGE 01 & 02
                <br />
                ARMED & PRESSURIZED
              </div>
            </div>
          </div>
        </AbsoluteFill>
      )}

      {/* ------------------------------------------------------------- */}
      {/* SCENE C: Character-Driven Animation & Triumphant Climax       */}
      {/* ------------------------------------------------------------- */}
      {isSceneC && (
        <AbsoluteFill>
          {/* Bunker Console Background */}
          <div
            style={{
              position: "absolute",
              inset: 0,
              width: "100%",
              height: "100%",
            }}
          >
            <img
              src={staticFile("bunker_console.svg")}
              alt="Bunker Console"
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          </div>

          {/* Observation Window Outside Rocket Launch Trail */}
          <div
            style={{
              position: "absolute",
              top: 272,
              left: 632,
              width: 376,
              height: 456,
              overflow: "hidden",
              pointerEvents: "none",
            }}
          >
            {/* Rocket Exhaust Streak rising in window */}
            {isTriumph && (
              <div
                style={{
                  position: "absolute",
                  bottom: -windowRocketY,
                  left: "48%",
                  transform: "translateX(-50%)",
                  display: "flex",
                  flexDirection: "column",
                  alignItems: "center",
                }}
              >
                {/* Glowing Rocket Point */}
                <div
                  style={{
                    width: 14,
                    height: 24,
                    borderRadius: 8,
                    background: "#FFFFFF",
                    boxShadow: "0 0 20px 8px #FF9900, 0 0 40px 16px #FF4400",
                  }}
                />
                {/* Smoke & Flame Plume */}
                <div
                  style={{
                    width: 24,
                    height: 380,
                    background:
                      "linear-gradient(to bottom, #FFE600 0%, #FF6600 40%, rgba(180, 180, 180, 0.4) 80%, transparent 100%)",
                    filter: "blur(3px)",
                    borderRadius: 12,
                  }}
                />
              </div>
            )}
          </div>

          {/* Warm Flame Flash Overlay illuminating entire bunker */}
          <div
            style={{
              position: "absolute",
              inset: 0,
              background:
                "radial-gradient(circle at 75% 35%, rgba(255, 140, 0, 0.6) 0%, rgba(255, 60, 0, 0.25) 50%, transparent 80%)",
              opacity: flashOpacity,
              mixBlendMode: "screen",
              pointerEvents: "none",
            }}
          />

          {/* Stylized Scientist Character Rig */}
          <div
            style={{
              position: "absolute",
              left: 140,
              top: 600,
              width: 500,
              height: 600,
              transformOrigin: "bottom center",
              transform: `translateY(${charTranslateY}px) scaleY(${charScaleY}) rotate(${charRotate}deg)`,
            }}
          >
            <svg viewBox="0 0 500 600" width="500" height="600">
              {/* Torso in White Cotton Lab Coat / Shirt */}
              <path
                d="M 180 340 L 195 180 L 305 180 L 320 340 Z"
                fill="#F3F4F6"
                stroke="#111827"
                strokeWidth="6"
              />
              <line
                x1="250"
                y1="180"
                x2="250"
                y2="340"
                stroke="#9CA3AF"
                strokeWidth="3"
              />

              {/* Scientist Head & Expressive Face */}
              <g transform="translate(250, 110)">
                {/* Head */}
                <ellipse
                  cx="0"
                  cy="0"
                  rx="48"
                  ry="56"
                  fill="#C99870"
                  stroke="#111827"
                  strokeWidth="5"
                />
                {/* 1960s Side-Parted Hair */}
                <path
                  d="M -50 -10 Q -52 -56 0 -58 Q 52 -56 50 -10 Q 30 -40 -10 -40 Z"
                  fill="#111827"
                />

                {/* Eyes & Eyebrows */}
                {isAnticipation ? (
                  
                  <g>
                    {/* Furrowed Brows */}
                    <line
                      x1="-32"
                      y1="-18"
                      x2="-10"
                      y2="-12"
                      stroke="#111827"
                      strokeWidth="5"
                      strokeLinecap="round"
                    />
                    <line
                      x1="32"
                      y1="-18"
                      x2="10"
                      y2="-12"
                      stroke="#111827"
                      strokeWidth="5"
                      strokeLinecap="round"
                    />
                    {/* Focused Narrowed Eyes */}
                    <ellipse cx="-20" cy="-6" rx="6" ry="4" fill="#111827" />
                    <ellipse cx="20" cy="-6" rx="6" ry="4" fill="#111827" />
                    {/* Tense Set Mouth */}
                    <line
                      x1="-14"
                      y1="25"
                      x2="14"
                      y2="25"
                      stroke="#111827"
                      strokeWidth="4"
                      strokeLinecap="round"
                    />
                  </g>
                ) : (
                  
                  <g>
                    {/* Raised Joyous Brows */}
                    <path
                      d="M -34 -26 Q -20 -36 -6 -26"
                      fill="none"
                      stroke="#111827"
                      strokeWidth="5"
                      strokeLinecap="round"
                    />
                    <path
                      d="M 34 -26 Q 20 -36 6 -26"
                      fill="none"
                      stroke="#111827"
                      strokeWidth="5"
                      strokeLinecap="round"
                    />
                    {/* Wide Joyful Eyes */}
                    <circle cx="-20" cy="-10" r="10" fill="#FFFFFF" stroke="#111827" strokeWidth="3" />
                    <circle cx="-20" cy="-10" r="5" fill="#111827" />
                    <circle cx="20" cy="-10" r="10" fill="#FFFFFF" stroke="#111827" strokeWidth="3" />
                    <circle cx="20" cy="-10" r="5" fill="#111827" />
                    {/* Open Shouting Mouth in Victory */}
                    <path
                      d="M -18 16 Q 0 42 18 16 Z"
                      fill="#881337"
                      stroke="#111827"
                      strokeWidth="4"
                    />
                  </g>
                )}
              </g>

              {/* Left Arm (Reaching up in victory during triumph) */}
              <g
                transform={`translate(195, 200) rotate(${armLeftAngle})`}
                style={{ transformOrigin: "top right" }}
              >
                <path
                  d="M 0 0 L -45 90 L -70 160"
                  fill="none"
                  stroke="#F3F4F6"
                  strokeWidth="24"
                  strokeLinecap="round"
                />
                <circle cx="-72" cy="165" r="16" fill="#C99870" />
              </g>

              {/* Right Arm (Operating the switch or fist-pumping in victory) */}
              <g
                transform={`translate(305, 200) rotate(${armRightAngle})`}
                style={{ transformOrigin: "top left" }}
              >
                <path
                  d="M 0 0 L 55 90 L 80 170"
                  fill="none"
                  stroke="#F3F4F6"
                  strokeWidth="24"
                  strokeLinecap="round"
                />
                <circle cx="82" cy="175" r="16" fill="#C99870" />
              </g>
            </svg>
          </div>

          {/* Interactive Red Knife Switch on Console Desk */}
          <div
            style={{
              position: "absolute",
              left: 490,
              top: 1180,
              width: 100,
              height: 140,
            }}
          >
            <svg viewBox="0 0 100 140" width="100" height="140">
              {/* Switch Base */}
              <rect
                x="20"
                y="60"
                width="60"
                height="70"
                rx="6"
                fill="#1F2937"
                stroke="#374151"
                strokeWidth="4"
              />
              {/* Pivot Lug */}
              <circle cx="50" cy="100" r="10" fill="#D97706" />
              {/* Knife Blade / Lever */}
              <g
                transform={`translate(50, 100) rotate(${switchAngle})`}
                style={{ transformOrigin: "center" }}
              >
                <rect
                  x="-6"
                  y="-75"
                  width="12"
                  height="75"
                  rx="4"
                  fill="#EF4444"
                  stroke="#B91C1C"
                  strokeWidth="3"
                />
                {/* Insulated Red Handle Knob */}
                <circle cx="0" cy="-75" r="14" fill="#DC2626" stroke="#991B1B" strokeWidth="3" />
              </g>
            </svg>
          </div>
        </AbsoluteFill>
      )}

      {/* ------------------------------------------------------------- */}
      {/* V1.1 ADAPTIVE SUBTITLE ENGINE OVERLAY                          */}
      {/* ------------------------------------------------------------- */}
      {activeCue && (
        <div
          style={{
            position: "absolute",
            left: "50%",
            transform: "translateX(-50%)",
            top: "72%",
            zIndex: 100,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            gap: 12,
            padding: isSceneB ? "12px 24px" : isSceneA ? "8px 16px" : "8px 20px",
            background: isSceneB
              ? "rgba(14, 16, 20, 0.78)"
              : isSceneA
              ? "transparent"
              : "rgba(0, 0, 0, 0.65)",
            backdropFilter: isSceneB ? "blur(10px)" : "none",
            borderRadius: isSceneB ? 14 : 8,
            borderBottom: isSceneA ? "3px solid #C5A059" : "none",
            boxShadow: isSceneB ? "0 8px 24px rgba(0, 0, 0, 0.4)" : "none",
          }}
        >
          {activeCue.words.map((w, idx) => {
            const isWordActive =
              frame >= w.startFrame && frame < w.endFrame;

            return (
              <span
                key={idx}
                style={{
                  fontFamily: isSceneA
                    ? "Playfair Display, Georgia, serif"
                    : "Poppins, 'Segoe UI', sans-serif",
                  fontSize: 44,
                  fontWeight: 900,
                  textTransform: "uppercase",
                  letterSpacing: isSceneA ? "0.02em" : "-0.01em",
                  color: isWordActive
                    ? "#FFD700"
                    : isSceneA
                    ? "#2B241E"
                    : "#FFFFFF",
                  transform: isWordActive ? "scale(1.08)" : "scale(1.0)",
                  transition: "transform 0.08s ease-out, color 0.08s ease-out",
                  textShadow:
                    isSceneA
                      ? "none"
                      : "0 2px 8px rgba(0, 0, 0, 0.9), 0 0 2px #000000",
                }}
              >
                {w.word}
              </span>
            );
          })}
        </div>
      )}

      {/* Synchronized Voiceover Audio Track */}
      <Audio src={audioPath} />
    </AbsoluteFill>
  );
};
