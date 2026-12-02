import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { FONTS } from "../lib/fonts";
import type { BrandPalette, SceneSpec } from "../types/schema";

interface SceneProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
  brandName: string;
}

export const StoicCommandCTAScene: React.FC<SceneProps> = ({
  scene,
  palette,
  format,
  brandName,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isVertical = format === "9:16";

  const prog = interpolate(frame, [0, Math.round(0.6 * fps)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  return (
    <AbsoluteFill
      style={{
        padding: isVertical ? "290px 80px 470px 80px" : "100px 140px 210px 140px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        alignItems: "center",
        textAlign: "center",
        opacity: prog,
      }}
    >
      <div
        style={{
          fontFamily: FONTS.sans,
          fontSize: 20,
          letterSpacing: "0.3em",
          color: palette.gold,
          textTransform: "uppercase",
          marginBottom: 22,
        }}
      >
        {brandName}
      </div>

      <div
        style={{
          fontFamily: FONTS.serif,
          fontSize: isVertical ? 60 : 68,
          fontWeight: 800,
          color: palette.white,
          lineHeight: 1.12,
          maxWidth: isVertical ? 820 : 1320,
          marginBottom: 34,
        }}
      >
        {scene.headline}
      </div>

      <div
        style={{
          padding: "16px 38px",
          // 9:16: no invadir la columna de botones de Shorts (x > 900) ni el margen izquierdo
          maxWidth: isVertical ? 720 : 1400,
          textAlign: "center",
          lineHeight: 1.35,
          borderRadius: isVertical ? 40 : 999,
          border: `2px solid ${palette.gold}`,
          backgroundColor: "rgba(229,193,88,0.12)",
          fontFamily: FONTS.display,
          fontSize: isVertical ? 28 : 30,
          letterSpacing: "0.14em",
          color: palette.gold,
          textTransform: "uppercase",
        }}
      >
        {scene.subheadline || "SAVE THIS DEFENSE · EYES OPEN"}
      </div>
    </AbsoluteFill>
  );
};
