export default function Sidebar({ domains, tags, filter, onFilter }) {
  return (
    <aside className="sidebar">
      <h1 className="brand">Second Brain</h1>

      <button
        className={`filter-clear ${!filter.domain && !filter.tag ? "active" : ""}`}
        onClick={() => onFilter({ domain: null, tag: null })}
      >
        All notes
      </button>

      <section>
        <h2>Domains</h2>
        <ul>
          {domains.map((d) => (
            <li key={d.name}>
              <button
                className={filter.domain === d.name ? "active" : ""}
                onClick={() => onFilter({ domain: d.name, tag: null })}
              >
                <span>{d.name}</span>
                <span className="count">{d.count}</span>
              </button>
            </li>
          ))}
          {domains.length === 0 && <li className="empty">No notes yet</li>}
        </ul>
      </section>

      <section>
        <h2>Tags</h2>
        <ul>
          {tags.map((t) => (
            <li key={t.name}>
              <button
                className={filter.tag === t.name ? "active" : ""}
                onClick={() => onFilter({ domain: null, tag: t.name })}
              >
                <span>{t.name}</span>
                <span className="count">{t.count}</span>
              </button>
            </li>
          ))}
          {tags.length === 0 && <li className="empty">—</li>}
        </ul>
      </section>
    </aside>
  );
}
