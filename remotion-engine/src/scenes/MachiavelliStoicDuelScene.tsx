import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { FONTS } from "../lib/fonts";
import type { BrandPalette, SceneSpec } from "../types/schema";

interface SceneProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
}

/**
 * Bradikinin-inspired Zero-Box Sightline & Emotional Flatline Scene:
 * Left crimson adversary emits chaotic jagged pulse;
 * dotted sightline crosses pure black void to calm white/gold Stoic figure
 * where the emotional wave flattens into an unbreakable golden straight line.
 */
export const MachiavelliStoicDuelScene: React.FC<SceneProps> = ({
  scene,
  palette,
  format,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isVertical = format === "9:16";

  const entry = interpolate(frame, [0, Math.round(0.45 * fps)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });

  const svgW = isVertical ? 900 : 1560;
  const svgH = isVertical ? 820 : 620;
  const leftX = svgW * 0.2;
  const rightX = svgW * 0.8;
  const midY = svgH * 0.48;

  // Build animated wave path: jagged red chaos on left -> flat gold line on right
  const points: string[] = [];
  const steps = 64;
  const startX = leftX + 95;
  const endX = rightX - 95;
  const waveProg = interpolate(frame, [Math.round(0.2 * fps), Math.round(1.8 * fps)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  for (let i = 0; i <= Math.floor(steps * waveProg); i++) {
    const t = i / steps;
    const x = startX + (endX - startX) * t;
    // Chaos dampens smoothly to zero past 55% of distance
    const amp = t < 0.52 ? (1 - t / 0.52) * 68 : 0;
    const y = midY + Math.sin(t * 28 - frame * 0.35) * amp;
    points.push(`${i === 0 ? "M" : "L"} ${x.toFixed(1)} ${y.toFixed(1)}`);
  }

  const pulseRing = 48 + Math.sin(frame * 0.18) * 14;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#000000",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        opacity: entry,
      }}
    >
      <svg width={svgW} height={svgH} viewBox={`0 0 ${svgW} ${svgH}`}>
        <defs>
          <linearGradient id="waveGrad" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor={palette.crimson} />
            <stop offset="52%" stopColor={palette.crimson} />
            <stop offset="60%" stopColor={palette.gold} />
            <stop offset="100%" stopColor={palette.gold} />
          </linearGradient>
        </defs>

        {/* Left Adversary (Crimson Pressure) */}
        <g transform={`translate(${leftX}, ${midY})`}>
          <circle cx={0} cy={-55} r={pulseRing} fill="none" stroke={palette.crimson} strokeWidth={2} strokeOpacity={0.35} />
          <circle cx={0} cy={-55} r={26} fill={palette.crimson} />
          <path d="M -32 -18 L 32 -18 L 24 72 L -24 72 Z" fill={palette.crimson} fillOpacity={0.9} />
          <text
            x={0}
            y={122}
            textAnchor="middle"
            fill={palette.crimson}
            fontFamily={FONTS.display}
            fontSize={24}
            letterSpacing="0.2em"
          >
            {scene.duel?.left || "FEAR & PRESSURE"}
          </text>
        </g>

        {/* Dotted Sightline + Chaotic-to-Calm Wave */}
        <line
          x1={startX}
          y1={midY}
          x2={endX}
          y2={midY}
          stroke="rgba(255,255,255,0.16)"
          strokeWidth={2}
          strokeDasharray="4 10"
        />
        {points.length > 1 ? (
          <path
            d={points.join(" ")}
            fill="none"
            stroke="url(#waveGrad)"
            strokeWidth={4.5}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        ) : null}

        {/* Vertical Gold Shield Line where Chaos Stops */}
        <line
          x1={startX + (endX - startX) * 0.54}
          y1={midY - 96}
          x2={startX + (endX - startX) * 0.54}
          y2={midY + 96}
          stroke={palette.gold}
          strokeWidth={3}
          strokeOpacity={0.85}
        />

        {/* Right Stoic Observer (Unmoved Gold/White) */}
        <g transform={`translate(${rightX}, ${midY})`}>
          <circle cx={0} cy={-55} r={26} fill={palette.gold} />
          <path d="M -32 -18 L 32 -18 L 24 72 L -24 72 Z" fill="#FFFFFF" />
          <text
            x={0}
            y={122}
            textAnchor="middle"
            fill={palette.gold}
            fontFamily={FONTS.display}
            fontSize={24}
            letterSpacing="0.2em"
          >
            {scene.duel?.right || "STOIC SILENCE"}
          </text>
        </g>

        {/* Subtle Minimal Title Above */}
        <text
          x={svgW / 2}
          y={76}
          textAnchor="middle"
          fill="rgba(255,255,255,0.88)"
          fontFamily={FONTS.serif}
          fontSize={isVertical ? 38 : 42}
          fontWeight={700}
          letterSpacing="0.08em"
        >
          {scene.headline}
        </text>
      </svg>
    </AbsoluteFill>
  );
};
