import { useEffect, useState } from "react";
import {
  cameraStreamUrl,
  streamUrl,
  useModels,
  useStats,
  useVideos,
} from "../api.js";
import {
  ConfSlider,
  ModelSelect,
  VideoPicker,
} from "../components/Controls.jsx";
import StreamPanel from "../components/StreamPanel.jsx";

export default function LivePage() {
  const { models, default: defaultModel, error } = useModels();
  const { videos, refresh } = useVideos();

  const [sourceType, setSourceType] = useState("video");
  const [videoId, setVideoId] = useState("");
  const [model, setModel] = useState("");
  const [conf, setConf] = useState(0.25);
  const [stride, setStride] = useState(1);
  const [cameraIndex, setCameraIndex] = useState(0);
  const [src, setSrc] = useState(null);

  useEffect(() => {
    if (!model && defaultModel) {
      setModel(defaultModel);
    }
  }, [defaultModel, model]);

  const stats = useStats(
    videoId,
    model,
    sourceType === "video" && Boolean(src),
  );

  function stop() {
    setSrc(null);
  }

  function startVideo() {
    if (!videoId || !model) return;

    setSrc(
      streamUrl(
        videoId,
        model,
        conf,
        stride,
        Date.now(),
      ),
    );
  }

  function startCamera() {
    if (!model) return;

    setSrc(
      cameraStreamUrl(
        model,
        conf,
        cameraIndex,
        Date.now(),
      ),
    );
  }

  function start() {
    if (sourceType === "camera") {
      startCamera();
    } else {
      startVideo();
    }
  }

  return (
    <>
      {error && (
        <div className="banner err">
          API not reachable: {error}
        </div>
      )}

      <section className="controls">
        <label className="field">
          <span>Source</span>

          <select
            value={sourceType}
            onChange={(event) => {
              stop();
              setSourceType(event.target.value);
            }}
          >
            <option value="video">Uploaded video</option>
            <option value="camera">Device camera</option>
          </select>
        </label>

        <ModelSelect
          models={models}
          value={model}
          onChange={(value) => {
            stop();
            setModel(value);
          }}
        />

        <ConfSlider
          value={conf}
          onChange={setConf}
        />

        {sourceType === "video" && (
          <>
            <VideoPicker
              videos={videos}
              value={videoId}
              onChange={(value) => {
                stop();
                setVideoId(value);
              }}
              onUploaded={refresh}
            />

            <label className="field">
              <span>
                Process every {stride} frame
                {stride > 1 ? "s" : ""}
              </span>

              <input
                type="range"
                min="1"
                max="6"
                value={stride}
                onChange={(event) =>
                  setStride(Number(event.target.value))
                }
              />
            </label>
          </>
        )}

        {sourceType === "camera" && (
          <label className="field">
            <span>Camera</span>

            <select
              value={cameraIndex}
              onChange={(event) =>
                setCameraIndex(Number(event.target.value))
              }
            >
              <option value="0">Default camera</option>
              <option value="1">Camera 1</option>
              <option value="2">Camera 2</option>
            </select>
          </label>
        )}

        {src ? (
          <button
            className="btn danger"
            onClick={stop}
          >
            Stop
          </button>
        ) : (
          <button
            className="btn"
            onClick={start}
            disabled={
              !model ||
              (sourceType === "video" && !videoId)
            }
          >
            Start detection
          </button>
        )}
      </section>

      <StreamPanel
        src={src}
        stats={sourceType === "video" ? stats : null}
        title={
          sourceType === "camera"
            ? "Device camera detection"
            : "Video detection"
        }
      />
    </>
  );
}