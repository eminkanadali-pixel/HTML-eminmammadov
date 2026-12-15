import { reactive } from "vue";

export type ToastType = "info" | "success" | "error";
export type ToastAction = { label: string; run: () => void };
export type ToastItem = {
  id: number;
  message: string;
  type: ToastType;
  action?: ToastAction;
};

export const toastState = reactive<{ items: ToastItem[] }>({ items: [] });

let nextId = 1;

export function showToast(
  message: string,
  options: { type?: ToastType; duration?: number; action?: ToastAction } = {},
): number {
  const id = nextId++;
  const toast: ToastItem = {
    id,
    message,
    type: options.type || "info",
    action: options.action,
  };
  toastState.items = [...toastState.items.slice(-3), toast];
  const duration = options.duration ?? (options.action ? 6000 : 3500);
  if (duration > 0) {
    setTimeout(() => dismissToast(id), duration);
  }
  return id;
}

export function dismissToast(id: number) {
  toastState.items = toastState.items.filter((item) => item.id !== id);
}

export function runToastAction(id: number) {
  const item = toastState.items.find((entry) => entry.id === id);
  if (item?.action) item.action.run();
  dismissToast(id);
}

export function useToast() {
  return {
    toast: showToast,
    success: (message: string, action?: ToastAction) =>
      showToast(message, { type: "success", action }),
    error: (message: string, action?: ToastAction) => showToast(message, { type: "error", action }),
    dismiss: dismissToast,
  };
}
