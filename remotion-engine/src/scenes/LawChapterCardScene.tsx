import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { FONTS } from "../lib/fonts";
import type { BrandPalette, SceneSpec } from "../types/schema";

interface SceneProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
  language?: "en" | "es";
}

/**
 * Direct Bradikinin 3.45M Rule-Strip Architecture:
 * 7 minimalist numbered tiles [1]..[7] on pitch black;
 * reactive impulse tiles slash violently in crimson X while the Stoic rule glows gold.
 */
export const LawChapterCardScene: React.FC<SceneProps> = ({
  scene,
  palette,
  format,
  language = "en",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isVertical = format === "9:16";

  const slash1 = interpolate(frame, [Math.round(0.65 * fps), Math.round(0.85 * fps)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const slash2 = interpolate(frame, [Math.round(0.85 * fps), Math.round(1.05 * fps)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const textOp = interpolate(frame, [Math.round(0.35 * fps), Math.round(0.8 * fps)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const boxSize = isVertical ? 96 : 112;
  const gap = isVertical ? 16 : 22;
  const totalW = 7 * boxSize + 6 * gap;
  const startX = (isVertical ? 900 : 1400 - totalW) / 2;
  const svgW = isVertical ? 900 : 1400;
  const svgH = 420;
  const boxY = 140;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#000000",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        padding: isVertical ? "280px 60px 470px 60px" : "80px 100px 190px 100px",
      }}
    >
      <svg width={svgW} height={svgH} viewBox={`0 0 ${svgW} ${svgH}`}>
        {Array.from({ length: 7 }).map((_, i) => {
          const appear = interpolate(
            frame,
            [i * 3, i * 3 + 10],
            [0, 1],
            { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
          );
          const x = startX + i * (boxSize + gap);
          const isSlashed = i === 0; // Rule 1: reactive impulse crossed out
          const isGold = i === 6; // Rule 7: Stoic sovereignty highlighted

          return (
            <g key={i} opacity={appear}>
              <rect
                x={x}
                y={boxY}
                width={boxSize}
                height={boxSize}
                rx={12}
                fill={isGold ? "rgba(229,193,88,0.16)" : "rgba(255,255,255,0.03)"}
                stroke={isGold ? palette.gold : isSlashed ? "rgba(255,255,255,0.35)" : "rgba(255,255,255,0.22)"}
                strokeWidth={isGold ? 3 : 2}
              />
              <text
                x={x + boxSize / 2}
                y={boxY + boxSize / 2 + 12}
                textAnchor="middle"
                fill={isGold ? palette.gold : "rgba(255,255,255,0.75)"}
                fontFamily={FONTS.display}
                fontSize={40}
                fontWeight={700}
              >
                {i + 1}
              </text>

              {isSlashed ? (
                <g>
                  <line
                    x1={x - 10}
                    y1={boxY - 10}
                    x2={x - 10 + (boxSize + 20) * slash1}
                    y2={boxY - 10 + (boxSize + 20) * slash1}
                    stroke={palette.crimson}
                    strokeWidth={7}
                    strokeLinecap="round"
                  />
                  {slash2 > 0 ? (
                    <line
                      x1={x + boxSize + 10}
                      y1={boxY - 10}
                      x2={x + boxSize + 10 - (boxSize + 20) * slash2}
                      y2={boxY - 10 + (boxSize + 20) * slash2}
                      stroke={palette.crimson}
                      strokeWidth={7}
                      strokeLinecap="round"
                    />
                  ) : null}
                </g>
              ) : null}

              {isGold ? (
                <text
                  x={x + boxSize / 2}
                  y={boxY + boxSize + 32}
                  textAnchor="middle"
                  fill={palette.gold}
                  fontFamily={FONTS.sans}
                  fontSize={14}
                  letterSpacing="0.22em"
                  fontWeight={700}
                >
                  {language === "es" ? "SOBERANO" : "SOVEREIGN"}
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>

      {/* Clean floating statement below */}
      <div
        style={{
          opacity: textOp,
          textAlign: "center",
          marginTop: -24,
        }}
      >
        <div
          style={{
            fontFamily: FONTS.serif,
            fontSize: isVertical ? 50 : 56,
            fontWeight: 800,
            color: "#FFFFFF",
            letterSpacing: "0.06em",
          }}
        >
          {scene.headline}
        </div>
        {scene.subheadline ? (
          <div
            style={{
              fontFamily: FONTS.sans,
              fontSize: 22,
              letterSpacing: "0.18em",
              color: palette.gold,
              marginTop: 14,
              textTransform: "uppercase",
            }}
          >
            {scene.subheadline}
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};
