import React from "react";
import { Composition } from "remotion";
import type { CalculateMetadataFunction } from "remotion";
import { StoicVideo } from "./compositions/StoicVideo";
import { DEFAULT_PALETTE } from "./types/schema";
import type { RemotionProductionProps } from "./types/schema";

const DEFAULT_LONG_PROPS: RemotionProductionProps = {
  productionId: "pilot_30s",
  pieceId: "largo",
  format: "16:9",
  language: "en",
  brandName: "WATCHFUL STOIC MIND",
  fps: 30,
  totalDurationInFrames: 900,
  palette: DEFAULT_PALETTE,
  audioMasterPath: "",
  scenes: [
    {
      id: "P01",
      fase: "hook",
      archetype: "hero_parallax",
      startFrame: 0,
      durationInFrames: 240,
      capitulo: "01. THE INVISIBLE TRAP",
      headline: "YOU ARE BEING TESTED EVERY DAY",
    },
    {
      id: "P02",
      fase: "ley",
      archetype: "tactic_diagram_svg",
      startFrame: 240,
      durationInFrames: 240,
      capitulo: "PSYCHOLOGICAL MECHANISM",
      headline: "HOW MANIPULATORS STEAL YOUR FRAME",
    },
    {
      id: "P03",
      fase: "ley",
      archetype: "machiavelli_stoic_duel",
      startFrame: 480,
      durationInFrames: 240,
      capitulo: "MACHIAVELLI VS STOICS",
      headline: "REACTION VS STRATEGIC SILENCE",
    },
    {
      id: "P04",
      fase: "cierre",
      archetype: "law_chapter_card",
      startFrame: 720,
      durationInFrames: 180,
      lawNumber: "RULE #1",
      headline: "NEVER REACT ON THEIR CLOCK",
      subheadline: "The four-second pause ends emotional leverage.",
    },
  ],
  captions: [],
};

const DEFAULT_SHORT_PROPS: RemotionProductionProps = {
  ...DEFAULT_LONG_PROPS,
  pieceId: "S1",
  format: "9:16",
};

const calculateLongMetadata: CalculateMetadataFunction<RemotionProductionProps> = ({
  props,
}) => {
  const fps = props.fps || 30;
  return {
    durationInFrames: Math.max(30, props.totalDurationInFrames || 900),
    fps,
    width: 1920,
    height: 1080,
    props: { ...props, format: "16:9" },
  };
};

const calculateShortMetadata: CalculateMetadataFunction<RemotionProductionProps> = ({
  props,
}) => {
  const fps = props.fps || 30;
  return {
    durationInFrames: Math.max(30, props.totalDurationInFrames || 900),
    fps,
    width: 1080,
    height: 1920,
    props: { ...props, format: "9:16" },
  };
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="StoicLong16x9"
        component={StoicVideo}
        durationInFrames={900}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={DEFAULT_LONG_PROPS}
        calculateMetadata={calculateLongMetadata}
      />
      <Composition
        id="StoicShort9x16"
        component={StoicVideo}
        durationInFrames={900}
        fps={30}
        width={1080}
        height={1920}
        defaultProps={DEFAULT_SHORT_PROPS}
        calculateMetadata={calculateShortMetadata}
      />
    </>
  );
};
