import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { FONTS } from "../lib/fonts";
import type { BrandPalette, SceneSpec } from "../types/schema";

interface SceneProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
}

export const DataInsightScene: React.FC<SceneProps> = ({
  scene,
  palette,
  format,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isVertical = format === "9:16";

  const valueText = scene.dataInsight?.value || "4 SEC";
  const label = scene.dataInsight?.label || scene.headline;
  const subtext =
    scene.dataInsight?.subtext ||
    scene.subheadline ||
    "The exact window where emotional hijacking either wins or collapses.";
  const pct = Math.max(5, Math.min(100, scene.dataInsight?.percent ?? 82));

  const ringProg = interpolate(frame, [0, Math.round(1.1 * fps)], [0, pct / 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const radius = isVertical ? 140 : 165;
  const circ = 2 * Math.PI * radius;
  const dashOffset = circ * (1 - ringProg);

  return (
    <AbsoluteFill
      style={{
        padding: isVertical ? "270px 80px 470px 80px" : "96px 130px 210px 130px",
        display: "flex",
        flexDirection: isVertical ? "column" : "row",
        alignItems: "center",
        justifyContent: "center",
        gap: isVertical ? 44 : 88,
      }}
    >
      {/* Animated Metric Ring */}
      <div style={{ position: "relative", width: radius * 2 + 40, height: radius * 2 + 40, flexShrink: 0 }}>
        <svg width={radius * 2 + 40} height={radius * 2 + 40}>
          <circle
            cx={radius + 20}
            cy={radius + 20}
            r={radius}
            fill="none"
            stroke="rgba(255,255,255,0.08)"
            strokeWidth={14}
          />
          <circle
            cx={radius + 20}
            cy={radius + 20}
            r={radius}
            fill="none"
            stroke={palette.gold}
            strokeWidth={14}
            strokeLinecap="round"
            strokeDasharray={circ}
            strokeDashoffset={dashOffset}
            transform={`rotate(-90 ${radius + 20} ${radius + 20})`}
          />
        </svg>
        <div
          style={{
            position: "absolute",
            inset: 0,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            fontFamily: FONTS.display,
            fontSize: isVertical ? 76 : 86,
            fontWeight: 700,
            color: palette.gold,
          }}
        >
          {valueText}
        </div>
      </div>

      {/* Insight Text */}
      <div style={{ textAlign: isVertical ? "center" : "left", maxWidth: isVertical ? 800 : 880 }}>
        <div
          style={{
            fontFamily: FONTS.sans,
            fontSize: 18,
            letterSpacing: "0.24em",
            color: palette.cyan,
            textTransform: "uppercase",
            marginBottom: 12,
          }}
        >
          {scene.capitulo || "BEHAVIORAL SIGNAL"}
        </div>
        <div
          style={{
            fontFamily: FONTS.serif,
            fontSize: isVertical ? 48 : 54,
            fontWeight: 800,
            color: palette.white,
            lineHeight: 1.12,
            marginBottom: 20,
          }}
        >
          {label}
        </div>
        <div
          style={{
            fontFamily: FONTS.sans,
            fontSize: isVertical ? 26 : 28,
            color: "#C2CAD4",
            lineHeight: 1.42,
          }}
        >
          {subtext}
        </div>
      </div>
    </AbsoluteFill>
  );
};
