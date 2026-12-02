import React from "react";
import { Audio } from "@remotion/media";
import { staticFile } from "remotion";

interface AudioLayerProps {
  audioMasterPath: string;
}

export const AudioLayer: React.FC<AudioLayerProps> = ({ audioMasterPath }) => {
  if (!audioMasterPath) {
    return null;
  }
  return <Audio src={staticFile(audioMasterPath)} volume={1} />;
};
