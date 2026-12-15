import { ref } from "vue";
import {
  getCalendarIcs,
  getItemsPage,
  getOpportunities,
  getReminders,
  type Reminder,
} from "@/api/client";
import { daysUntil } from "@/lib/dates";
import type { Item, Opportunity } from "@/types";

export type DeadlineCategory = "vacancy" | "scholarship" | "opportunity" | "reminder";

export type DeadlineEvent = {
  key: string;
  title: string;
  org: string;
  date: string;
  time?: string;
  days: number;
  category: DeadlineCategory;
  url: string;
  source: "item" | "opportunity" | "reminder";
};

export const DEADLINE_CATEGORIES: Record<
  DeadlineCategory,
  { label: string; color: string; radar: boolean }
> = {
  vacancy: { label: "Vakansiya", color: "var(--ac)", radar: true },
  scholarship: { label: "Təqaüd", color: "var(--info)", radar: true },
  opportunity: { label: "Fürsət", color: "var(--violet)", radar: true },
  reminder: { label: "Xatırlatma", color: "var(--ok)", radar: false },
};

const loading = ref(true);
const error = ref("");
const events = ref<DeadlineEvent[]>([]);
let loadedKey = "";
let requestSeq = 0;

type RawIcsEvent = {
  uid: string;
  start: string;
  summary: string;
  description: string;
  url: string;
};

function unescapeIcs(value: string): string {
  return value
    .replace(/\\n/gi, " ")
    .replace(/\\,/g, ",")
    .replace(/\\;/g, ";")
    .replace(/\\\\/g, "\\");
}

function parseIcsDate(raw: string): { date: string; time?: string } | null {
  const value = raw.trim();
  const dateOnly = /^(\d{4})(\d{2})(\d{2})$/.exec(value);
  if (dateOnly) {
    return { date: `${dateOnly[1]}-${dateOnly[2]}-${dateOnly[3]}` };
  }
  const dt = /^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})?Z?$/.exec(value);
  if (!dt) return null;
  if (value.endsWith("Z")) {
    const local = new Date(
      Date.UTC(
        Number(dt[1]),
        Number(dt[2]) - 1,
        Number(dt[3]),
        Number(dt[4]),
        Number(dt[5]),
        Number(dt[6] || 0),
      ),
    );
    const pad = (n: number) => String(n).padStart(2, "0");
    return {
      date: `${local.getFullYear()}-${pad(local.getMonth() + 1)}-${pad(local.getDate())}`,
      time: `${pad(local.getHours())}:${pad(local.getMinutes())}`,
    };
  }
  return { date: `${dt[1]}-${dt[2]}-${dt[3]}`, time: `${dt[4]}:${dt[5]}` };
}

function parseIcs(text: string): RawIcsEvent[] {
  const lines = text.replace(/\r?\n[ \t]/g, "").split(/\r?\n/);
  const result: RawIcsEvent[] = [];
  let current: Partial<RawIcsEvent> | null = null;
  for (const line of lines) {
    if (line === "BEGIN:VEVENT") {
      current = { uid: "", start: "", summary: "", description: "", url: "" };
      continue;
    }
    if (line === "END:VEVENT") {
      if (current && current.uid && current.start && current.summary) {
        result.push(current as RawIcsEvent);
      }
      current = null;
      continue;
    }
    if (!current) continue;
    const colon = line.indexOf(":");
    if (colon < 0) continue;
    const key = line.slice(0, colon).split(";")[0].toUpperCase();
    const value = line.slice(colon + 1);
    if (key === "UID") current.uid = value.trim();
    else if (key === "DTSTART") current.start = value.trim();
    else if (key === "SUMMARY") current.summary = unescapeIcs(value);
    else if (key === "DESCRIPTION") current.description = unescapeIcs(value);
    else if (key === "URL") current.url = value.trim();
  }
  return result;
}

function cleanOrg(part: string | undefined): string {
  const value = (part || "").trim();
  if (!value || /^https?:\/\//i.test(value)) return "";
  return value;
}

function stripDomain(uid: string): string {
  return uid.split("@")[0] || uid;
}

function opportunityEvent(
  opp: Opportunity,
  category: DeadlineCategory,
  keyPrefix = "opp",
): DeadlineEvent | null {
  const date = (opp.deadline || "").trim().slice(0, 10);
  const days = daysUntil(date);
  if (days === null || days < 0) return null;
  return {
    key: `${keyPrefix}-${opp.id}`,
    title: opp.title,
    org: opp.organization,
    date,
    days,
    category,
    url: opp.official_url || opp.source_url || "",
    source: "opportunity",
  };
}

function reminderEvent(reminder: Reminder): DeadlineEvent | null {
  const raw = (reminder.due_at || "").trim();
  const date = raw.slice(0, 10);
  const days = daysUntil(date);
  if (days === null || days < 0) return null;
  return {
    key: `reminder-${reminder.id}`,
    title: reminder.title,
    org: "",
    date,
    time: /^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}/.test(raw) ? raw.slice(11, 16) : undefined,
    days,
    category: "reminder",
    url: "",
    source: "reminder",
  };
}

