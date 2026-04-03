import { useEffect, useState } from "react";
import { NavLink, Outlet, useSearchParams } from "react-router-dom";
import { api, PatchInfo } from "./api.ts";

export default function App() {
  const [patches, setPatches] = useState<PatchInfo[]>([]);
  const [searchParams, setSearchParams] = useSearchParams();
  const currentPatch = searchParams.get("patch") || "";

  useEffect(() => {
    api.patches().then((p) => {
      setPatches(p);
      if (!searchParams.get("patch") && p.length > 0) {
        setSearchParams({ patch: p[0].patch });
      }
    }).catch(() => {});
  }, []);

  const setPatch = (patch: string) => {
    setSearchParams({ patch });
  };

  return (
    <>
      <header className="app-header">
        <h1>TFT Helpers</h1>
        <nav>
          <NavLink to={`/?patch=${currentPatch}`} end className={({ isActive }) => isActive ? "active" : ""}>
            Tier List
          </NavLink>
          <NavLink to={`/items?patch=${currentPatch}`} className={({ isActive }) => isActive ? "active" : ""}>
            Item Guide
          </NavLink>
          <NavLink to={`/builder?patch=${currentPatch}`} className={({ isActive }) => isActive ? "active" : ""}>
            Comp Builder
          </NavLink>
        </nav>
        <div className="patch-select">
          <label>Patch:</label>
          <select value={currentPatch} onChange={(e) => setPatch(e.target.value)}>
            {patches.map((p) => (
              <option key={p.patch} value={p.patch}>
                {p.patch} ({p.match_count} games)
              </option>
            ))}
          </select>
        </div>
      </header>
      <main className="page">
        <Outlet context={{ patch: currentPatch }} />
      </main>
    </>
  );
}
