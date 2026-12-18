import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { UniversalExplainer } from "./UniversalExplainer";
import { VideoProject } from "./types";

const fallbackProps: VideoProject = {
  topic: "Tech Explainer",
  durationSec: 5,
  chapters: [{ id: "c1", title: "Overview" }],
  scenes: [
    {
      id: "s1",
      chapterId: "c1",
      layout: "chapter",
      chapterNumber: "CHAPTER ONE",
      chapterTitle: "Overview",
      narration: "",
      startSec: 0,
      endSec: 5,
    },
  ],
  captions: [],
};

const calculateMetadata: CalculateMetadataFunction<VideoProject> = ({
  props,
}) => {
  return {
    durationInFrames: Math.max(1, Math.round(props.durationSec * 60)),
  };
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="UniversalExplainer"
      component={UniversalExplainer}
      width={1920}
      height={1080}
      fps={60}
      durationInFrames={300}
      defaultProps={fallbackProps}
      calculateMetadata={calculateMetadata}
    />
  );
};
