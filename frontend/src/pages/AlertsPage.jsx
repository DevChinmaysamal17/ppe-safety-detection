import { useCallback, useEffect, useState } from "react";
import { api, snapshotUrl, useModels } from "../api.js";
import "./alerts.css";

const VIOLATION_RE = /^(no|without|missing)[\s_-]/i;
const fmt = (iso) => (iso ? new Date(iso).toLocaleString() : "");

function Num({ label, hint, value, onChange, step = 1, min = 0 }) {
  return (
    <label className="field">
      <span>{label}</span>
      <input type="number" className="num" value={value} step={step} min={min}
             onChange={(e) => onChange(e.target.value === "" ? "" : +e.target.value)} />
      <small className="muted">{hint}</small>
    </label>
  );
}

export default function AlertsPage() {
  const { models } = useModels();
  const [status, setStatus] = useState(null);
  const [cfg, setCfg] = useState(null);
  const [history, setHistory] = useState([]);
  const [msg, setMsg] = useState(null); // {ok, text}
  const [busy, setBusy] = useState(false);

  const loadHistory = useCallback(() => api("/api/alerts").then(setHistory).catch(() => {}), []);

  useEffect(() => {
    api("/api/alerts/status")
      .then((s) => { setStatus(s); setCfg(s.settings); })
      .catch((e) => setMsg({ ok: false, text: `API not reachable: ${e.message}` }));
    loadHistory();
    const t = setInterval(loadHistory, 5000);
    return () => clearInterval(t);
  }, [loadHistory]);

  const violationClasses = [...new Set(models.flatMap((m) => m.classes || []).filter((c) => VIOLATION_RE.test(c)))];

  if (!cfg) return msg ? <div className="banner err">{msg.text}</div> : null;

  const set = (k, v) => setCfg((c) => ({ ...c, [k]: v }));
  const selected = cfg.labels || [];
  const toggleLabel = (l) =>
    set("labels", selected.includes(l) ? selected.filter((x) => x !== l) : [...selected, l]);

  async function save() {
    setBusy(true);
    try {
      const body = { ...cfg, labels: selected };
      const r = await api("/api/alerts/settings", {
        method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
      });
      setCfg(r.settings);
      setMsg({ ok: true, text: "Saved. Running streams pick this up within a second." });
    } catch (e) {
      setMsg({ ok: false, text: e.message });
    } finally {
      setBusy(false);
    }
  }

  async function test() {
    setBusy(true);
    try {
      const r = await api("/api/alerts/test", { method: "POST" });
      setMsg({ ok: r.ok, text: r.ok ? "Test message sent. Check Telegram." : r.detail });
    } catch (e) {
      setMsg({ ok: false, text: e.message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className={status.telegram_configured ? "banner ok" : "banner"}>
        {status.telegram_configured ? (
          "Telegram is connected."
        ) : (
          <>
            Telegram is not set up, so alerts are only logged below. Create a bot with <b>@BotFather</b>, message your
            bot once, find your chat id (open <code>api.telegram.org/bot&lt;TOKEN&gt;/getUpdates</code>), then start the
            backend with <code>PPE_TELEGRAM_TOKEN</code> and <code>PPE_TELEGRAM_CHAT_ID</code> set.
          </>
        )}
      </div>

      <section className="panel">
        <h3>When to alert (video and live camera only)</h3>
        <label className="switch">
          <input type="checkbox" checked={cfg.enabled} onChange={(e) => set("enabled", e.target.checked)} />
          <span>Alerts enabled</span>
        </label>
        <div className="form-grid">
          <Num label="Violation must last (seconds)" hint="Ignores brief glitches" value={cfg.min_duration_sec}
               onChange={(v) => set("min_duration_sec", v)} step={1} />
          <Num label="Minimum violations at once" hint="1 = any single violation" value={cfg.min_count}
               onChange={(v) => set("min_count", v)} min={1} />
          <Num label="Cooldown between alerts (seconds)" hint="Reminder rate if it keeps happening" value={cfg.cooldown_sec}
               onChange={(v) => set("cooldown_sec", v)} step={10} />
          <label className="field">
            <span>Minimum confidence {Number(cfg.min_conf).toFixed(2)}</span>
            <input type="range" min="0.05" max="0.95" step="0.05" value={cfg.min_conf}
                   onChange={(e) => set("min_conf", +e.target.value)} />
            <small className="muted">Higher = fewer false alarms, may miss some</small>
          </label>
        </div>

        <h4>Which violations trigger alerts</h4>
        <div className="chips">
          {violationClasses.map((l) => (
            <label key={l} className={!selected.length || selected.includes(l) ? "chip pick on" : "chip pick"}>
              <input type="checkbox" hidden checked={selected.includes(l)} onChange={() => toggleLabel(l)} />
              {l}
            </label>
          ))}
        </div>
        <small className="muted">None selected = all violation classes.</small>

        <div className="actions">
          <button className="btn" onClick={save} disabled={busy}>Save</button>
          <button className="btn ghost" onClick={test} disabled={busy || !status.telegram_configured}>
            Send test alert
          </button>
        </div>
        {msg && <div className={msg.ok ? "banner ok" : "banner err"}>{msg.text}</div>}
      </section>

      <h3>Alert history</h3>
      <table>
        <thead>
          <tr><th>When</th><th>Source</th><th>Violations</th><th>Lasted</th><th>Status</th><th>Snapshot</th></tr>
        </thead>
        <tbody>
          {history.map((a) => (
            <tr key={a.id}>
              <td>{fmt(a.created_at)}</td>
              <td>{a.source}</td>
              <td>{Object.entries(a.labels).map(([l, n]) => `${l} ×${n}`).join(", ")}</td>
              <td>{Math.round(a.duration_sec)}s</td>
              <td>
                <span className={`status ${a.status}`}>{a.status}</span>
                {a.detail && <small className="muted"> {a.detail}</small>}
              </td>
              <td>{a.snapshot && <a href={snapshotUrl(a.snapshot)} target="_blank" rel="noreferrer">
                <img className="thumb" src={snapshotUrl(a.snapshot)} alt="" loading="lazy" /></a>}</td>
            </tr>
          ))}
          {!history.length && <tr><td colSpan="6" className="muted">No alerts yet.</td></tr>}
        </tbody>
      </table>
    </>
  );
}
