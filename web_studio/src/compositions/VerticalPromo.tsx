import React from "react";
import { AbsoluteFill } from "remotion";
import { Background } from "../components/Background";
import { TitleCard } from "../components/TitleCard";
import { KineticCaption } from "../components/KineticCaption";
import { VerticalPromoProps } from "../types/manifest";

export const VerticalPromo: React.FC<VerticalPromoProps> = ({
  title,
  subtitle,
  brandTag,
  primaryColor,
  secondaryColor,
  captions,
}) => {
  return (
    <AbsoluteFill>
      {/* 1. Procedural Dynamic Background */}
      <Background
        primaryColor={primaryColor}
        secondaryColor={secondaryColor}
      />

      {/* 2. Main Spring Title Card */}
      <TitleCard
        title={title}
        subtitle={subtitle}
        brandTag={brandTag}
        primaryColor={primaryColor}
      />

      {/* 3. Timed Kinetic Subtitle Cues */}
      <KineticCaption cues={captions} accentColor={secondaryColor} />
    </AbsoluteFill>
  );
};
