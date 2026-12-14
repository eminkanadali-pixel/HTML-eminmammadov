export type TabDef = { id: string; label: string; icon: string };

export const TABS: TabDef[] = [
  { id: "home", label: "Ana", icon: "home" },
  { id: "all", label: "Bütün elanlar", icon: "layers" },
  { id: "jobs_az", label: "İş · AZ", icon: "briefcase" },
  { id: "jobs_remote", label: "Remote", icon: "globe" },
  { id: "news_az", label: "Xəbər · AZ", icon: "newspaper" },
  { id: "news_tech", label: "Texno", icon: "cpu" },
  { id: "learning", label: "Öyrənmə", icon: "graduation" },
  { id: "places", label: "Məkanlar", icon: "pin" },
  { id: "abroad_jobs", label: "Xaricdə iş", icon: "plane" },
  { id: "abroad_education", label: "Xaricdə təhsil", icon: "school" },
  { id: "applied", label: "Müraciət", icon: "clipboard" },
  { id: "starred", label: "Ulduzlar", icon: "star" },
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
