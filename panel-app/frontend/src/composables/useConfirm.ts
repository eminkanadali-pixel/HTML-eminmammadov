import { reactive } from "vue";

type ConfirmRequest = {
  title: string;
  message: string;
  confirmLabel: string;
  danger: boolean;
  resolve: (value: boolean) => void;
};

export const confirmState = reactive<{ current: ConfirmRequest | null }>({ current: null });

export function askConfirm(options: {
  title: string;
  message?: string;
  confirmLabel?: string;
  danger?: boolean;
}): Promise<boolean> {
  if (confirmState.current) {
    confirmState.current.resolve(false);
  }
  return new Promise((resolve) => {
    confirmState.current = {
      title: options.title,
      message: options.message || "",
      confirmLabel: options.confirmLabel || "Təsdiqlə",
      danger: options.danger !== false,
      resolve,
    };
  });
}

export function resolveConfirm(value: boolean) {
  const current = confirmState.current;
  confirmState.current = null;
  current?.resolve(value);
}