function itemEvent(item: Item): DeadlineEvent | null {
  const date = (item.deadline || "").trim().slice(0, 10);
  const days = daysUntil(date);
  if (days === null || days < 0) return null;
  return {
    key: `item-${item.uid}`,
    title: item.title,
    org: item.company || item.source || "",
    date,
    days,
    category: "vacancy",
    url: item.url || "",
    source: "item",
  };
}

function sortEvents(list: DeadlineEvent[]): DeadlineEvent[] {
  const seen = new Set<string>();
  return list
    .filter((event) => {
      if (seen.has(event.key)) return false;
      seen.add(event.key);
      return true;
    })
    .sort((a, b) => a.date.localeCompare(b.date) || a.title.localeCompare(b.title));
}

async function loadEvents(): Promise<DeadlineEvent[]> {
  const [icsResult, jobsResult, eduResult, remindersResult] = await Promise.allSettled([
    getCalendarIcs(),
    getOpportunities("job"),
    getOpportunities("education"),
    getReminders(false),
  ]);

  const jobs = jobsResult.status === "fulfilled" ? jobsResult.value : [];
  const education = eduResult.status === "fulfilled" ? eduResult.value : [];
  const reminders = remindersResult.status === "fulfilled" ? remindersResult.value.items || [] : [];

  const oppById = new Map<string, Opportunity>();
  for (const opp of [...jobs, ...education]) {
    oppById.set(opp.id, opp);
    oppById.set(opp.official_url, opp);
    oppById.set(opp.title, opp);
  }

  if (icsResult.status === "fulfilled") {
    const list: DeadlineEvent[] = [];
    for (const raw of parseIcs(icsResult.value)) {
      const parsed = parseIcsDate(raw.start);
      if (!parsed) continue;
      const days = daysUntil(parsed.date);
      if (days === null || days < 0) continue;
      const uid = stripDomain(raw.uid);
      const parts = raw.description.split(" · ").map((part) => part.trim());
      if (uid.startsWith("opp-")) {
        const id = uid.slice(4);
        const opp = oppById.get(id);
        const category: DeadlineCategory =
          opp?.kind === "education" ? "scholarship" : "opportunity";
        list.push({
          key: uid,
          title: raw.summary,
          org: opp?.organization || cleanOrg(parts[1]),
          date: parsed.date,
          time: parsed.time,
          days,
          category,
          url: raw.url || opp?.official_url || "",
          source: "opportunity",
        });
      } else if (uid.startsWith("reminder-")) {
        list.push({
          key: uid,
          title: raw.summary,
          org: "",
          date: parsed.date,
          time: parsed.time,
          days,
          category: "reminder",
          url: "",
          source: "reminder",
        });
      } else if (uid.startsWith("item-")) {
        list.push({
          key: uid,
          title: raw.summary,
          org: cleanOrg(parts[1]),
          date: parsed.date,
          time: parsed.time,
          days,
          category: "vacancy",
          url: raw.url,
          source: "item",
        });
      }
    }
    return sortEvents(list);
  }

  if (jobsResult.status === "rejected" && eduResult.status === "rejected") {
    const cause = remindersResult.status === "rejected" ? icsResult.reason : jobsResult.reason;
    throw cause instanceof Error ? cause : new Error("Son tarix məlumatı yüklənmədi");
  }

  const list: DeadlineEvent[] = [];
  for (const opp of jobs) {
    const event = opportunityEvent(opp, "opportunity");
    if (event) list.push(event);
  }
  for (const opp of education) {
    const event = opportunityEvent(opp, "scholarship");
    if (event) list.push(event);
  }
  for (const reminder of reminders) {
    if (reminder.done) continue;
    const event = reminderEvent(reminder);
    if (event) list.push(event);
  }
  try {
    const page = await getItemsPage("all", "", {
      deadline: "30",
      limit: 500,
      sort: "new",
      diversify: false,
    });
    for (const item of page.items || []) {
      const event = itemEvent(item);
      if (event) list.push(event);
    }
  } catch {
    // elan deadline-ləri ithal edilə bilməzsə, digər real mənbələr qalır
  }
  return sortEvents(list);
}

async function ensureLoaded(version = 0): Promise<void> {
  const key = String(version);
  if (loadedKey === key && !error.value) return;
  loadedKey = key;
  const seq = ++requestSeq;
  loading.value = true;
  error.value = "";
  try {
    const list = await loadEvents();
    if (seq !== requestSeq) return;
    events.value = list;
  } catch (cause) {
    if (seq !== requestSeq) return;
    error.value = cause instanceof Error ? cause.message : "Son tarix məlumatı yüklənmədi";
  } finally {
    if (seq === requestSeq) loading.value = false;
  }
}

function retry(): Promise<void> {
  loadedKey = "";
  return ensureLoaded(0);
}

export function useDeadlineBoard() {
  return { loading, error, events, ensureLoaded, retry };
}
