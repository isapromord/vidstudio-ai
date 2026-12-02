import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { FONTS } from "../lib/fonts";
import type { BrandPalette, SceneSpec } from "../types/schema";

interface SceneProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
}

export const HistoricalArchiveScene: React.FC<SceneProps> = ({
  scene,
  palette,
  format,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isVertical = format === "9:16";

  const year = scene.archive?.year || "1513 AD";
  const location = scene.archive?.location || "FLORENCE, ITALY";
  const subject = scene.archive?.subject || scene.headline;
  const note =
    scene.archive?.note ||
    scene.subheadline ||
    "Observed across five centuries of political and personal warfare.";

  const prog = interpolate(frame, [0, Math.round(0.6 * fps)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  return (
    <AbsoluteFill
      style={{
        padding: isVertical ? "280px 80px 470px 80px" : "96px 130px 210px 130px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
      }}
    >
      <div
        style={{
          borderLeft: `4px solid ${palette.gold}`,
          paddingLeft: isVertical ? 28 : 44,
          opacity: prog,
          translate: `${interpolate(prog, [0, 1], [-24, 0])}px 0px`,
        }}
      >
        {/* Archive date + location stamp */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 18,
            marginBottom: 18,
            flexWrap: "wrap",
          }}
        >
          <span
            style={{
              fontFamily: FONTS.display,
              fontSize: isVertical ? 40 : 44,
              fontWeight: 700,
              color: palette.gold,
              letterSpacing: "0.14em",
            }}
          >
            {year}
          </span>
          <span style={{ color: "#5C6470", fontSize: 28 }}>•</span>
          <span
            style={{
              fontFamily: FONTS.sans,
              fontSize: isVertical ? 24 : 24,
              letterSpacing: "0.24em",
              color: palette.cyan,
              textTransform: "uppercase",
            }}
          >
            {location}
          </span>
        </div>

        <div
          style={{
            fontFamily: FONTS.serif,
            fontSize: isVertical ? 58 : 66,
            fontWeight: 800,
            color: palette.white,
            lineHeight: 1.1,
            marginBottom: 26,
            maxWidth: isVertical ? 800 : 1320,
          }}
        >
          {subject}
        </div>

        <div
          style={{
            fontFamily: FONTS.sans,
            fontSize: isVertical ? 28 : 28,
            color: "#C5CDD8",
            lineHeight: 1.45,
            maxWidth: isVertical ? 780 : 1140,
            opacity: interpolate(
              frame,
              [Math.round(0.45 * fps), Math.round(0.95 * fps)],
              [0, 1],
              { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
            ),
          }}
        >
          {note}
        </div>
      </div>
    </AbsoluteFill>
  );
};
