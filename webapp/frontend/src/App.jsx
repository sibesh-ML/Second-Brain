import { useEffect, useState, useCallback } from "react";
import Sidebar from "./components/Sidebar.jsx";
import NoteList from "./components/NoteList.jsx";
import NoteDetail from "./components/NoteDetail.jsx";
import SearchResults from "./components/SearchResults.jsx";
import FindingsList from "./components/FindingsList.jsx";

export default function App() {
  const [domains, setDomains] = useState([]);
  const [tags, setTags] = useState([]);
  const [notes, setNotes] = useState([]);
  const [filter, setFilter] = useState({ domain: null, tag: null });
  const [selectedId, setSelectedId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  // Search state
  const [searchQuery, setSearchQuery] = useState("");
  const [activeSearch, setActiveSearch] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [searchLoading, setSearchLoading] = useState(false);

  // Findings state
  const [showFindings, setShowFindings] = useState(false);
  const [findings, setFindings] = useState([]);
  const [findingsLoading, setFindingsLoading] = useState(false);

  useEffect(() => {
    Promise.all([
      fetch("/api/domains").then((r) => r.json()),
      fetch("/api/tags").then((r) => r.json()),
    ])
      .then(([d, t]) => {
        setDomains(d.domains || []);
        setTags(t.tags || []);
      })
      .catch((e) => setError(String(e)));
  }, []);

  useEffect(() => {
    if (activeSearch) return; // don't re-fetch notes when search is active
    setLoading(true);
    const params = new URLSearchParams();
    if (filter.domain) params.set("domain", filter.domain);
    if (filter.tag) params.set("tag", filter.tag);
    fetch(`/api/notes?${params}`)
      .then((r) => r.json())
      .then((data) => {
        setNotes(data.notes || []);
        setLoading(false);
      })
      .catch((e) => {
        setError(String(e));
        setLoading(false);
      });
  }, [filter, activeSearch]);

  const runSearch = useCallback((q) => {
    if (!q.trim()) return;
    setActiveSearch(q.trim());
    setSelectedId(null);
    setSearchLoading(true);
    fetch(`/api/search?q=${encodeURIComponent(q.trim())}&k=20`)
      .then(async (r) => {
        const text = await r.text();
        let data;
        try { data = JSON.parse(text); } catch { throw new Error(text.slice(0, 200)); }
        if (!r.ok) throw new Error(data.detail || `HTTP ${r.status}`);
        return data;
      })
      .then((data) => {
        setSearchResults(data.results || []);
        setSearchLoading(false);
      })
      .catch((e) => {
        setError(String(e));
        setSearchLoading(false);
      });
  }, []);

  const clearSearch = () => {
    setActiveSearch("");
    setSearchQuery("");
    setSearchResults([]);
  };

  const handleFilterChange = (f) => {
    setFilter(f);
    setSelectedId(null);
    setShowFindings(false);
    clearSearch();
  };

  const openFindings = () => {
    setShowFindings(true);
    setSelectedId(null);
    clearSearch();
    setFindingsLoading(true);
    fetch("/api/findings")
      .then((r) => r.json())
      .then((data) => {
        setFindings(data.findings || []);
        setFindingsLoading(false);
      })
      .catch(() => setFindingsLoading(false));
  };

  return (
    <div className="app">
      <Sidebar
        domains={domains}
        tags={tags}
        filter={filter}
        onFilter={handleFilterChange}
        showFindings={showFindings}
        onFindings={openFindings}
      />
      <main className="main">
        <div className="search-bar">
          <input
            type="text"
            placeholder="Search notes…"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && runSearch(searchQuery)}
          />
          <button onClick={() => runSearch(searchQuery)}>Search</button>
          {activeSearch && (
            <button className="clear-btn" onClick={clearSearch}>✕</button>
          )}
        </div>

        {error && <div className="error">Error: {error}</div>}

        {selectedId ? (
          <NoteDetail
            id={selectedId}
            onBack={() => setSelectedId(null)}
            onSelect={setSelectedId}
          />
        ) : activeSearch ? (
          <SearchResults
            query={activeSearch}
            results={searchResults}
            loading={searchLoading}
            onSelect={setSelectedId}
            onClear={clearSearch}
          />
        ) : showFindings ? (
          <div className="findings-view">
            <h2 className="section-title">Findings <span className="count-badge">{findings.length}</span></h2>
            <FindingsList
              findings={findings}
              loading={findingsLoading}
              onSelectNote={(id) => { setShowFindings(false); setSelectedId(id); }}
            />
          </div>
        ) : (
          <NoteList
            notes={notes}
            loading={loading}
            filter={filter}
            onSelect={setSelectedId}
          />
        )}
      </main>
    </div>
  );
}
