import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { FONTS } from "../lib/fonts";
import type { BrandPalette, SceneSpec } from "../types/schema";

interface SceneProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
}

export const PsychologicalScaleScene: React.FC<SceneProps> = ({
  scene,
  palette,
  format,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isVertical = format === "9:16";

  const leftLabel = scene.scale?.leftLabel || "EMOTIONAL REACTION";
  const rightLabel = scene.scale?.rightLabel || "STRATEGIC CONTROL";
  const targetTilt = scene.scale?.tilt ?? 0.85; // positive tilts right (gold heavier)
  const verdict = scene.scale?.verdict || "THE CALMEST MIND OWNS THE ROOM";

  const tiltDeg = interpolate(
    frame,
    [Math.round(0.2 * fps), Math.round(1.4 * fps)],
    [-12, targetTilt * 14],
    {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
      easing: Easing.bezier(0.16, 1, 0.3, 1),
    },
  );
  const verdictOp = interpolate(
    frame,
    [Math.round(1.1 * fps), Math.round(1.6 * fps)],
    [0, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" },
  );

  const svgW = isVertical ? 880 : 1280;
  const svgH = isVertical ? 540 : 440;
  const cx = svgW / 2;
  const cy = svgH * 0.42;
  const arm = isVertical ? 280 : 380;

  return (
    <AbsoluteFill
      style={{
        padding: isVertical ? "270px 72px 470px 72px" : "86px 120px 210px 120px",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "space-between",
        textAlign: "center",
      }}
    >
      <div>
        <div
          style={{
            fontFamily: FONTS.sans,
            fontSize: 18,
            letterSpacing: "0.26em",
            color: palette.gold,
            textTransform: "uppercase",
            marginBottom: 8,
          }}
        >
          {scene.capitulo || "ASYMMETRY OF POWER"}
        </div>
        <div
          style={{
            fontFamily: FONTS.serif,
            fontSize: isVertical ? 48 : 52,
            fontWeight: 800,
            color: palette.white,
          }}
        >
          {scene.headline}
        </div>
      </div>

      <svg width={svgW} height={svgH} viewBox={`0 0 ${svgW} ${svgH}`}>
        {/* Central pillar */}
        <line
          x1={cx}
          y1={cy}
          x2={cx}
          y2={svgH - 40}
          stroke={palette.gold}
          strokeWidth={5}
        />
        <polygon
          points={`${cx - 56},${svgH - 22} ${cx + 56},${svgH - 22} ${cx},${svgH - 64}`}
          fill={palette.gold}
          fillOpacity={0.25}
          stroke={palette.gold}
          strokeWidth={2}
        />

        {/* Rotating Beam */}
        <g transform={`rotate(${tiltDeg} ${cx} ${cy})`}>
          <line
            x1={cx - arm}
            y1={cy}
            x2={cx + arm}
            y2={cy}
            stroke={palette.white}
            strokeWidth={5}
            strokeLinecap="round"
          />
          <circle cx={cx} cy={cy} r={12} fill={palette.gold} />

          {/* Left Pan (Crimson) */}
          <line x1={cx - arm} y1={cy} x2={cx - arm} y2={cy + 90} stroke={palette.crimson} strokeWidth={2.5} />
          <rect
            x={cx - arm - 120}
            y={cy + 90}
            width={240}
            height={68}
            rx={10}
            fill="#1A1115"
            stroke={palette.crimson}
            strokeWidth={2.5}
          />
          <text
            x={cx - arm}
            y={cy + 132}
            textAnchor="middle"
            fill="#FF6B74"
            fontFamily={FONTS.display}
            fontSize={22}
            fontWeight={700}
          >
            {leftLabel.slice(0, 20)}
          </text>

          {/* Right Pan (Gold) */}
          <line x1={cx + arm} y1={cy} x2={cx + arm} y2={cy + 90} stroke={palette.gold} strokeWidth={2.5} />
          <rect
            x={cx + arm - 120}
            y={cy + 90}
            width={240}
            height={68}
            rx={10}
            fill="#1B1810"
            stroke={palette.gold}
            strokeWidth={2.5}
          />
          <text
            x={cx + arm}
            y={cy + 132}
            textAnchor="middle"
            fill={palette.gold}
            fontFamily={FONTS.display}
            fontSize={22}
            fontWeight={700}
          >
            {rightLabel.slice(0, 20)}
          </text>
        </g>
      </svg>

      <div
        style={{
          opacity: verdictOp,
          fontFamily: FONTS.display,
          fontSize: isVertical ? 32 : 34,
          letterSpacing: "0.14em",
          color: palette.cyan,
          textTransform: "uppercase",
        }}
      >
        {verdict}
      </div>
    </AbsoluteFill>
  );
};
