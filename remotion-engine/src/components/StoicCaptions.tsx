import React, { useMemo } from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { FONTS } from "../lib/fonts";
import type { BrandPalette, CaptionWord } from "../types/schema";

interface StoicCaptionsProps {
  captions: CaptionWord[];
  palette: BrandPalette;
  format: "16:9" | "9:16";
}

interface CaptionPage {
  words: CaptionWord[];
  startMs: number;
  endMs: number;
}

function buildPages(captions: CaptionWord[], maxWordsPerPage: number): CaptionPage[] {
  const pages: CaptionPage[] = [];
  let bucket: CaptionWord[] = [];

  for (let i = 0; i < captions.length; i++) {
    const w = captions[i];
    bucket.push(w);
    const next = captions[i + 1];
    const gap = next ? next.startMs - w.endMs : 999;
    const endsPunct = /[.!?;:]$/.test(w.text.trim());
    const shouldBreak =
      w.pageBreakAfter ||
      bucket.length >= maxWordsPerPage ||
      (endsPunct && bucket.length >= 2) ||
      gap > 360;

    if (shouldBreak || i === captions.length - 1) {
      pages.push({
        words: bucket,
        startMs: bucket[0].startMs,
        endMs: bucket[bucket.length - 1].endMs,
      });
      bucket = [];
    }
  }
  return pages;
}

export const StoicCaptions: React.FC<StoicCaptionsProps> = ({
  captions,
  palette,
  format,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const nowMs = (frame / fps) * 1000;

  const isVertical = format === "9:16";
  const pages = useMemo(
    () => buildPages(captions, isVertical ? 3 : 5),
    [captions, isVertical],
  );

  const activePage = pages.find((p) => nowMs >= p.startMs && nowMs <= p.endMs + 140);
  if (!activePage) {
    return null;
  }

  const pageAgeMs = Math.max(0, nowMs - activePage.startMs);
  const fadeOp = interpolate(pageAgeMs, [0, 80], [0.4, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Strict cross-platform Safe Zones (YouTube 16:9 player bar + Shorts/Reels/TikTok 9:16 UI):
  // - 9:16 Shorts: bottom >= 480px (clears username/caption/audio), right >= 180px (clears Like/Comment/Share), left >= 90px
  // - 16:9 Long: bottom >= 112px (clears YouTube progress bar & player controls on desktop/mobile/TV), left/right >= 160px
  const containerStyle: React.CSSProperties = isVertical
    ? {
        position: "absolute",
        left: 90,
        right: 180,
        bottom: 480,
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        pointerEvents: "none",
      }
    : {
        position: "absolute",
        left: 160,
        right: 160,
        bottom: 112,
        display: "flex",
        justifyContent: "center",
        alignItems: "center",
        pointerEvents: "none",
      };

  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div style={containerStyle}>
        <div
          style={{
            display: "inline-flex",
            flexWrap: "wrap",
            justifyContent: "center",
            alignItems: "baseline",
            gap: isVertical ? "8px 28px" : "8px 26px", // ~0.5em: con 14px "CASI NADIE" se leía pegado
            opacity: fadeOp,
            maxWidth: isVertical ? 760 : 1480,
          }}
        >
          {activePage.words.map((w, idx, arr) => {
            // una sola palabra activa: la última que ya empezó (si dos se solapan, no se encienden juntas)
            const next = arr[idx + 1];
            const isSpoken =
              nowMs >= w.startMs && nowMs <= w.endMs + 90 && !(next && nowMs >= next.startMs);
            const hasBeenSpoken = nowMs >= w.startMs;

            // Karaoke como el motor anterior (ASS #FFE600): la palabra que se dice va en amarillo intenso;
            // las ya dichas quedan blancas (o en su color de énfasis) y las que faltan, atenuadas.
            let color = hasBeenSpoken ? "#FFFFFF" : "rgba(255,255,255,0.44)";
            if (w.highlight === "crimson" && hasBeenSpoken) {
              color = "#FF424E";
            } else if (w.highlight === "gold" && hasBeenSpoken) {
              color = palette.gold;
            }
            if (isSpoken) {
              color = "#FFE600";
            }

            const cleanText = w.text.trim().toUpperCase();
            return (
              <span
                key={`${w.startMs}-${idx}`}
                style={{
                  fontFamily: FONTS.display,
                  fontSize: isVertical ? 58 : 48,
                  fontWeight: 600,
                  letterSpacing: "0.09em",
                  lineHeight: 1.15,
                  color,
                  scale: isSpoken ? "1.08" : "1",
                  WebkitTextStroke: "2px #000",
                  paintOrder: "stroke fill",
                  textShadow:
                    "0 4px 20px rgba(0,0,0,0.98), 0 2px 6px rgba(0,0,0,1), 0 0 2px rgba(0,0,0,1)",
                  whiteSpace: "pre",
                }}
              >
                {cleanText}
              </span>
            );
          })}
        </div>
      </div>
    </AbsoluteFill>
  );
};
