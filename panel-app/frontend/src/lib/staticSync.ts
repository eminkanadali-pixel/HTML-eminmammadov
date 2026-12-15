const OWNER = "eminkanadali-pixel";
const REPO = "HTML-eminmammadov";
const WORKFLOW = "deploy-pages.yml";
const TOKEN_KEY = "panel2_gh_token_v1";

export { OWNER as GH_OWNER, REPO as GH_REPO, WORKFLOW as GH_WORKFLOW };

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}

function sanitizeToken(value: string): string {
  return value.replace(/[\s\u200B-\u200D\uFEFF]+/g, "");
}

export function getGhToken(): string {
  try {
    return sanitizeToken(localStorage.getItem(TOKEN_KEY) || "");
  } catch {
    return "";
  }
}

export function setGhToken(token: string): void {
  try {
    const value = sanitizeToken(token);
    if (value) localStorage.setItem(TOKEN_KEY, value);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    // localStorage əlçatmazsa susdurulur
  }
}

function authHeaders(token: string): Record<string, string> {
  return {
    Authorization: `Bearer ${token}`,
    Accept: "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
  };
}

async function rawGithubMessage(response: Response): Promise<string> {
  try {
    const payload = (await response.json()) as { message?: string };
    return payload.message || "";
  } catch {
    return "";
  }
}

function describeGithub403(raw: string, prefix = "İcazə yoxdur (403)"): string {
  if (/rate limit/i.test(raw)) {
    return "GitHub API limiti aşıldı (403). 1–5 dəqiqə gözləyib yenidən cəhd edin; düyməni ardıcıl basmayın.";
  }
  if (/resource not accessible|not accessible by personal access token|forbidden/i.test(raw)) {
    return "Açarda “Actions: Read and write” icazəsi yoxdur və ya “HTML-eminmammadov” repo-su seçilməyib.";
  }
  return raw ? `${prefix}: ${raw}` : prefix;
}

export async function verifyGhToken(
  tokenInput = getGhToken(),
): Promise<{ ok: boolean; message: string }> {
  const token = sanitizeToken(tokenInput);
  if (!token) return { ok: false, message: "Açar boşdur." };
  try {
    const repoRes = await fetch(`https://api.github.com/repos/${OWNER}/${REPO}`, {
      headers: authHeaders(token),
      cache: "no-store",
    });
    if (repoRes.status === 401) {
      return { ok: false, message: "Açar etibarsızdır (401) — tokeni tam yenidən kopyalayın." };
    }
    if (repoRes.status === 403) {
      return { ok: false, message: describeGithub403(await rawGithubMessage(repoRes)) };
    }
    if (!repoRes.ok) {
      return { ok: false, message: `Repo yoxlanmadı (${repoRes.status}).` };
    }
    const wfRes = await fetch(
      `https://api.github.com/repos/${OWNER}/${REPO}/actions/workflows/${WORKFLOW}`,
      { headers: authHeaders(token), cache: "no-store" },
    );
    if (wfRes.status === 401) {
      return { ok: false, message: "Açar etibarsızdır (401)." };
    }
    if (wfRes.status === 403 || wfRes.status === 404) {
      const raw = await rawGithubMessage(wfRes);
      if (/rate limit/i.test(raw)) {
        return {
          ok: false,
          message: "GitHub API limiti aşıldı. 1–5 dəqiqə sonra yenidən yoxlayın.",
        };
      }
      return {
        ok: false,
        message:
          "Açarda “Actions: Read and write” icazəsi yoxdur (və ya repo seçilməyib). Yeni token yaradın.",
      };
    }
    if (!wfRes.ok) {
      return { ok: false, message: `Workflow yoxlanmadı (${wfRes.status}).` };
    }
    return { ok: true, message: "Açar qüvvədədir — repo və Actions icazəsi təsdiqləndi." };
  } catch {
    return { ok: false, message: "GitHub-a qoşulmaq alınmadı. İnterneti yoxlayın." };
  }
}

