import React from "react";
import { AbsoluteFill, Easing, interpolate, useCurrentFrame } from "remotion";
import { FONTS } from "../lib/fonts";
import type { BrandPalette, SceneSpec } from "../types/schema";

interface SceneProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
}

/**
 * Symbolic Zero-Box Animation:
 * Manipulator crossbar pulls a human silhouette with 5 taut crimson strings;
 * halfway through the scene, an antique-gold slash severs every string on beat
 * and the silhouette straightens into sovereign stoic posture.
 */
export const TacticDiagramSVGScene: React.FC<SceneProps> = ({
  scene,
  palette,
  format,
}) => {
  const frame = useCurrentFrame();
  const isVertical = format === "9:16";
  const dur = Math.max(60, scene.durationInFrames);
  const cutFrame = Math.round(dur * 0.52);

  const isCut = frame >= cutFrame;
  const slashProg = interpolate(frame, [cutFrame - 4, cutFrame + 10], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.16, 1, 0.3, 1),
  });
  const recoil = interpolate(frame, [cutFrame, cutFrame + 24], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.22, 1, 0.36, 1),
  });

  // Camera shake on string cut
  const shakeX =
    frame >= cutFrame && frame < cutFrame + 10
      ? Math.sin(frame * 2.8) * interpolate(frame, [cutFrame, cutFrame + 10], [10, 0])
      : 0;

  // Before cut: puppet jerks slightly; after cut: still, centered, sovereign
  const sway = isCut ? 0 : Math.sin(frame * 0.14) * 14;
  const auraOpacity = interpolate(frame, [cutFrame + 6, cutFrame + 32], [0, 0.55], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  const svgW = isVertical ? 900 : 1400;
  const svgH = isVertical ? 960 : 760;
  const cx = svgW / 2;
  const barY = 120;
  const cutY = svgH * 0.44;
  const figY = svgH * 0.62;

  const stringTargets = [
    { topX: cx - 180, botX: cx - 74 + sway, botY: figY + 10 },
    { topX: cx - 90, botX: cx - 34 + sway * 0.6, botY: figY - 30 },
    { topX: cx, botX: cx + sway * 0.4, botY: figY - 76 },
    { topX: cx + 90, botX: cx + 34 + sway * 0.6, botY: figY - 30 },
    { topX: cx + 180, botX: cx + 74 + sway, botY: figY + 10 },
  ];

  const statusText = isCut
    ? scene.status?.after || "THE LOOP BREAKS."
    : scene.status?.before || "MANUFACTURED URGENCY.";
  const statusColor = isCut ? palette.gold : palette.crimson;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#000000",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        translate: `${shakeX}px 0px`,
      }}
    >
      <svg width={svgW} height={svgH} viewBox={`0 0 ${svgW} ${svgH}`}>
        <defs>
          <radialGradient id="stoicAura" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor={palette.gold} stopOpacity={0.5} />
            <stop offset="100%" stopColor={palette.gold} stopOpacity={0} />
          </radialGradient>
        </defs>

        {/* Golden sovereignty aura after strings are cut */}
        <circle cx={cx} cy={figY} r={220} fill="url(#stoicAura)" opacity={auraOpacity} />

        {/* Manipulator control crossbar at top */}
        <g opacity={interpolate(recoil, [0, 1], [0.95, 0.25])}>
          <line
            x1={cx - 220}
            y1={barY}
            x2={cx + 220}
            y2={barY}
            stroke={palette.crimson}
            strokeWidth={5}
            strokeLinecap="round"
          />
          <line
            x1={cx}
            y1={barY - 36}
            x2={cx}
            y2={barY + 36}
            stroke={palette.crimson}
            strokeWidth={4}
          />
        </g>

        {/* 5 Crimson Puppet Strings (sever & recoil upward at cutFrame) */}
        {stringTargets.map((s, i) => {
          const midX = (s.topX + s.botX) / 2;
          if (!isCut) {
            return (
              <line
                key={i}
                x1={s.topX}
                y1={barY}
                x2={s.botX}
                y2={s.botY}
                stroke={palette.crimson}
                strokeWidth={2.5}
                strokeOpacity={0.85}
              />
            );
          }
          const upperEndY = interpolate(recoil, [0, 1], [cutY, barY + 45]);
          return (
            <line
              key={i}
              x1={s.topX}
              y1={barY}
              x2={midX}
              y2={upperEndY}
              stroke={palette.crimson}
              strokeWidth={2}
              strokeOpacity={interpolate(recoil, [0, 1], [0.8, 0.15])}
              strokeDasharray="6 6"
            />
          );
        })}

        {/* Animated Antique-Gold Blade Slash */}
        {slashProg > 0 && slashProg < 1 ? (
          <line
            x1={cx - 340}
            y1={cutY + 18}
            x2={cx - 340 + 680 * slashProg}
            y2={cutY - 18 * slashProg}
            stroke={palette.gold}
            strokeWidth={8}
            strokeLinecap="round"
          />
        ) : null}

        {/* Minimalist Iconic Human Silhouette (Bradikinin purity + Stoic gold glow after cut) */}
        <g transform={`translate(${cx + sway * 0.4}, ${figY})`}>
          {/* Head */}
          <circle
            cx={0}
            cy={-78}
            r={30}
            fill={isCut ? palette.gold : "#FFFFFF"}
          />
          {/* Torso */}
          <path
            d="M -38 -36 C -38 -42, 38 -42, 38 -36 L 30 68 L -30 68 Z"
            fill={isCut ? "#EAEAEA" : "#FFFFFF"}
          />
          {/* Arms: pulled upward before cut, calm at sides after cut */}
          <line
            x1={-34}
            y1={-28}
            x2={isCut ? -56 : -78}
            y2={isCut ? 52 : -18}
            stroke={isCut ? "#EAEAEA" : "#FFFFFF"}
            strokeWidth={16}
            strokeLinecap="round"
          />
          <line
            x1={34}
            y1={-28}
            x2={isCut ? 56 : 78}
            y2={isCut ? 52 : -18}
            stroke={isCut ? "#EAEAEA" : "#FFFFFF"}
            strokeWidth={16}
            strokeLinecap="round"
          />
          {/* Legs */}
          <line x1={-16} y1={68} x2={-22} y2={162} stroke="#FFFFFF" strokeWidth={18} strokeLinecap="round" />
          <line x1={16} y1={68} x2={22} y2={162} stroke="#FFFFFF" strokeWidth={18} strokeLinecap="round" />
        </g>

        {/* Floating minimal status label */}
        <text
          x={cx}
          y={barY - 58}
          textAnchor="middle"
          fill={statusColor}
          fontFamily={FONTS.display}
          fontSize={26}
          letterSpacing="0.28em"
          fontWeight={600}
        >
          {statusText}
        </text>
      </svg>
    </AbsoluteFill>
  );
};
