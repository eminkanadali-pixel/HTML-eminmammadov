export type Item = {
  uid: string;
  kind: string;
  title: string;
  url: string;
  source: string;
  source_url?: string;
  company?: string;
  location?: string;
  salary?: string;
  tags?: string;
  published?: string;
  published_ts?: number;
  score?: number;
  is_new?: number;
  image?: string;
  description?: string;
  contact?: string;
  company_url?: string;
  deadline?: string;
  employment_type?: string;
  match_score?: number;
  match_reasons?: string[];
  star?: string;
  is_read?: string;
  status?: string;
};

export type Opportunity = {
  id: string;
  kind: "job" | "education";
  title: string;
  organization: string;
  country: string;
  city?: string;
  category?: string;
  levels: string[];
  funding_type: string;
  language?: string;
  deadline?: string;
  deadline_note?: string;
  deadline_url?: string;
  deadline_checked?: string;
  description: string;
  official_url: string;
  source_name: string;
  source_url: string;
  last_checked: string;
  verified: boolean;
  featured?: boolean;
  employment_type?: string;
  visa_sponsorship?: string;
  salary?: string;
  tuition?: string;
  scholarship_type?: string;
  level_summary?: string;
  status?: string;
};

export type Count = { total: number; new: number };
export type Counts = Record<string, Count>;

export type PaletteCommand = { label: string; action: () => void };

export type Health = {
  status: string;
  service: string;
  version: string;
  database: string;
  generated_at: string;
  opportunities: number;
};
