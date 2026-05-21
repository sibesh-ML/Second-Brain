export default function SearchResults({ query, results, loading, onSelect, onClear }) {
  return (
    <div className="note-list">
      <header className="list-header">
        <h2>Search: <em>{query}</em></h2>
        <button className="back" onClick={onClear}>✕ clear</button>
      </header>

      {loading && <p className="muted">Searching…</p>}
      {!loading && results.length === 0 && (
        <p className="muted">No results for "{query}".</p>
      )}

      <ul>
        {results.map((r) => (
          <li key={r.id}>
            <button className="note-card" onClick={() => onSelect(r.id)}>
              <div className="note-card-title">{r.title || r.id}</div>
              <div className="note-card-meta">
                {r.domain && <span className="domain-pill">{r.domain}</span>}
                {r.created_at && <span className="muted">{r.created_at.slice(0, 10)}</span>}
                <span className="score-pill">{Math.round(r.score * 100)}% match</span>
                {(r.tags || []).slice(0, 4).map((t) => (
                  <span key={t} className="tag-pill">{t}</span>
                ))}
              </div>
              {r.snippet && <div className="snippet">{r.snippet}</div>}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}
