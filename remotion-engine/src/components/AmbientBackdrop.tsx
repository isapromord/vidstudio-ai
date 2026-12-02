import React from "react";
import { AbsoluteFill, interpolate, random, useCurrentFrame, useVideoConfig } from "remotion";
import type { BrandPalette } from "../types/schema";

interface AmbientBackdropProps {
  palette: BrandPalette;
  accent?: "gold" | "crimson" | "cyan";
}

const PARTICLE_COUNT = 26;

export const AmbientBackdrop: React.FC<AmbientBackdropProps> = ({
  palette,
  accent = "gold",
}) => {
  const frame = useCurrentFrame();
  const { width, height } = useVideoConfig();

  const accentColor =
    accent === "crimson"
      ? palette.crimson
      : accent === "cyan"
        ? palette.cyan
        : palette.gold;

  const glowOpacity = interpolate(
    Math.sin(frame * 0.03),
    [-1, 1],
    [0.09, 0.17],
  );

  return (
    <AbsoluteFill style={{ backgroundColor: palette.primary, overflow: "hidden" }}>
      {/* Subtle architectural dark radial aura */}
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 75% 65% at 50% 42%, ${accentColor}22 0%, #0B0C1000 72%)`,
          opacity: glowOpacity * 4,
        }}
      />

      {/* Fine geometric grid */}
      <AbsoluteFill
        style={{
          backgroundImage: `linear-gradient(to right, rgba(255,255,255,0.025) 1px, transparent 1px), linear-gradient(to bottom, rgba(255,255,255,0.025) 1px, transparent 1px)`,
          backgroundSize: "72px 72px",
          opacity: 0.55,
        }}
      />

      {/* Deterministic drifting embers / stone dust */}
      <svg
        width={width}
        height={height}
        style={{ position: "absolute", inset: 0, pointerEvents: "none" }}
      >
        {Array.from({ length: PARTICLE_COUNT }).map((_, i) => {
          const baseX = random(`px-${i}`) * width;
          const baseY = random(`py-${i}`) * height;
          const speedY = 0.25 + random(`sy-${i}`) * 0.65;
          const driftX = (random(`dx-${i}`) - 0.5) * 28;
          const radius = 1.2 + random(`r-${i}`) * 2.4;
          const y = ((baseY - frame * speedY) % height + height) % height;
          const x = baseX + Math.sin(frame * 0.02 + i) * driftX;
          const alpha = 0.16 + 0.24 * Math.abs(Math.sin(frame * 0.03 + i * 1.3));
          const col = i % 5 === 0 ? palette.cyan : accentColor;
          return (
            <circle
              key={i}
              cx={x}
              cy={y}
              r={radius}
              fill={col}
              fillOpacity={alpha}
            />
          );
        })}
      </svg>

      {/* Cinematic dark vignette */}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse 85% 85% at 50% 50%, rgba(0,0,0,0) 48%, rgba(0,0,0,0.72) 100%)",
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
};
