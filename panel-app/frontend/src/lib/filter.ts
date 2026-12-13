import type { Opportunity } from "@/types";

export function matchesOpportunity(
  row: Opportunity,
  q = "",
  country = "",
  level = "",
  funding = "",
): boolean {
  if (country && row.country !== country) return false;
  if (level && !row.levels.includes(level)) return false;
  if (funding && row.funding_type !== funding) return false;
  if (q) {
    const blob = [
      row.title,
      row.organization,
      row.description,
      row.category,
      row.country,
      row.levels.join(" "),
      row.funding_type,
    ]
      .join(" ")
      .toLowerCase();
    if (!blob.includes(q.toLowerCase())) return false;
  }
  return true;
}

export function fundingLabel(value: string): string {
  const map: Record<string, string> = {
    salary: "Maaş",
    scholarship: "Təqaüd",
    tuition_free: "Təhsil haqqı yoxdur",
    low_tuition: "Aşağı ödəniş",
    mixed: "Qarışıq",
    paid: "Ödənişli",
  };
  return map[value] || value;
}
