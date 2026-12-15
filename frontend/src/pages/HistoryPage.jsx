import { useEffect, useState } from "react";
import { api, snapshotUrl } from "../api.js";

const fmt = (iso) => (iso ? new Date(iso).toLocaleString() : "—");

export default function HistoryPage() {
  const [rows, setRows] = useState([]);
  const [open, setOpen] = useState(null);
  const [err, setErr] = useState("");

  useEffect(() => {
    api("/api/history").then(setRows).catch((e) => setErr(e.message));
  }, []);

  const toggle = async (id) => {
    if (open?.id === id) return setOpen(null);
    try {
      setOpen(await api(`/api/history/${id}`));
    } catch (e) {
      setErr(e.message);
    }
  };

  return (
    <>
      {err && <div className="banner err">{err}</div>}
      <table>
        <thead>
          <tr><th>When</th><th>Type</th><th>Model</th><th>Frames</th><th>Violation frames</th><th>Snapshots</th></tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className="clickable" onClick={() => toggle(r.id)}>
              <td>{fmt(r.started_at)}</td>
              <td>{r.kind}</td>
              <td>{r.model}</td>
              <td>{r.frames}</td>
              <td className={r.violation_frames ? "bad-text" : ""}>{r.violation_frames}</td>
              <td>{r.event_count}</td>
            </tr>
          ))}
          {!rows.length && (
            <tr><td colSpan="6" className="muted">No sessions yet. Run a video or image first.</td></tr>
          )}
        </tbody>
      </table>
      {open && (
        <div className="panel">
          <h3>Violation snapshots</h3>
          {open.events.length ? (
            <div className="gallery">
              {open.events.map((e) => (
                <figure key={e.snapshot}>
                  <img src={snapshotUrl(e.snapshot)} alt="violation" loading="lazy" />
                  <figcaption>{e.t_sec}s · {e.labels.join(", ")}</figcaption>
                </figure>
              ))}
            </div>
          ) : (
            <small className="muted">No violations recorded in this session.</small>
          )}
        </div>
      )}
    </>
  );
}
