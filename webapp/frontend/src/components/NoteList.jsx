export default function NoteList({ notes, loading, filter, onSelect }) {
  const title = filter.domain
    ? `Domain: ${filter.domain}`
    : filter.tag
    ? `Tag: ${filter.tag}`
    : "All notes";

  return (
    <div className="note-list">
      <header className="list-header">
        <h2>{title}</h2>
        <span className="count">{notes.length}</span>
      </header>

      {loading && <p className="muted">Loading…</p>}
      {!loading && notes.length === 0 && (
        <p className="muted">No notes match this filter.</p>
      )}

      <ul>
        {notes.map((n) => (
          <li key={n.id}>
            <button className="note-card" onClick={() => onSelect(n.id)}>
              <div className="note-card-title">{n.title}</div>
              <div className="note-card-meta">
                <span className="domain-pill">{n.domain}</span>
                <span className="muted">{n.created_at?.slice(0, 10)}</span>
                {n.tags.slice(0, 5).map((t) => (
                  <span key={t} className="tag-pill">
                    {t}
                  </span>
                ))}
              </div>
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
