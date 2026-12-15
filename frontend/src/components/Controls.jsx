import { useState } from "react";
import { uploadVideo } from "../api.js";

export function ModelSelect({ label = "Model", models, value, onChange }) {
  return (
    <label className="field">
      <span>{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {models.map((m) => (
          <option key={m.name} value={m.name}>
            {m.name} ({m.size_mb} MB)
          </option>
        ))}
      </select>
    </label>
  );
}

export function ConfSlider({ value, onChange }) {
  return (
    <label className="field">
      <span>Confidence {value.toFixed(2)}</span>
      <input type="range" min="0.05" max="0.95" step="0.05" value={value} onChange={(e) => onChange(+e.target.value)} />
    </label>
  );
}

export function VideoPicker({ videos, value, onChange, onUploaded }) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  async function pick(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setBusy(true);
    setErr("");
    try {
      const v = await uploadVideo(file);
      await onUploaded();
      onChange(v.id);
    } catch (ex) {
      setErr(ex.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="field">
      <span>Video</span>
      <div className="row">
        <select value={value} onChange={(e) => onChange(e.target.value)}>
          <option value="">Select a video…</option>
          {videos.map((v) => (
            <option key={v.id} value={v.id}>
              {v.filename} ({v.size_mb} MB)
            </option>
          ))}
        </select>
        <label className="btn ghost">
          {busy ? "Uploading…" : "Upload"}
          <input type="file" accept="video/*" hidden onChange={pick} disabled={busy} />
        </label>
      </div>
      {err && <small className="err">{err}</small>}
    </div>
  );
}

export function StatChips({ counts = {}, violating = [] }) {
  const entries = Object.entries(counts);
  if (!entries.length) return <small className="muted">No detections</small>;
  return (
    <div className="chips">
      {entries.map(([label, n]) => (
        <span key={label} className={violating.includes(label) ? "chip bad" : "chip"}>
          {label} × {n}
        </span>
      ))}
    </div>
  );
}
