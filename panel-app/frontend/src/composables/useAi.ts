import { reactive } from "vue";
import {
  aiAnalyze,
  aiDigest,
  getAiStatus,
  type AiAnalyzePayload,
  type AiTextResult,
} from "@/api/client";

type AiState = {
  loaded: boolean;
  checking: boolean;
  available: boolean;
  model: string;
};

export const aiState = reactive<AiState>({
  loaded: false,
  checking: false,
  available: false,
  model: "",
});

let pending: Promise<void> | null = null;

export async function ensureAiStatus(force = false): Promise<void> {
  if (aiState.loaded && !force) return;
  if (pending) return pending;
  aiState.checking = true;
  pending = getAiStatus()
    .then((status) => {
      aiState.available = Boolean(status.available);
      aiState.model = status.model || "";
    })
    .catch(() => {
      aiState.available = false;
      aiState.model = "";
    })
    .finally(() => {
      aiState.loaded = true;
      aiState.checking = false;
      pending = null;
    });
  return pending;
}

export async function askAi(payload: AiAnalyzePayload): Promise<AiTextResult> {
  return aiAnalyze(payload);
}

export async function requestDigest(hours = 24): Promise<AiTextResult> {
  return aiDigest(hours);
}
