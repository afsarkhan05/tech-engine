import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { UniversalExplainer } from "./UniversalExplainer";
import { Thumbnail } from "./Thumbnail";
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
    fps: props.fps ?? 30,
    durationInFrames: Math.max(1, Math.round(props.durationSec * (props.fps ?? 30))),
  };
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
    <Composition
      id="Thumbnail"
      component={Thumbnail}
      width={1280}
      height={720}
      fps={30}
      durationInFrames={1}
      defaultProps={fallbackProps}
    />
    <Composition
      id="UniversalExplainer"
      component={UniversalExplainer}
      width={1920}
      height={1080}
      fps={30}
      durationInFrames={300}
      defaultProps={fallbackProps}
      calculateMetadata={calculateMetadata}
    />
    </>
  );
};
