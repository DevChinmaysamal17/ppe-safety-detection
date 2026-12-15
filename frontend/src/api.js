import { useCallback, useEffect, useState } from "react";


export const BASE = import.meta.env.VITE_API_URL || "";

export async function api(path, opts) {
  const res = await fetch(BASE + path, opts);
  if (!res.ok) {
    let msg = res.statusText;
    try {
      msg = (await res.json()).detail || msg;
    } catch { }
    throw new Error(msg);
  }
  return res.json();
}

export const streamUrl = (id, model, conf, stride, nonce) =>
  `${BASE}/api/videos/${id}/stream?model=${encodeURIComponent(model)}&conf=${conf}&stride=${stride}&_=${nonce}`;

export const snapshotUrl = (name) => `${BASE}/api/snapshots/${name}`;

export function uploadVideo(file) {
  const fd = new FormData();
  fd.append("video", file);
  return api("/api/videos", { method: "POST", body: fd });
}

export function useModels() {
  const [state, setState] = useState({ models: [], default: "", error: "" });
  useEffect(() => {
    api("/api/models")
      .then((d) => setState({ models: d.models, default: d.default || "", error: "" }))
      .catch((e) => setState((s) => ({ ...s, error: e.message })));
  }, []);
  return state;
}

export function useVideos() {
  const [videos, setVideos] = useState([]);
  const refresh = useCallback(() => api("/api/videos").then(setVideos).catch(() => { }), []);
  useEffect(() => {
    refresh();
  }, [refresh]);
  return { videos, refresh };
}

// Polls live stats while a stream is running.
export function useStats(videoId, model, active) {
  const [stats, setStats] = useState(null);
  useEffect(() => {
    if (!active || !videoId || !model) return;
    setStats(null);
    const tick = () =>
      api(`/api/videos/${videoId}/stats?model=${encodeURIComponent(model)}`)
        .then(setStats)
        .catch(() => { });
    tick();
    const t = setInterval(tick, 700);
    return () => clearInterval(t);
  }, [videoId, model, active]);
  return stats;
}

export const cameraStreamUrl = (model, conf, cameraIndex = 0, nonce = Date.now()) =>
  `${BASE}/api/camera/stream?model=${encodeURIComponent(model)}&conf=${conf}&camera_index=${cameraIndex}&_=${nonce}`;