import { apiBase, fetchBackendHealth, type HealthResponse } from "@/lib/api";

export const dynamic = "force-dynamic";

export default async function Home() {
  let health: HealthResponse | null = null;
  let error = "";

  try {
    health = await fetchBackendHealth();
  } catch (cause) {
    error = cause instanceof Error ? cause.message : "Backend əlçatmaz";
  }

  const ok = health?.status === "ok";
  const publicApi =
    process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  const backendHealth = `${publicApi.replace(/\/+$/, "")}/api/health/`;
  const adminUrl = `${publicApi.replace(/\/+$/, "")}/admin/`;

  return (
    <main className="shell">
      <header className="top">
        <span className="badge">P0 · LOKAL İNKİŞAF</span>
        <h1>Vakansiya Platforması</h1>
        <p>
          Django + PostgreSQL + Redis + Next.js. Bu səhifə backend health
          endpoint-ini real olaraq yoxlayır.
        </p>
      </header>

      <section className="grid">
        <article className={`card ${ok ? "ok" : "warn"}`}>
          <span className="eyebrow">BACKEND</span>
          <strong>{health ? health.status.toUpperCase() : "OFFLINE"}</strong>
          <p>{health ? `${health.service} · v${health.version}` : error}</p>
          <dl>
            <dt>Database</dt>
            <dd>{health?.checks.database ?? "—"}</dd>
            <dt>Redis</dt>
            <dd>{health?.checks.redis ?? "—"}</dd>
            <dt>Mühit</dt>
            <dd>{health?.environment ?? "—"}</dd>
          </dl>
        </article>

        <article className="card">
          <span className="eyebrow">FRONTEND</span>
          <strong>OK</strong>
          <p>Next.js App Router · TypeScript · server-side fetch</p>
          <dl>
            <dt>API bazası</dt>
            <dd>{apiBase()}</dd>
            <dt>Health route</dt>
            <dd>/api/health</dd>
            <dt>Son yoxlama</dt>
            <dd>{health?.time ?? "—"}</dd>
          </dl>
        </article>

        <article className="card">
          <span className="eyebrow">KEÇİDLƏR</span>
          <strong>P0</strong>
          <p>Admin, API və frontend health yoxlamaları</p>
          <div className="links">
            <a href={backendHealth} target="_blank" rel="noopener noreferrer">
              Backend health ↗
            </a>
            <a href={adminUrl} target="_blank" rel="noopener noreferrer">
              Django Admin ↗
            </a>
            <a href="/api/health" target="_blank" rel="noopener noreferrer">
              Frontend health ↗
            </a>
          </div>
        </article>
      </section>

      <footer>
        P0 yalnız lokal inkişaf üçündür. Domen, hostinq və 300 mənbə
        inteqrasiyası hələ yoxdur.
      </footer>
    </main>
  );
}