type WorkflowRun = {
  id: number;
  event: string;
  status: string;
  conclusion: string | null;
  created_at: string;
};

export async function triggerGithubUpdate(
  onStatus?: (message: string) => void,
): Promise<{ ok: boolean; message: string }> {
  const token = getGhToken().trim();
  if (!token) {
    return {
      ok: false,
      message:
        "GitHub açarı əlavə olunmayıb. Ayarlar → “Bulud yeniləməsi” bölməsində açar əlavə edin.",
    };
  }
  onStatus?.("GitHub yeniləməsi başladılır…");
  const since = Date.now();
  let dispatch: Response;
  try {
    dispatch = await fetch(
      `https://api.github.com/repos/${OWNER}/${REPO}/actions/workflows/${WORKFLOW}/dispatches`,
      {
        method: "POST",
        headers: { ...authHeaders(token), "Content-Type": "application/json" },
        body: JSON.stringify({ ref: "main" }),
      },
    );
  } catch {
    return { ok: false, message: "GitHub-a qoşulmaq alınmadı. İnterneti yoxlayın." };
  }

  if (dispatch.status === 401) {
    return {
      ok: false,
      message: "GitHub açarı etibarsızdır (401). Ayarlarda tokeni yenidən kopyalayıb saxlayın.",
    };
  }
  if (dispatch.status === 403) {
    return { ok: false, message: describeGithub403(await rawGithubMessage(dispatch)) };
  }
  if (dispatch.status === 404) {
    return { ok: false, message: "GitHub repo və ya workflow tapılmadı (404)." };
  }
  if (dispatch.status !== 204) {
    const detail = await rawGithubMessage(dispatch);
    return {
      ok: false,
      message: `GitHub xətası: ${dispatch.status}${detail ? ` — ${detail}` : ""}`,
    };
  }

  const deadline = Date.now() + 120_000;
  while (Date.now() < deadline) {
    await sleep(5000);
    let runs: WorkflowRun[];
    try {
      const response = await fetch(
        `https://api.github.com/repos/${OWNER}/${REPO}/actions/workflows/${WORKFLOW}/runs?branch=main&per_page=10`,
        { headers: authHeaders(token), cache: "no-store" },
      );
      if (response.status === 403) {
        const raw = await rawGithubMessage(response);
        if (/rate limit/i.test(raw)) {
          return {
            ok: false,
            message: "GitHub API limiti aşıldı. 1–5 dəqiqə sonra “Yenilə” düyməsini yenidən basın.",
          };
        }
      }
      if (!response.ok) continue;
      const payload = (await response.json()) as { workflow_runs?: WorkflowRun[] };
      runs = (payload.workflow_runs || []).filter(
        (run) => run.event === "workflow_dispatch" && Date.parse(run.created_at) >= since - 15_000,
      );
    } catch {
      continue;
    }
    if (!runs.length) {
      onStatus?.("GitHub yeniləməsi gözlənilir…");
      continue;
    }
    const run = runs.sort((a, b) => b.id - a.id)[0];
    if (run.status === "completed") {
      if (run.conclusion === "success") {
        onStatus?.("Yeniləndi — səhifə yenidən yüklənir…");
        await sleep(1500);
        const now = new Date();
        const time = `${String(now.getHours()).padStart(2, "0")}:${String(now.getMinutes()).padStart(2, "0")}`;
        return { ok: true, message: `Yeniləndi (${time})` };
      }
      return {
        ok: false,
        message: `GitHub yeniləməsi uğursuz oldu (${run.conclusion || "naməlum"}).`,
      };
    }
    onStatus?.(run.status === "queued" ? "GitHub növbəsindədir…" : "GitHub yeniləyir…");
  }
  return {
    ok: false,
    message: "Yeniləmə 2 dəqiqə ərzində tamamlanmadı. Bir az sonra yenidən yoxlayın.",
  };
}
