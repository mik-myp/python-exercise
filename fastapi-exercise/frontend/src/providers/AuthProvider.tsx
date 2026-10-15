import { useCallback, useEffect, useState } from "react";
import type { ReactNode } from "react";
import { App } from "antd";
import axios from "axios";
import { getCurrentUser, loginUser } from "@/api/auth";
import { AuthContext } from "@/context/auth";
import type { Credentials, User } from "@/types/api";
import { getErrorMessage } from "@/utils/request";
import { clearToken, getToken, SESSION_EXPIRED_EVENT, setToken, TOKEN_KEY } from "@/utils/session";

export default function AuthProvider({ children }: { children: ReactNode }) {
  const { message } = App.useApp();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(() => Boolean(getToken()));
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  const signOut = useCallback(() => {
    clearToken();
    setUser(null);
    setError(null);
    setLoading(false);
  }, []);

  useEffect(() => {
    const onExpired = () => {
      setUser(null);
      setError(null);
      setLoading(false);
      void message.warning("登录已失效，请重新登录。");
    };
    window.addEventListener(SESSION_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(SESSION_EXPIRED_EVENT, onExpired);
  }, [message]);

  useEffect(() => {
    const onStorage = (event: StorageEvent) => {
      if (event.storageArea !== localStorage || (event.key !== TOKEN_KEY && event.key !== null))
        return;
      setUser(null);
      setError(null);
      setLoading(Boolean(getToken()));
      setAttempt((value) => value + 1);
    };
    window.addEventListener("storage", onStorage);
    return () => window.removeEventListener("storage", onStorage);
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const token = getToken();
    if (!token) return;
    getCurrentUser(controller.signal)
      .then((currentUser) => {
        if (!controller.signal.aborted && token === getToken()) setUser(currentUser);
      })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted && !axios.isCancel(cause) && token === getToken()) {
          setError(getErrorMessage(cause));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [attempt]);

  const signIn = async (credentials: Credentials) => {
    setError(null);
    const token = await loginUser(credentials);
    setToken(token.access_token);
    try {
      const currentUser = await getCurrentUser();
      if (getToken() !== token.access_token) return;
      setUser(currentUser);
      setError(null);
    } catch (cause) {
      if (getToken() === token.access_token) clearToken();
      throw cause;
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        error,
        signIn,
        signOut,
        retry: () => {
          if (!getToken()) {
            signOut();
            return;
          }
          setLoading(true);
          setError(null);
          setAttempt((value) => value + 1);
        },
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
