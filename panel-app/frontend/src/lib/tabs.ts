export type TabDef = { id: string; label: string; icon: string; group?: string };

export const TABS: TabDef[] = [
  { id: "home", label: "Ana", icon: "home", group: "Əsas" },
  { id: "all", label: "Bütün elanlar", icon: "layers", group: "Əsas" },
  { id: "jobs_az", label: "İş · AZ", icon: "briefcase", group: "Karyera" },
  { id: "jobs_remote", label: "Remote", icon: "globe", group: "Karyera" },
  { id: "news_az", label: "Xəbər · AZ", icon: "newspaper", group: "Monitorinq" },
  { id: "news_tech", label: "Texno", icon: "cpu", group: "Monitorinq" },
  { id: "learning", label: "Öyrənmə", icon: "graduation", group: "Monitorinq" },
  { id: "places", label: "Məkanlar", icon: "pin", group: "Monitorinq" },
  { id: "abroad_jobs", label: "Xaricdə iş", icon: "plane", group: "Karyera" },
  { id: "abroad_education", label: "Xaricdə təhsil", icon: "school", group: "Karyera" },
  { id: "companies", label: "Şirkətlər", icon: "briefcase", group: "Karyera" },
  { id: "applied", label: "Müraciət", icon: "clipboard", group: "Karyera" },
  { id: "starred", label: "Ulduzlar", icon: "star", group: "Karyera" },
  { id: "kanban", label: "Kanban", icon: "kanban", group: "İdarəetmə" },
  { id: "calendar", label: "Təqvim", icon: "calendar", group: "İdarəetmə" },
  { id: "settings", label: "Ayarlar", icon: "settings", group: "Sistem" },
];

export const DASHBOARD_SECTION_IDS = [
  "jobs_az",
  "jobs_remote",
  "news_az",
  "news_tech",
  "learning",
  "places",
  "abroad_jobs",
  "abroad_education",
] as const;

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
