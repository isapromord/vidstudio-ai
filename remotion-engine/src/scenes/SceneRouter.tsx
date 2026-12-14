import React from "react";
import type { BrandPalette, SceneSpec } from "../types/schema";
import { DataInsightScene } from "./DataInsightScene";
import { HeroParallaxScene } from "./HeroParallaxScene";
import { IllustrationScene } from "./IllustrationScene";
import { HistoricalArchiveScene } from "./HistoricalArchiveScene";
import { KineticQuoteScene } from "./KineticQuoteScene";
import { LawChapterCardScene } from "./LawChapterCardScene";
import { MachiavelliStoicDuelScene } from "./MachiavelliStoicDuelScene";
import { PsychologicalScaleScene } from "./PsychologicalScaleScene";
import { StoicCommandCTAScene } from "./StoicCommandCTAScene";
import { TacticDiagramSVGScene } from "./TacticDiagramSVGScene";
import { WeakVsStoicMatrixScene } from "./WeakVsStoicMatrixScene";

interface SceneRouterProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
  brandName: string;
  language?: "en" | "es";
}

export const SceneRouter: React.FC<SceneRouterProps> = ({
  scene,
  palette,
  format,
  brandName,
  language = "en",
}) => {
  switch (scene.archetype) {
    case "illustration":
      return <IllustrationScene scene={scene} palette={palette} format={format} />;
    case "hero_parallax":
      return <HeroParallaxScene scene={scene} palette={palette} format={format} language={language} />;
    case "machiavelli_stoic_duel":
      return <MachiavelliStoicDuelScene scene={scene} palette={palette} format={format} />;
    case "tactic_diagram_svg":
      return <TacticDiagramSVGScene scene={scene} palette={palette} format={format} />;
    case "kinetic_quote":
      return <KineticQuoteScene scene={scene} palette={palette} format={format} />;
    case "weak_vs_stoic_matrix":
      return <WeakVsStoicMatrixScene scene={scene} palette={palette} format={format} />;
    case "law_chapter_card":
      return <LawChapterCardScene scene={scene} palette={palette} format={format} language={language} />;
    case "psychological_scale":
      return <PsychologicalScaleScene scene={scene} palette={palette} format={format} />;
    case "historical_archive":
      return <HistoricalArchiveScene scene={scene} palette={palette} format={format} />;
    case "data_insight":
      return <DataInsightScene scene={scene} palette={palette} format={format} />;
    case "stoic_command_cta":
      return (
        <StoicCommandCTAScene
          scene={scene}
          palette={palette}
          format={format}
          brandName={brandName}
        />
      );
    default:
      return <HeroParallaxScene scene={scene} palette={palette} format={format} language={language} />;
  }
};
