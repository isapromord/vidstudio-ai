import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { FONTS } from "../lib/fonts";
import type { BrandPalette, SceneSpec } from "../types/schema";

interface SceneProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
}

export const KineticQuoteScene: React.FC<SceneProps> = ({
  scene,
  palette,
  format,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isVertical = format === "9:16";

  const quoteText = scene.quote?.text || scene.headline;
  const author = scene.quote?.author || "MARCUS AURELIUS";
  const era = scene.quote?.era || "MEDITATIONS";

  const words = quoteText.split(/\s+/).filter(Boolean);
  const lineWidth = interpolate(frame, [0, Math.round(0.7 * fps)], [0, 180], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const authorOpacity = interpolate(
    frame,
    [Math.round(0.9 * fps), Math.round(1.35 * fps)],
    [0, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );

  return (
    <AbsoluteFill
      style={{
        padding: isVertical ? "300px 90px 480px 90px" : "120px 180px 230px 180px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        alignItems: "center",
        textAlign: "center",
      }}
    >
      {/* Classical top gold accent rule */}
      <div
        style={{
          width: lineWidth,
          height: 3,
          backgroundColor: palette.gold,
          marginBottom: 40,
        }}
      />

      {/* Giant subtle quotation mark */}
      <div
        style={{
          fontFamily: FONTS.serif,
          fontSize: isVertical ? 96 : 110,
          lineHeight: 0.5,
          color: `${palette.gold}44`,
          marginBottom: 16,
        }}
      >
        “
      </div>

      {/* Word-by-word kinetic reveal */}
      <div
        style={{
          display: "flex",
          flexWrap: "wrap",
          justifyContent: "center",
          gap: isVertical ? "10px 14px" : "12px 16px",
          maxWidth: isVertical ? 820 : 1380,
        }}
      >
        {words.map((w, idx) => {
          const startF = Math.round((0.12 + idx * 0.08) * fps);
          const op = interpolate(frame, [startF, startF + Math.round(0.28 * fps)], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          const dy = interpolate(frame, [startF, startF + Math.round(0.28 * fps)], [16, 0], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          });
          const isHighlight = scene.highlightWords?.some(
            (hw) => w.toUpperCase().includes(hw.toUpperCase()),
          );
          return (
            <span
              key={idx}
              style={{
                fontFamily: FONTS.serif,
                fontSize: isVertical ? 52 : 58,
                fontWeight: 700,
                lineHeight: 1.24,
                color: isHighlight ? palette.gold : palette.white,
                opacity: op,
                translate: `0px ${dy}px`,
                textShadow: "0 4px 18px rgba(0,0,0,0.9)",
              }}
            >
              {w}
            </span>
          );
        })}
      </div>

      {/* Author signature */}
      <div
        style={{
          marginTop: 48,
          opacity: authorOpacity,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: 8,
        }}
      >
        <div
          style={{
            fontFamily: FONTS.display,
            fontSize: isVertical ? 28 : 26,
            letterSpacing: "0.28em",
            color: palette.gold,
            textTransform: "uppercase",
          }}
        >
          — {author}
        </div>
        <div
          style={{
            fontFamily: FONTS.sans,
            fontSize: 18,
            letterSpacing: "0.18em",
            color: "#8F9AA8",
            textTransform: "uppercase",
          }}
        >
          {era}
        </div>
      </div>
    </AbsoluteFill>
  );
};
