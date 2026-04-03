import { useEffect, useState } from "react";
import { api, CompEntry, Variant } from "../api.ts";
import { usePatch, formatUnit, formatTraits } from "../hooks.ts";

export default function TierList() {
  const patch = usePatch();
  const [comps, setComps] = useState<CompEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState<string | null>(null);
  const [variants, setVariants] = useState<Variant[]>([]);

  useEffect(() => {
    if (!patch) return;
    setLoading(true);
    api.comps(patch).then(setComps).finally(() => setLoading(false));
  }, [patch]);

  const toggleVariants = async (comp: CompEntry) => {
    const key = `${comp.carry_unit}|${comp.active_traits}`;
    if (expanded === key) {
      setExpanded(null);
      return;
    }
    setExpanded(key);
    const v = await api.compVariants(comp.carry_unit, comp.active_traits, patch);
    setVariants(v);
  };

  if (loading) return <div className="loading">Loading compositions...</div>;
  if (comps.length === 0) return <div className="empty">No data for patch {patch}. Run the crawler first.</div>;

  return (
    <>
      <h2>Top Compositions — Patch {patch}</h2>
      <table>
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
          {comps.map((c, i) => {
            const key = `${c.carry_unit}|${c.active_traits}`;
            const isExpanded = expanded === key;
            return (
              <>
                <tr key={key} className="clickable" onClick={() => toggleVariants(c)}>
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
                {isExpanded && (
                  <tr key={`${key}-variants`} className="variants-row">
                    <td colSpan={6}>
                      <div className="variants-list">
                        {variants.length === 0 ? (
                          <div className="loading">Loading variants...</div>
                        ) : (
                          variants.map((v, vi) => (
                            <div key={vi} className="variant-entry">
                              <span style={{ minWidth: "2rem" }}>#{vi + 1}</span>
                              <span>
                                {v.units.map((u) => (
                                  <span key={u} className="unit-tag">{formatUnit(u)}</span>
                                ))}
                              </span>
                              <span className={`placement ${v.avg_placement <= 4 ? "good" : "bad"}`}>
                                avg {v.avg_placement}
                              </span>
                              <span>{v.top4_rate}% top4</span>
                              <span style={{ color: "var(--text-dim)" }}>{v.games} games</span>
                            </div>
                          ))
                        )}
                      </div>
                    </td>
                  </tr>
                )}
              </>
            );
          })}
        </tbody>
      </table>
    </>
  );
}
