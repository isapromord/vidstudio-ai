import React from "react";
import {
  AbsoluteFill,
  Easing,
  Img,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { FONTS } from "../lib/fonts";
import type { BrandPalette, SceneSpec } from "../types/schema";

interface SceneProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
  language?: "en" | "es";
}

/**
 * Upgraded Exhibit Frame + Anamorphic Cinema Scene (Bradikinin EXHIBIT B + Aperture 14.1M):
 * Sculptural hero image framed cleanly with white viewfinder brackets, crimson vertical bar,
 * slow cinematic push-in, and zero opaque boxes.
 */
export const HeroParallaxScene: React.FC<SceneProps> = ({
  scene,
  palette,
  format,
  language = "en",
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isVertical = format === "9:16";
  const dur = Math.max(1, scene.durationInFrames);

  const zoom = interpolate(frame, [0, dur], [1.03, 1.14], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const entry = interpolate(frame, [0, Math.round(0.45 * fps)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  const tilt = interpolate(frame, [0, dur], [-1.4, 0.6], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const frameW = isVertical ? 820 : 1220;
  const frameH = isVertical ? 760 : 600;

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
      {/* Framed Documentary Exhibit — elevated above 16:9/9:16 caption safe zone */}
      <div
        style={{
          position: "relative",
          width: frameW,
          height: frameH,
          rotate: `${tilt}deg`,
          translate: isVertical ? "0px -90px" : "0px -56px",
        }}
      >
        {/* Corner Viewfinder Brackets */}
        <div style={{ position: "absolute", top: -14, left: -14, width: 32, height: 32, borderTop: "3px solid rgba(255,255,255,0.75)", borderLeft: "3px solid rgba(255,255,255,0.75)" }} />
        <div style={{ position: "absolute", top: -14, right: -14, width: 32, height: 32, borderTop: "3px solid rgba(255,255,255,0.75)", borderRight: "3px solid rgba(255,255,255,0.75)" }} />
        <div style={{ position: "absolute", bottom: -14, left: -14, width: 32, height: 32, borderBottom: "3px solid rgba(255,255,255,0.75)", borderLeft: "3px solid rgba(255,255,255,0.75)" }} />
        <div style={{ position: "absolute", bottom: -14, right: -14, width: 32, height: 32, borderBottom: "3px solid rgba(255,255,255,0.75)", borderRight: "3px solid rgba(255,255,255,0.75)" }} />

        {/* Exhibit Stamp Top-Right outside frame */}
        <div
          style={{
            position: "absolute",
            top: 12,
            right: isVertical ? 12 : -210,
            display: "flex",
            alignItems: "center",
            gap: 10,
          }}
        >
          <div style={{ width: 4, height: 26, backgroundColor: palette.crimson }} />
          <span
            style={{
              fontFamily: FONTS.sans,
              fontSize: 18,
              letterSpacing: "0.24em",
              color: "rgba(255,255,255,0.82)",
              fontWeight: 600,
            }}
          >
            {language === "es" ? "PRUEBA A" : "EXHIBIT A"}
          </span>
        </div>

        {/* Masked Hero Image */}
        <div
          style={{
            width: "100%",
            height: "100%",
            overflow: "hidden",
            border: "1px solid rgba(255,255,255,0.22)",
            boxShadow: "0 24px 70px rgba(0,0,0,0.95)",
          }}
        >
          {scene.heroImage ? (
            <Img
              src={staticFile(scene.heroImage)}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "cover",
                // retratos y bustos tienen la cara arriba: encuadrar y acercar desde el tercio superior
                objectPosition: "50% 22%",
                transformOrigin: "50% 25%",
                scale: `${zoom}`,
                filter: "contrast(1.12) saturate(1.08)",
              }}
            />
          ) : null}
        </div>
      </div>
    </AbsoluteFill>
  );
};
