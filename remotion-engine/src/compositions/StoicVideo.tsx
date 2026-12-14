import React from "react";
import { AbsoluteFill, Img, Sequence, staticFile } from "remotion";
import { AmbientBackdrop } from "../components/AmbientBackdrop";
import { AudioLayer } from "../components/AudioLayer";
import { DossierHud } from "../components/DossierHud";
import { StoicCaptions } from "../components/StoicCaptions";
import { SceneRouter } from "../scenes/SceneRouter";
import type { RemotionProductionProps } from "../types/schema";

export const StoicVideo: React.FC<RemotionProductionProps> = (props) => {
  const {
    palette,
    format,
    brandName,
    audioMasterPath,
    shortCoverPath,
    scenes,
    captions,
    language,
  } = props;

  const cutFrames = scenes.map((s) => s.startFrame);

  return (
    <AbsoluteFill style={{ backgroundColor: "#000000" }}>
      <AmbientBackdrop palette={palette} accent="gold" />

      {/* Sequential Hybrid Scenes */}
      {scenes.map((scene) => (
        <Sequence
          key={scene.id}
          from={scene.startFrame}
          durationInFrames={Math.max(1, scene.durationInFrames)}
          name={`${scene.id}_${scene.archetype}`}
        >
          <SceneRouter
            scene={scene}
            palette={palette}
            format={format}
            brandName={brandName}
            language={language}
          />
        </Sequence>
      ))}

      {/* Persistent Dossier HUD + SMPTE Timecode + Cut Glitch (Bradikinin 3.45M signature) */}
      <DossierHud brandName={brandName} format={format} cutFrames={cutFrames} />

      {/* Floating Boxless Word-Level Captions */}
      <StoicCaptions captions={captions} palette={palette} format={format} />

      {/* Mastered -14 LUFS Audio Track (ElevenLabs/Edge Voice + Dark Music + SFX) */}
      <AudioLayer audioMasterPath={audioMasterPath} />
      {/* Frame 0 cover for 9:16 Shorts: last child so it paints above scenes and captions */}
      {format === "9:16" && shortCoverPath ? (
        <Sequence from={0} durationInFrames={2} name="ShortCoverFrame0">
          <AbsoluteFill>
            <Img
              src={staticFile(shortCoverPath)}
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          </AbsoluteFill>
        </Sequence>
      ) : null}

    </AbsoluteFill>
  );
};
