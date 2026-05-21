import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";

export default function NoteDetail({ id, onBack }) {
  const [note, setNote] = useState(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    setNote(null);
    setError(null);
    fetch(`/api/notes/${encodeURIComponent(id)}`)
      .then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      })
      .then(setNote)
      .catch((e) => setError(String(e)));
  }, [id]);

  if (error) return <div className="error">Error: {error}</div>;
  if (!note) return <p className="muted">Loading…</p>;

  return (
    <article className="note-detail">
      <button className="back" onClick={onBack}>
        ← Back
      </button>

      <header className="detail-header">
        <h1>{note.title}</h1>
        <div className="meta-row">
          <span className="domain-pill">{note.domain}</span>
          <span className="muted">{note.created_at?.slice(0, 10)}</span>
          <span className="muted">source: {note.source_type}</span>
          {note.source_url && (
            <a className="source-link" href={note.source_url} target="_blank" rel="noreferrer">
              original
            </a>
          )}
        </div>
        {note.tags.length > 0 && (
          <div className="meta-row">
            {note.tags.map((t) => (
              <span key={t} className="tag-pill">
                {t}
              </span>
            ))}
          </div>
        )}
        {note.key_concepts.length > 0 && (
          <div className="concepts">
            <strong>Key concepts:</strong> {note.key_concepts.join(" · ")}
          </div>
        )}
      </header>

      <div className="markdown-body">
        <ReactMarkdown>{note.body}</ReactMarkdown>
      </div>
    </article>
  );
}
