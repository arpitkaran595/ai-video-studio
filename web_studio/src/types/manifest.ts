/**
 * Canonical motion graphics input schema for Remotion compositions.
 * Designed to cleanly mirror edit decision manifests from the Python backend.
 */

export type WordCue = {
  word: string;
  startFrame: number;
  endFrame: number;
  probability?: number;
};

export type CaptionStyle = {
  fontFamily?: string;
  fontSize?: number;
  primaryColor?: string;
  highlightColor?: string;
  outlineColor?: string;
  outlineWidth?: number;
  position?: "bottom" | "center" | "top";
};

export type CaptionCue = {
  id: string;
  startFrame: number;
  endFrame: number;
  text: string;
  highlightWord?: string;
  words?: WordCue[];
  style?: CaptionStyle;
};

export type RemotionMediaRef = {
  mediaId: string;
  filePath: string;
  fileName: string;
  durationSeconds: number;
  durationFrames: number;
  hasVideo: boolean;
  hasAudio: boolean;
  width?: number;
  height?: number;
  fps?: number;
};

export type RemotionClipItem = {
  id: string;
  mediaId: string;
  sourceInFrame: number;
  sourceOutFrame: number;
  timelineStartFrame: number;
  timelineEndFrame: number;
  durationFrames: number;
  track: string;
  speed: number;
};

export type RemotionAudioItem = {
  id: string;
  mediaId: string;
  sourceInFrame: number;
  sourceOutFrame: number;
  timelineStartFrame: number;
  timelineEndFrame: number;
  durationFrames: number;
  track: string;
  gainDb: number;
};

export type RemotionCompositionSettings = {
  width: number;
  height: number;
  fps: number;
  durationInFrames: number;
  durationInSeconds: number;
};

export type RemotionManifest = {
  schemaVersion: string;
  planId: string;
  title: string;
  subtitle: string;
  brandTag: string;
  primaryColor: string;
  secondaryColor: string;
  durationInFrames?: number;
  settings: RemotionCompositionSettings;
  mediaReferences: Record<string, RemotionMediaRef>;
  clips: RemotionClipItem[];
  audioTracks: RemotionAudioItem[];
  captions: CaptionCue[];
  metadata?: Record<string, unknown>;
  [key: string]: unknown;
};

export type VerticalPromoProps = {
  title: string;
  subtitle: string;
  brandTag: string;
  primaryColor: string;
  secondaryColor: string;
  captions: CaptionCue[];
  durationInFrames?: number;
  settings?: RemotionCompositionSettings;
  mediaReferences?: Record<string, RemotionMediaRef>;
  clips?: RemotionClipItem[];
  audioTracks?: RemotionAudioItem[];
  [key: string]: unknown;
};

export const DEFAULT_PROMO_PROPS: VerticalPromoProps = {
  title: "AI VIDEO STUDIO",
  subtitle: "Decoupled NLE & Motion Engine",
  brandTag: "PHASE 2C.3 FOUNDATION",
  primaryColor: "#6366F1", // Indigo
  secondaryColor: "#EC4899", // Pink
  captions: [
    {
      id: "cue-1",
      startFrame: 90,
      endFrame: 150,
      text: "High-performance vertical video automation",
      highlightWord: "automation",
    },
    {
      id: "cue-2",
      startFrame: 160,
      endFrame: 230,
      text: "Quantized AI transcription with word-level sync",
      highlightWord: "word-level",
    },
    {
      id: "cue-3",
      startFrame: 240,
      endFrame: 310,
      text: "Native Premiere Pro and After Effects interchange",
      highlightWord: "interchange",
    },
    {
      id: "cue-4",
      startFrame: 315,
      endFrame: 355,
      text: "100% deterministic local CPU rendering",
      highlightWord: "deterministic",
    },
  ],
};
