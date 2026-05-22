import { useEffect, useState } from "react";
import ReactMarkdown from "react-markdown";

export default function NoteDetail({ id, onBack, onSelect }) {
  const [note, setNote] = useState(null);
  const [relationships, setRelationships] = useState([]);
  const [error, setError] = useState(null);

  useEffect(() => {
    setNote(null);
    setRelationships([]);
    setError(null);
    Promise.all([
      fetch(`/api/notes/${encodeURIComponent(id)}`).then((r) => {
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        return r.json();
      }),
      fetch(`/api/notes/${encodeURIComponent(id)}/relationships`).then((r) =>
        r.ok ? r.json() : { relationships: [] }
      ),
    ])
      .then(([noteData, relData]) => {
        setNote(noteData);
        setRelationships(relData.relationships || []);
      })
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

      {relationships.length > 0 && (
        <section className="related-notes">
          <h3>Related notes</h3>
          <ul className="related-list">
            {relationships.map((r) => (
              <li key={r.id} className="related-item">
                <button
                  className="related-link"
                  onClick={() => onSelect && onSelect(r.note_b)}
                >
                  {r.note_b_title}
                </button>
                <span className="related-meta">
                  <span className="domain-pill small">{r.note_b_domain}</span>
                  <span className="rel-type">{r.type.replace("_", " ")}</span>
                  <span className="muted">· {r.description}</span>
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </article>
  );
}
