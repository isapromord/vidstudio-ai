import React from "react";
import { AbsoluteFill, interpolate, random, useCurrentFrame, useVideoConfig } from "remotion";
import { FONTS } from "../lib/fonts";

interface DossierHudProps {
  brandName: string;
  format: "16:9" | "9:16";
  cutFrames: number[];
}

function formatTimecode(frame: number, fps: number): string {
  const totalSec = Math.floor(frame / fps);
  const f = frame % fps;
  const s = totalSec % 60;
  const m = Math.floor(totalSec / 60) % 60;
  const h = Math.floor(totalSec / 3600);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(h)}:${pad(m)}:${pad(s)}:${pad(f)}`;
}

export const DossierHud: React.FC<DossierHudProps> = ({
  brandName,
  format,
  cutFrames,
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const isVertical = format === "9:16";

  // Opening 10-frame VHS/analog static burst (Bradikinin 3.45M signature hook)
  const isOpeningGlitch = frame < 10;
  const isCutGlitch = cutFrames.some((cf) => cf > 0 && frame >= cf && frame < cf + 4);
  const glitchIntensity = isOpeningGlitch
    ? interpolate(frame, [0, 9], [1, 0])
    : isCutGlitch
      ? 0.55
      : 0;

  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      {/* Top Dossier HUD — strictly inside safe zones */}
      <div
        style={{
          position: "absolute",
          top: isVertical ? 265 : 34,
          left: isVertical ? 64 : 56,
          right: isVertical ? 64 : 56,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          fontFamily: FONTS.sans,
          fontSize: isVertical ? 18 : 15,
          letterSpacing: "0.22em",
          color: "rgba(234, 234, 234, 0.36)",
          textTransform: "uppercase",
        }}
      >
        <span>FILE 007 // {brandName}</span>
        <span style={{ fontVariantNumeric: "tabular-nums" }}>
          {formatTimecode(frame, fps)}
        </span>
      </div>

      {/* Subtle VHS/analog glitch burst on frame 0 and scene transitions */}
      {glitchIntensity > 0 ? (
        <AbsoluteFill style={{ opacity: glitchIntensity }}>
          <svg width={width} height={height} style={{ position: "absolute", inset: 0 }}>
            {Array.from({ length: 34 }).map((_, i) => {
              const y = random(`gy-${frame}-${i}`) * height;
              const h = 1 + random(`gh-${frame}-${i}`) * 4;
              const x = random(`gx-${frame}-${i}`) * width * 0.4;
              const w = width * (0.2 + random(`gw-${frame}-${i}`) * 0.8);
              const col = i % 7 === 0 ? "#E63946" : i % 5 === 0 ? "#E5C158" : "#FFFFFF";
              return (
                <rect
                  key={i}
                  x={x}
                  y={y}
                  width={w}
                  height={h}
                  fill={col}
                  fillOpacity={0.22 + random(`ga-${frame}-${i}`) * 0.55}
                />
              );
            })}
          </svg>
        </AbsoluteFill>
      ) : null}
    </AbsoluteFill>
  );
};
