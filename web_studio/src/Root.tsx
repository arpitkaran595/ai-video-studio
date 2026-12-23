import React from "react";
import { Composition, staticFile } from "remotion";
import { VerticalPromo } from "./compositions/VerticalPromo";
import { GlassTest } from "./compositions/GlassTest";
import { DiwaliVsIsro } from "./compositions/DiwaliVsIsro";
import { Thumba1963Rocket } from "./compositions/Thumba1963Rocket";
import { THUMBA_1963_CAPTIONS } from "./compositions/thumba_cues";
import { DEFAULT_PROMO_PROPS, CaptionCue } from "./types/manifest";

export const DIWALI_VS_ISRO_CAPTIONS_V3: CaptionCue[] = [
  {
    id: "cue_1",
    startFrame: 8,
    endFrame: 160,
    text: "क्या आप जानते हैं कि दिवाली का रॉकेट और इसरो का रॉकेट एक ही नियम पर काम करते हैं?",
    highlightWord: "नियम",
  },
  {
    id: "cue_2",
    startFrame: 175,
    endFrame: 355,
    text: "जी हां, न्यूटन का तीसरा नियम—हर क्रिया की बराबर और विपरीत प्रतिक्रिया होती है!",
    highlightWord: "प्रतिक्रिया",
  },
  {
    id: "cue_3",
    startFrame: 362,
    endFrame: 450,
    text: "दोनों गैस को नीचे फेंककर ऊपर उड़ते हैं।",
    highlightWord: "ऊपर",
  },
  {
    id: "cue_4",
    startFrame: 460,
    endFrame: 565,
    text: "दिवाली रॉकेट में सिर्फ तीन सेकंड का बारूद होता है,",
    highlightWord: "तीन",
  },
  {
    id: "cue_5",
    startFrame: 570,
    endFrame: 710,
    text: "जबकि इसरो का रॉकेट क्रायोजेनिक इंजन और लिक्विड फ्यूल से अंतरिक्ष तक जाता है।",
    highlightWord: "क्रायोजेनिक",
  },
  {
    id: "cue_6",
    startFrame: 720,
    endFrame: 880,
    text: "अगली बार रॉकेट छोड़ें, तो इसरो के वैज्ञानिकों को ज़रूर याद कीजिएगा!",
    highlightWord: "वैज्ञानिकों",
  },
];

export const Root: React.FC = () => {
  return (
    <>
      <Composition
        id="Thumba1963Rocket"
        component={Thumba1963Rocket}
        durationInFrames={685}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          captions: THUMBA_1963_CAPTIONS,
          audioPath: staticFile("thumba_narration.wav"),
          sceneBVideoPath: staticFile("scene_b_3d_render_v2.mp4"),
        }}
      />
      <Composition
        id="DiwaliVsIsro"
        component={DiwaliVsIsro}
        durationInFrames={900}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={{
          title: "दिवाली रॉकेट vs ISRO रॉकेट",
          subtitle: "एक ही नियम, दो अलग दुनिया!",
          launchVideoPath: staticFile("blender_rocket_launch.mp4"),
          heroImagePath: staticFile("blender_rocket_hero.png"),
          captions: DIWALI_VS_ISRO_CAPTIONS_V3,
        }}
      />
      <Composition
        id="GlassTest"
        component={GlassTest}
        durationInFrames={30}
        fps={30}
        width={1080}
        height={1920}
      />
      <Composition
        id="VerticalPromo"
        component={VerticalPromo}
        durationInFrames={360}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={DEFAULT_PROMO_PROPS}
      />
    </>
  );
};
