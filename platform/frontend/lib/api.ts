export type HealthResponse = {
  status: string;
  service: string;
  version: string;
  environment: string;
  time: string;
  checks: {
    database: string;
    redis: string;
  };
};

const baseUrl =
  process.env.API_INTERNAL_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000";

export function apiBase(): string {
  return baseUrl.replace(/\/+$/, "");
}

export async function fetchBackendHealth(): Promise<HealthResponse> {
  const response = await fetch(`${apiBase()}/api/health/`, {
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Backend HTTP ${response.status}`);
  }
  return (await response.json()) as HealthResponse;
}
