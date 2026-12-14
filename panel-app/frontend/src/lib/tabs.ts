export type TabDef = { id: string; label: string; icon: string };

export const TABS: TabDef[] = [
  { id: "home", label: "Ana", icon: "⌂" },
  { id: "all", label: "Bütün elanlar", icon: "🗂" },
  { id: "jobs_az", label: "İş · AZ", icon: "💼" },
  { id: "jobs_remote", label: "Remote", icon: "🌍" },
  { id: "news_az", label: "Xəbər · AZ", icon: "📰" },
  { id: "news_tech", label: "Texno", icon: "💻" },
  { id: "learning", label: "Öyrənmə", icon: "🎓" },
  { id: "places", label: "Məkanlar", icon: "📍" },
  { id: "abroad_jobs", label: "Xaricdə iş", icon: "✈️" },
  { id: "abroad_education", label: "Xaricdə təhsil", icon: "🏫" },
  { id: "applied", label: "Müraciət", icon: "📋" },
  { id: "starred", label: "Ulduzlar", icon: "⭐" },
];

export const ITEM_KINDS = new Set([
  "all",
  "jobs_az",
  "jobs_remote",
  "news_az",
  "news_tech",
  "learning",
  "places",
]);

export function titleForTab(id: string): string {
  return TABS.find((tab) => tab.id === id)?.label || id;
}
