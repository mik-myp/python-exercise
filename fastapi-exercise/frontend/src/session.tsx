import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { scopeKey } from "./api/client";
import type { Scope, Source, Version } from "./api/types";

type SessionContextValue = {
  scope: Scope;
  epoch: number;
  token?: string;
  notice: string;
  changeVersion: (version: Version) => void;
  changeSource: (source: Source) => void;
  login: (token: string) => void;
  logout: () => void;
  dismissNotice: () => void;
  isCurrent: (epoch: number) => boolean;
};
const SessionContext = createContext<SessionContextValue | null>(null);
export function SessionProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const [version, setVersion] = useState<Version>("v1");
  const [sources, setSources] = useState<Record<Version, Source>>({ v1: "mock", v2: "mock" });
  const [tokens, setTokens] = useState<Record<string, string>>({});
  const [epoch, setEpoch] = useState(0);
  const [notice, setNotice] = useState("");
  const scope = { version, source: sources[version] };
  const tokensRef = useRef(tokens);
  tokensRef.current = tokens;
  const scopeRef = useRef(scope);
  scopeRef.current = scope;
  const epochRef = useRef(epoch);
  epochRef.current = epoch;
  const advance = () => {
    epochRef.current += 1;
    setEpoch(epochRef.current);
    setNotice("");
    void queryClient.cancelQueries();
  };
  const changeVersion = (next: Version) => {
    if (next !== version) {
      advance();
      setVersion(next);
    }
  };
  const changeSource = (next: Source) => {
    if (next !== sources[version]) {
      advance();
      setSources((previous) => ({ ...previous, [version]: next }));
    }
  };
  const login = (token: string) => {
    setNotice("");
    setTokens((previous) => ({ ...previous, [scopeKey(scope)]: token }));
  };
  const logout = () => {
    const key = scopeKey(scope);
    advance();
    setTokens((previous) => {
      const next = { ...previous };
      delete next[key];
      return next;
    });
    queryClient.removeQueries({ queryKey: ["data", key] });
  };
  const isCurrent = useCallback((requestEpoch: number) => epochRef.current === requestEpoch, []);
  useEffect(() => {
    const handler = (event: Event) => {
      const { scope: failedScope, token: failedToken } = (
        event as CustomEvent<{ scope: Scope; token: string }>
      ).detail;
      const key = scopeKey(failedScope);
      if (tokensRef.current[key] !== failedToken) return;
      setTokens((previous) => {
        if (previous[key] !== failedToken) return previous;
        const next = { ...previous };
        delete next[key];
        return next;
      });
      void queryClient.cancelQueries({ queryKey: ["data", key, failedToken] });
      queryClient.removeQueries({ queryKey: ["data", key, failedToken] });
      if (scopeKey(scopeRef.current) === key) {
        epochRef.current += 1;
        setEpoch(epochRef.current);
        setNotice(
          failedScope.version === "v1"
            ? "登录已失效。内存版服务重启后，请重新注册或登录。"
            : "登录已失效，请重新登录。",
        );
      }
    };
    window.addEventListener("memory:unauthorized", handler);
    return () => window.removeEventListener("memory:unauthorized", handler);
  }, [queryClient]);
  return (
    <SessionContext.Provider
      value={{
        scope,
        epoch,
        token: tokens[scopeKey(scope)],
        notice,
        changeVersion,
        changeSource,
        login,
        logout,
        dismissNotice: () => setNotice(""),
        isCurrent,
      }}
    >
      {children}
    </SessionContext.Provider>
  );
}
export function useSession() {
  const value = useContext(SessionContext);
  if (!value) throw new Error("SessionProvider missing");
  return value;
}
