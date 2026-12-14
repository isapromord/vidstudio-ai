import React from "react";
import { AbsoluteFill, Img, interpolate, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import type { BrandPalette, SceneSpec } from "../types/schema";

interface SceneProps {
  scene: SceneSpec;
  palette: BrandPalette;
  format: "16:9" | "9:16";
}

/**
 * Ilustración a pantalla completa (estudio 2026-12-13: los canales nuevos que crecen usan una ilustración
 * distinta cada pocos segundos con movimiento de cámara). Reparte la escena entre sus imágenes y, dentro de
 * cada imagen, cambia de encuadre cada ~3 s (general, primer plano del tercio superior, paneo).
 * Sin marcos ni rótulos: los subtítulos van encima.
 */
const PLANO_S = 3;
const FUNDIDO = 4; // fotogramas

type Mov = { z0: number; z1: number; x0: number; x1: number; y0: number; y1: number };
const MOVS: Mov[] = [
  { z0: 1.04, z1: 1.16, x0: 0, x1: 0, y0: 0, y1: -2 }, // acercarse
  { z0: 1.18, z1: 1.05, x0: 0, x1: 0, y0: -2, y1: 0 }, // alejarse
  { z0: 1.14, z1: 1.14, x0: -3.5, x1: 3.5, y0: 0, y1: 0 }, // paneo a la derecha
  { z0: 1.14, z1: 1.14, x0: 3.5, x1: -3.5, y0: 0, y1: 0 }, // paneo a la izquierda
  { z0: 1.45, z1: 1.58, x0: 0, x1: 0, y0: 9, y1: 8 }, // primer plano: tercio superior (caras)
  { z0: 1.12, z1: 1.2, x0: 0, x1: 0, y0: 3, y1: -3 }, // subir
];

const semilla = (s: string) => {
  let h = 7;
  for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) >>> 0;
  return h;
};

export const IllustrationScene: React.FC<SceneProps> = ({ scene, format }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const imgs = (scene.heroImages && scene.heroImages.length ? scene.heroImages : scene.heroImage ? [scene.heroImage] : []);
  const dur = Math.max(1, scene.durationInFrames);
  if (!imgs.length) return <AbsoluteFill style={{ backgroundColor: "#000" }} />;

  const porImg = dur / imgs.length;
  const idx = Math.min(imgs.length - 1, Math.floor(frame / porImg));
  const ini = idx * porImg;
  const local = frame - ini;
  const nPlanos = Math.max(1, Math.round(porImg / (PLANO_S * fps)));
  const porPlano = porImg / nPlanos;
  const plano = Math.min(nPlanos - 1, Math.floor(local / porPlano));
  const t = (local - plano * porPlano) / porPlano;
  const base = semilla(scene.id + ":" + idx);
  const mov = MOVS[(base + plano * 2) % MOVS.length];
  const z = mov.z0 + (mov.z1 - mov.z0) * t;
  const x = mov.x0 + (mov.x1 - mov.x0) * t;
  const y = mov.y0 + (mov.y1 - mov.y0) * t;
  // fundido corto al entrar en cada imagen (no en los cambios de plano: ahí es corte seco)
  const op = idx === 0 ? 1 : interpolate(local, [0, FUNDIDO], [0.35, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const prev = idx > 0 && local < FUNDIDO ? imgs[idx - 1] : null;

  const estilo = (o: number): React.CSSProperties => ({
    position: "absolute",
    inset: 0,
    width: "100%",
    height: "100%",
    objectFit: "cover",
    objectPosition: format === "9:16" ? "50% 30%" : "50% 35%",
    transformOrigin: "50% 35%",
    transform: `translate(${x}%, ${y}%) scale(${z})`,
    opacity: o,
  });

  return (
    <AbsoluteFill style={{ backgroundColor: "#000", overflow: "hidden" }}>
      {prev ? <Img src={staticFile(prev)} style={{ ...estilo(1), transform: "scale(1.12)" }} /> : null}
      <Img src={staticFile(imgs[idx])} style={estilo(op)} />
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at 50% 40%, rgba(0,0,0,0) 55%, rgba(0,0,0,0.55) 100%), linear-gradient(to bottom, rgba(0,0,0,0) 60%, rgba(0,0,0,0.45) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
