import type { Opportunity } from "@/types";
import { deadlineInfo } from "@/lib/dates";

export function matchesOpportunity(
  row: Opportunity,
  q = "",
  country = "",
  level = "",
  funding = "",
  language = "",
  employment = "",
  visa = "",
  category = "",
  verified = false,
  deadlineDays = 0,
): boolean {
  if (country && row.country !== country) return false;
  if (level && !row.levels.includes(level)) return false;
  if (funding && row.funding_type !== funding) return false;
  if (language && row.language !== language) return false;
  if (employment && row.employment_type !== employment) return false;
  if (visa && row.visa_sponsorship !== visa) return false;
  if (category && row.category !== category) return false;
  if (verified && !row.verified) return false;
  if (deadlineDays > 0) {
    const info = deadlineInfo(row.deadline);
    if (info.days === null || info.days < 0 || info.days > deadlineDays) return false;
  }
  if (q) {
    const blob = [
      row.title,
      row.organization,
      row.description,
      row.category,
      row.country,
      row.levels.join(" "),
      row.funding_type,
      row.employment_type,
      row.visa_sponsorship,
      row.language,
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
