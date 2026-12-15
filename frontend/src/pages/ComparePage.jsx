import { useEffect, useState } from "react";
import { api, streamUrl, useModels, useStats, useVideos } from "../api.js";
import { ConfSlider, ModelSelect, StatChips, VideoPicker } from "../components/Controls.jsx";
import StreamPanel from "../components/StreamPanel.jsx";

function classWarning(models, a, b) {
  const ca = models.find((m) => m.name === a)?.classes;
  const cb = models.find((m) => m.name === b)?.classes;
  if (!ca || !cb) return "";
  const A = new Set(ca.map((c) => c.toLowerCase()));
  const B = new Set(cb.map((c) => c.toLowerCase()));
  const onlyA = [...A].filter((c) => !B.has(c));
  const onlyB = [...B].filter((c) => !A.has(c));
  if (!onlyA.length && !onlyB.length) return "";
  return `Class lists differ — only in ${a}: ${onlyA.join(", ") || "—"} | only in ${b}: ${onlyB.join(", ") || "—"}`;
}

function ImageCompare({ models, a, b, conf }) {
  const [results, setResults] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  async function run(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setBusy(true);
    setErr("");
    const fd = new FormData();
    fd.append("file", file);
    try {
      const d = await api(`/api/compare/image?models=${encodeURIComponent(a + "," + b)}&conf=${conf}`, {
        method: "POST",
        body: fd,
      });
      setResults(d.results);
    } catch (ex) {
      setErr(ex.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section>
      <div className="row">
        <h3>Same image, both models</h3>
        <label className="btn ghost">
          {busy ? "Running…" : "Choose image"}
          <input type="file" accept="image/*" hidden onChange={run} disabled={busy || a === b} />
        </label>
      </div>
      {err && <div className="banner err">{err}</div>}
      {results && (
        <div className="grid2">
          {results.map((r) => (
            <div className="panel" key={r.model}>
              <h3>{r.model}</h3>
              <div className="viewer"><img src={r.image} alt={r.model} /></div>
              <StatChips counts={r.counts} violating={r.detections.filter((d) => d.violation).map((d) => d.label)} />
              <small className="muted">{r.detections.length} detections · {r.violation_count} violations</small>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

export default function ComparePage() {
  const { models, default: defaultModel } = useModels();
  const { videos, refresh } = useVideos();
  const [videoId, setVideoId] = useState("");
  const [a, setA] = useState("");
  const [b, setB] = useState("");
  const [conf, setConf] = useState(0.25);
  const [nonce, setNonce] = useState(null);

  useEffect(() => {
    if (models.length && !a) {
      setA(defaultModel || models[0].name);
      setB((models.find((m) => m.name !== (defaultModel || models[0].name)) || models[0]).name);
    }
  }, [models, defaultModel, a]);

  const running = nonce !== null;
  const statsA = useStats(videoId, a, running);
  const statsB = useStats(videoId, b, running);
  const warning = classWarning(models, a, b);

  return (
    <>
      <section className="controls">
        <VideoPicker videos={videos} value={videoId} onChange={(v) => { setNonce(null); setVideoId(v); }} onUploaded={refresh} />
        <ModelSelect label="Model A" models={models} value={a} onChange={(m) => { setNonce(null); setA(m); }} />
        <ModelSelect label="Model B" models={models} value={b} onChange={(m) => { setNonce(null); setB(m); }} />
        <ConfSlider value={conf} onChange={setConf} />
        {running ? (
          <button className="btn danger" onClick={() => setNonce(null)}>Stop</button>
        ) : (
          <button className="btn" onClick={() => setNonce(Date.now())} disabled={!videoId || !a || !b || a === b}>
            Start both
          </button>
        )}
      </section>
      {a && a === b && <div className="banner">Pick two different models.</div>}
      {warning && <div className="banner">{warning}. Detections won't be directly comparable.</div>}
      <div className="grid2">
        <StreamPanel title={`A · ${a}`} src={running ? streamUrl(videoId, a, conf, 1, nonce) : null} stats={statsA} />
        <StreamPanel title={`B · ${b}`} src={running ? streamUrl(videoId, b, conf, 1, nonce) : null} stats={statsB} />
      </div>
      <ImageCompare models={models} a={a} b={b} conf={conf} />
    </>
  );
}
