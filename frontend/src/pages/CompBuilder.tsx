import { useEffect, useState } from "react";
import { api, CompEntry, UnitEntry } from "../api.ts";
import { usePatch, formatUnit, formatTraits } from "../hooks.ts";

export default function CompBuilder() {
  const patch = usePatch();
  const [units, setUnits] = useState<UnitEntry[]>([]);
  const [selectedUnits, setSelectedUnits] = useState<string[]>([]);
  const [itemInput, setItemInput] = useState("");
  const [selectedItems, setSelectedItems] = useState<string[]>([]);
  const [results, setResults] = useState<CompEntry[]>([]);
  const [loading, setLoading] = useState(false);
  const [search, setSearch] = useState("");

  useEffect(() => {
    if (!patch) return;
    api.units(patch).then(setUnits);
  }, [patch]);

  const toggleUnit = (id: string) => {
    setSelectedUnits((prev) =>
      prev.includes(id) ? prev.filter((u) => u !== id) : [...prev, id]
    );
  };

  const addItem = () => {
    const trimmed = itemInput.trim();
    if (trimmed && !selectedItems.includes(trimmed)) {
      setSelectedItems((prev) => [...prev, trimmed]);
      setItemInput("");
    }
  };

  const removeItem = (item: string) => {
    setSelectedItems((prev) => prev.filter((i) => i !== item));
  };

  const doSearch = async () => {
    if (selectedUnits.length === 0 && selectedItems.length === 0) return;
    setLoading(true);
    try {
      const data = await api.suggest(patch, selectedUnits, selectedItems);
      setResults(data);
    } finally {
      setLoading(false);
    }
  };

  const filtered = units.filter((u) =>
    formatUnit(u.character_id).toLowerCase().includes(search.toLowerCase())
  );

  return (
    <>
      <h2>Comp Builder — Patch {patch}</h2>
      <p style={{ color: "var(--text-dim)", marginBottom: "1rem" }}>
        Select the units and items you want to play, and find the best comps that include them.
      </p>

      <h3 style={{ fontSize: "0.95rem", marginBottom: "0.5rem" }}>Units</h3>
      <input
        className="search-input"
        placeholder="Search units..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />
      <div className="chip-container">
        {filtered.slice(0, 40).map((u) => (
          <button
            key={u.character_id}
            className={`chip ${selectedUnits.includes(u.character_id) ? "selected" : ""}`}
            onClick={() => toggleUnit(u.character_id)}
          >
            {formatUnit(u.character_id)}
          </button>
        ))}
      </div>

      <h3 style={{ fontSize: "0.95rem", margin: "1rem 0 0.5rem" }}>Items</h3>
      <div style={{ display: "flex", gap: "0.5rem", marginBottom: "0.5rem" }}>
        <input
          className="search-input"
          style={{ marginBottom: 0 }}
          placeholder="Type item name and press Enter..."
          value={itemInput}
          onChange={(e) => setItemInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && addItem()}
        />
      </div>
      <div className="chip-container">
        {selectedItems.map((item) => (
          <span key={item} className="chip selected" onClick={() => removeItem(item)}>
            {item} <span className="remove">x</span>
          </span>
        ))}
      </div>

      <button
        className="chip selected"
        style={{ marginTop: "1rem", padding: "0.5rem 1.5rem", fontSize: "1rem" }}
        onClick={doSearch}
        disabled={selectedUnits.length === 0 && selectedItems.length === 0}
      >
        Find Best Comps
      </button>

      {loading && <div className="loading" style={{ marginTop: "1rem" }}>Searching...</div>}

      {results.length > 0 && (
        <table style={{ marginTop: "1.5rem" }}>
          <thead>
            <tr>
              <th>#</th>
              <th>Carry</th>
              <th>Traits</th>
              <th>Avg Place</th>
              <th>Top 4%</th>
              <th>Games</th>
            </tr>
          </thead>
          <tbody>
            {results.map((c, i) => (
              <tr key={i}>
                <td>{i + 1}</td>
                <td><span className="unit-tag">{formatUnit(c.carry_unit)}</span></td>
                <td>
                  {formatTraits(c.active_traits).map((t) => (
                    <span key={t.name} className="trait-tag">
                      {t.count} {t.name}
                    </span>
                  ))}
                </td>
                <td>
                  <span className={`placement ${c.avg_placement <= 4 ? "good" : "bad"}`}>
                    {c.avg_placement}
                  </span>
                </td>
                <td>{c.top4_rate}%</td>
                <td>{c.games}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {!loading && results.length === 0 && (selectedUnits.length > 0 || selectedItems.length > 0) && (
        <div className="empty" style={{ marginTop: "1rem" }}>
          Click "Find Best Comps" to search.
        </div>
      )}
    </>
  );
}
