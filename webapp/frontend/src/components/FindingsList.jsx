const KIND_LABELS = {
  contradiction: { label: "Contradiction", color: "#e53e3e" },
  gap: { label: "Gap", color: "#d97706" },
  tension: { label: "Tension", color: "#7c3aed" },
  stale: { label: "Stale", color: "#6b7280" },
};

export default function FindingsList({ findings, loading, onSelectNote }) {
  if (loading) return <p className="muted">Loading findings…</p>;
  if (!findings.length)
    return (
      <div className="findings-empty">
        <p className="muted">No findings yet.</p>
        <p className="muted">Run <code>/audit &lt;domain&gt;</code> in Claude Code to analyse a domain.</p>
      </div>
    );

  return (
    <div className="findings-list">
      {findings.map((f) => {
        const kind = KIND_LABELS[f.kind] || { label: f.kind, color: "#6b7280" };
        return (
          <div key={f.id} className="finding-card">
            <div className="finding-header">
              <span className="finding-kind" style={{ color: kind.color }}>
                {kind.label}
              </span>
              <span className="muted">{f.created_at?.slice(0, 10)}</span>
              <span className={`finding-status ${f.status}`}>{f.status}</span>
            </div>
            <p className="finding-content">{f.content}</p>
            {f.related_notes.length > 0 && (
              <div className="finding-notes">
                <span className="muted">Related: </span>
                {f.related_notes.map((nid, i) => (
                  <span key={nid}>
                    <button
                      className="related-link"
                      onClick={() => onSelectNote && onSelectNote(nid)}
                    >
                      {nid}
                    </button>
                    {i < f.related_notes.length - 1 && ", "}
                  </span>
                ))}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}
