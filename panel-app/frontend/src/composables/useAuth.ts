import { ref } from "vue";
import { getAuthStatus, logout } from "@/api/client";

export function useAuth() {
  const authRequired = ref(false);
  const authed = ref(true);
  const authChecking = ref(true);

  async function checkAuth(): Promise<boolean> {
    try {
      const status = await getAuthStatus();
      authRequired.value = status.required;
      authed.value = status.authenticated;
    } catch {
      authRequired.value = false;
      authed.value = true;
    } finally {
      authChecking.value = false;
    }
    return authed.value;
  }

  function markLoggedIn() {
    authed.value = true;
  }

  function invalidate() {
    if (authRequired.value) authed.value = false;
  }

  async function doLogout() {
    try {
      await logout();
    } catch {
      // cookie artıq etibarsızdır
    }
    authed.value = false;
  }

  return { authRequired, authed, authChecking, checkAuth, markLoggedIn, invalidate, doLogout };
}
