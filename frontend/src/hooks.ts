import { useOutletContext } from "react-router-dom";

interface AppContext {
  patch: string;
}

export function usePatch(): string {
  const { patch } = useOutletContext<AppContext>();
  return patch;
}

export function formatUnit(characterId: string): string {
  // "TFT16_Vayne" → "Vayne"
  const parts = characterId.split("_");
  return parts.length > 1 ? parts.slice(1).join("_") : characterId;
}

function stripPrefix(s: string): string {
  // "TFT16_Bilgewater" → "Bilgewater"
  const parts = s.split("_");
  return parts.length > 1 ? parts.slice(1).join("_") : s;
}

export function formatTraits(traitsStr: string): { name: string; count: number }[] {
  if (!traitsStr) return [];
  return traitsStr
    .split(",")
    .map((t) => {
      const [name, count] = t.split(":");
      return { name: stripPrefix(name), count: parseInt(count) || 0 };
    })
    .filter((t) => t.count > 0)
    .sort((a, b) => b.count - a.count);
}
