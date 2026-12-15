import { useEffect, useState } from "react";
import { api, useModels } from "../api.js";
import { ConfSlider, ModelSelect, StatChips } from "../components/Controls.jsx";

export default function ImagePage() {
  const { models, default: defaultModel } = useModels();
  const [model, setModel] = useState("");
  const [conf, setConf] = useState(0.25);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => {
    if (!model && defaultModel) setModel(defaultModel);
  }, [defaultModel, model]);

  async function run(e) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    setBusy(true);
    setErr("");
    const fd = new FormData();
    fd.append("file", file);
    try {
      setResult(await api(`/api/detect/image?model=${encodeURIComponent(model)}&conf=${conf}`, { method: "POST", body: fd }));
    } catch (ex) {
      setErr(ex.message);
    } finally {
      setBusy(false);
    }
  }

  const violating = result ? result.detections.filter((d) => d.violation).map((d) => d.label) : [];

  return (
    <>
      <section className="controls">
        <ModelSelect models={models} value={model} onChange={setModel} />
        <ConfSlider value={conf} onChange={setConf} />
        <label className="btn">
          {busy ? "Detecting…" : "Choose image"}
          <input type="file" accept="image/*" hidden onChange={run} disabled={busy || !model} />
        </label>
      </section>
      {err && <div className="banner err">{err}</div>}
      {result && (
        <div className="panel">
          <div className="viewer"><img src={result.image} alt="result" /></div>
          <StatChips counts={result.counts} violating={violating} />
          <table>
            <thead><tr><th>Class</th><th>Confidence</th><th>Status</th></tr></thead>
            <tbody>
              {result.detections.map((d, i) => (
                <tr key={i}>
                  <td>{d.label}</td>
                  <td>{(d.conf * 100).toFixed(0)}%</td>
                  <td className={d.violation ? "bad-text" : ""}>{d.violation ? "Violation" : "OK"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
