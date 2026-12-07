import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { FONTS } from "../lib/fonts";
import type { BrandPalette, SceneSpec } from "../types/schema";

interface SceneProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
}

export const WeakVsStoicMatrixScene: React.FC<SceneProps> = ({
  scene,
  palette,
  format,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isVertical = format === "9:16";

  const leftTitle = scene.comparison?.leftTitle || "THE REACTIVE MIND";
  const rightTitle = scene.comparison?.rightTitle || "THE WATCHFUL STOIC";
  const leftItems = scene.comparison?.leftItems?.length
    ? scene.comparison.leftItems
    : ["Explains and defends immediately", "Reveals insecurities under pressure", "Gives away emotional leverage"];
  const rightItems = scene.comparison?.rightItems?.length
    ? scene.comparison.rightItems
    : ["Observes without flinching", "Holds strategic silence", "Controls the frame effortlessly"];

  const rows = Math.max(leftItems.length, rightItems.length);
  const headOp = interpolate(frame, [0, Math.round(0.4 * fps)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      style={{
        padding: isVertical ? "400px 72px 470px 72px" : "84px 110px 210px 110px",
        display: "flex",
        flexDirection: "column",
        gap: 28,
      }}
    >
      <div style={{ opacity: headOp }}>
        <div
          style={{
            fontFamily: FONTS.sans,
            fontSize: isVertical ? 26 : 18,
            letterSpacing: "0.24em",
            textTransform: "uppercase",
            color: palette.gold,
            marginBottom: 8,
          }}
        >
          {scene.capitulo || "BEHAVIORAL CONTRAST"}
        </div>
        <div
          style={{
            fontFamily: FONTS.serif,
            fontSize: isVertical ? 62 : 50,
            fontWeight: 800,
            color: palette.white,
          }}
        >
          {scene.headline}
        </div>
      </div>

      {/* Column headers */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: 24,
          opacity: headOp,
        }}
      >
        <div
          style={{
            padding: "16px 24px",
            borderRadius: 10,
            backgroundColor: "rgba(230,57,70,0.18)",
            borderBottom: `3px solid ${palette.crimson}`,
            fontFamily: FONTS.display,
            fontSize: isVertical ? 34 : 30,
            letterSpacing: "0.1em",
            color: "#FF636E",
          }}
        >
          {leftTitle}
        </div>
        <div
          style={{
            padding: "16px 24px",
            borderRadius: 10,
            backgroundColor: "rgba(229,193,88,0.16)",
            borderBottom: `3px solid ${palette.gold}`,
            fontFamily: FONTS.display,
            fontSize: isVertical ? 34 : 30,
            letterSpacing: "0.1em",
            color: palette.gold,
          }}
        >
          {rightTitle}
        </div>
      </div>

      {/* Animated Matrix Rows */}
      <div style={{ display: "flex", flexDirection: "column", gap: 18, flex: 1 }}>
        {Array.from({ length: Math.min(rows, 3) }).map((_, i) => {
          const delay = Math.round((0.35 + i * 0.45) * fps);
          const prog = interpolate(frame, [delay, delay + Math.round(0.4 * fps)], [0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
            easing: Easing.bezier(0.16, 1, 0.3, 1),
          });
          return (
            <div
              key={i}
              style={{
                display: "grid",
                gridTemplateColumns: "1fr 1fr",
                gap: 24,
                opacity: prog,
                translate: `0px ${interpolate(prog, [0, 1], [18, 0])}px`,
              }}
            >
              <div
                style={{
                  padding: isVertical ? "20px 22px" : "24px 28px",
                  borderRadius: 12,
                  backgroundColor: "rgba(20,22,30,0.85)",
                  border: "1px solid rgba(230,57,70,0.32)",
                  fontFamily: FONTS.sans,
                  fontSize: isVertical ? 34 : 26,
                  color: "#D3D7DF",
                  lineHeight: 1.32,
                }}
              >
                ✕ {leftItems[i] || ""}
              </div>
              <div
                style={{
                  padding: isVertical ? "20px 22px" : "24px 28px",
                  borderRadius: 12,
                  backgroundColor: "rgba(22,20,16,0.88)",
                  border: "1px solid rgba(229,193,88,0.45)",
                  fontFamily: FONTS.sans,
                  fontSize: isVertical ? 34 : 26,
                  color: palette.white,
                  fontWeight: 600,
                  lineHeight: 1.32,
                }}
              >
                ✓ {rightItems[i] || ""}
              </div>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};
