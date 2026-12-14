import type { Caption } from "@remotion/captions";

export type SceneArchetype =
  | "hero_parallax"
  | "machiavelli_stoic_duel"
  | "tactic_diagram_svg"
  | "kinetic_quote"
  | "weak_vs_stoic_matrix"
  | "law_chapter_card"
  | "psychological_scale"
  | "historical_archive"
  | "data_insight"
  | "stoic_command_cta"
  | "illustration";

export interface BrandPalette {
  primary: string;
  gold: string;
  cyan: string;
  white: string;
  crimson: string;
}

export interface DiagramNode {
  label: string;
  sublabel?: string;
  tone?: "crimson" | "gold" | "cyan" | "neutral";
}

export interface ComparisonSpec {
  leftTitle: string;
  leftItems: string[];
  rightTitle: string;
  rightItems: string[];
}

export interface QuoteSpec {
  text: string;
  author: string;
  era?: string;
}

export interface ScaleSpec {
  leftLabel: string;
  rightLabel: string;
  tilt: number; // -1 (left heavy) to +1 (right heavy)
  verdict: string;
}

export interface ArchiveSpec {
  year: string;
  location: string;
  subject: string;
  note: string;
}

export interface DataInsightSpec {
  value: string;
  label: string;
  subtext: string;
  percent: number; // 0-100
}

export interface SceneSpec {
  id: string;
  fase: string;
  archetype: SceneArchetype;
  startFrame: number;
  durationInFrames: number;
  capitulo?: string;
  lawNumber?: string;
  headline: string;
  subheadline?: string;
  heroImage?: string; // relative path inside public/active_render/
  heroImages?: string[]; // illustration: varias imágenes de la escena, en orden
  highlightWords?: string[];
  diagramNodes?: DiagramNode[];
  comparison?: ComparisonSpec;
  quote?: QuoteSpec;
  scale?: ScaleSpec;
  archive?: ArchiveSpec;
  duel?: { left?: string; right?: string }; // MachiavelliStoicDuel: etiquetas de cada lado
  status?: { before?: string; after?: string }; // TacticDiagram: texto antes / después del corte
  dataInsight?: DataInsightSpec;
}

export interface CaptionWord extends Caption {
  highlight?: "gold" | "crimson" | null;
}

export type RemotionProductionProps = {
  productionId: string;
  pieceId: string;
  format: "16:9" | "9:16";
  language: "en" | "es";
  brandName: string;
  fps: number;
  totalDurationInFrames: number;
  palette: BrandPalette;
  audioMasterPath: string; // relative to public/
  shortCoverPath?: string; // optional frame-0 cover for 9:16 Shorts
  scenes: SceneSpec[];
  captions: CaptionWord[];
};

export const DEFAULT_PALETTE: BrandPalette = {
  primary: "#0B0C10",
  gold: "#E5C158",
  cyan: "#66FCF1",
  white: "#EAEAEA",
  crimson: "#E63946",
};
