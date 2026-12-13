import type { Counts, Health, Item, Opportunity } from "@/types";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
  });
  if (!response.ok) {
    throw new Error(`API HTTP ${response.status}`);
  }
  return (await response.json()) as T;
}

export async function getHealth(): Promise<Health> {
  return request<Health>("/api/health");
}

export async function getCounts(): Promise<{ counts: Counts; generated_at: string }> {
  return request("/api/counts");
}

export async function getItems(kind: string, q = ""): Promise<Item[]> {
  const params = new URLSearchParams({ kind, q, limit: "200" });
  const data = await request<{ items: Item[] }>(`/api/items?${params}`);
  return data.items;
}

export async function getOpportunities(kind: "job" | "education"): Promise<Opportunity[]> {
  const params = new URLSearchParams({ kind });
  const data = await request<{ items: Opportunity[] }>(`/api/opportunities?${params}`);
  return data.items;
}
