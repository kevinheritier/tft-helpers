import { useEffect, useState } from "react";
import { api, ItemEntry, UnitEntry } from "../api.ts";
import { usePatch, formatUnit } from "../hooks.ts";

export default function UnitItems() {
  const patch = usePatch();
  const [units, setUnits] = useState<UnitEntry[]>([]);
  const [selected, setSelected] = useState<string>("");
  const [items, setItems] = useState<ItemEntry[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!patch) return;
    api.units(patch).then(setUnits);
  }, [patch]);

  useEffect(() => {
    if (!selected || !patch) return;
    setLoading(true);
    api.unitItems(selected, patch).then(setItems).finally(() => setLoading(false));
  }, [selected, patch]);

  const filtered = units.filter((u) =>
    formatUnit(u.character_id).toLowerCase().includes(search.toLowerCase())
  );

  return (
    <>
      <h2>Best Items by Unit — Patch {patch}</h2>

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
            className={`chip ${selected === u.character_id ? "selected" : ""}`}
            onClick={() => setSelected(u.character_id)}
          >
            {formatUnit(u.character_id)}
          </button>
        ))}
      </div>

      {selected && (
        <>
          <h2 style={{ marginTop: "1.5rem" }}>
            Items for <span className="unit-tag">{formatUnit(selected)}</span>
          </h2>

          {loading ? (
            <div className="loading">Loading...</div>
          ) : items.length === 0 ? (
            <div className="empty">No item data (need more games).</div>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>#</th>
                  <th>Items</th>
                  <th>Avg Place</th>
                  <th>Games</th>
                </tr>
              </thead>
              <tbody>
                {items.map((item, i) => (
                  <tr key={i}>
                    <td>{i + 1}</td>
                    <td>
                      {item.items.map((it, j) => (
                        <span key={j} className="item-tag">{it}</span>
                      ))}
                    </td>
                    <td>
                      <span className={`placement ${item.avg_placement <= 4 ? "good" : "bad"}`}>
                        {item.avg_placement}
                      </span>
                    </td>
                    <td>{item.games}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </>
  );
}
