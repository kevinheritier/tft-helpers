const BASE = "/api";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) throw new Error(`API error: ${res.status}`);
  return res.json();
}

export interface PatchInfo {
  patch: string;
  match_count: number;
}

export interface CompEntry {
  carry_unit: string;
  active_traits: string;
  avg_placement: number;
  games: number;
  top4_rate: number;
}

export interface Variant {
  units: string[];
  games: number;
  avg_placement: number;
  top4_rate: number;
}

export interface ItemEntry {
  items: string[];
  avg_placement: number;
  games: number;
}

export interface UnitEntry {
  character_id: string;
  appearances: number;
}

export const api = {
  patches: () => get<PatchInfo[]>("/patches"),
  comps: (patch: string) => get<CompEntry[]>(`/comps?patch=${patch}`),
  compVariants: (carry: string, traits: string, patch: string) =>
    get<Variant[]>(
      `/comps/${encodeURIComponent(carry)}/variants?traits=${encodeURIComponent(traits)}&patch=${patch}`
    ),
  unitItems: (characterId: string, patch: string) =>
    get<ItemEntry[]>(`/units/${encodeURIComponent(characterId)}/items?patch=${patch}`),
  units: (patch: string) => get<UnitEntry[]>(`/units?patch=${patch}`),
  suggest: (patch: string, units: string[], items: string[]) =>
    get<CompEntry[]>(
      `/suggest?patch=${patch}&units=${units.join(",")}&items=${items.join(",")}`
    ),
};
