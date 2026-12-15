import { StatChips } from "./Controls.jsx";

export default function StreamPanel({ title, src, stats }) {
  const pct = stats && stats.total ? Math.min(100, Math.round((stats.frame / stats.total) * 100)) : 0;
  const violPct = stats && stats.processed ? Math.round((stats.violation_frames / stats.processed) * 100) : 0;
  const done = stats && !stats.running && stats.processed > 0;

  return (
    <div className="panel">
      {title && <h3>{title}</h3>}
      <div className="viewer">
        {src ? <img src={src} alt="annotated stream" /> : <div className="placeholder">Pick a video and press Start</div>}
      </div>
      {src && stats && (
        <>
          <div className="progress">
            <div style={{ width: `${done ? 100 : pct}%` }} />
          </div>
          <div className="kpis">
            <div>
              <b>{stats.fps}</b>
              <small>FPS</small>
            </div>
            <div>
              <b>{stats.processed}</b>
              <small>frames processed</small>
            </div>
            <div className={stats.violation_frames ? "bad" : ""}>
              <b>{violPct}%</b>
              <small>frames with violations</small>
            </div>
            <div>
              <b>{done ? "Done" : "Running"}</b>
              <small>{pct}% of video</small>
            </div>
          </div>
          <h4>In current frame</h4>
          <StatChips counts={stats.current} violating={stats.violating_labels} />
          <h4>Peak per frame</h4>
          <StatChips counts={stats.peak} violating={stats.violating_labels} />
        </>
      )}
    </div>
  );
}
