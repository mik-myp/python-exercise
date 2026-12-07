import { create } from "zustand";
import { registerUnauthorizedHandler, scopeKey } from "../api/http";
import { queryClient } from "../api/queryClient";
import type { Scope, Source, Version } from "../api/types";

type SessionState = {
  version: Version;
  sources: Record<Version, Source>;
  tokens: Record<string, string>;
  epoch: number;
  notice: string;
  changeVersion: (version: Version) => void;
  changeSource: (source: Source) => void;
  login: (token: string) => void;
  logout: () => void;
  dismissNotice: () => void;
  handleUnauthorized: (failedScope: Scope, failedToken: string) => void;
  isCurrent: (requestEpoch: number) => boolean;
};

export const useSessionStore = create<SessionState>((set, get) => ({
  version: "v1",
  sources: { v1: "mock", v2: "mock" },
  tokens: {},
  epoch: 0,
  notice: "",

  changeVersion: (next) => {
    if (next === get().version) return;
    void queryClient.cancelQueries();
    set((state) => ({
      version: next,
      epoch: state.epoch + 1,
      notice: "",
    }));
  },

  changeSource: (next) => {
    const { version, sources } = get();
    if (next === sources[version]) return;
    void queryClient.cancelQueries();
    set((state) => ({
      sources: { ...state.sources, [version]: next },
      epoch: state.epoch + 1,
      notice: "",
    }));
  },

  login: (token) => {
    const { version, sources } = get();
    const key = scopeKey({ version, source: sources[version] });
    set((state) => ({
      notice: "",
      tokens: { ...state.tokens, [key]: token },
    }));
  },

  logout: () => {
    const { version, sources } = get();
    const key = scopeKey({ version, source: sources[version] });
    void queryClient.cancelQueries();
    queryClient.removeQueries({ queryKey: ["data", key] });
    set((state) => {
      const nextTokens = { ...state.tokens };
      delete nextTokens[key];
      return {
        tokens: nextTokens,
        epoch: state.epoch + 1,
        notice: "",
      };
    });
  },

  dismissNotice: () => set({ notice: "" }),

  handleUnauthorized: (failedScope, failedToken) => {
    const key = scopeKey(failedScope);
    const state = get();
    if (state.tokens[key] !== failedToken) return;

    void queryClient.cancelQueries({ queryKey: ["data", key, failedToken] });
    queryClient.removeQueries({ queryKey: ["data", key, failedToken] });

    const currentKey = scopeKey({ version: state.version, source: state.sources[state.version] });
    const nextTokens = { ...state.tokens };
    delete nextTokens[key];

    if (currentKey === key) {
      set({
        tokens: nextTokens,
        epoch: state.epoch + 1,
        notice:
          failedScope.version === "v1"
            ? "登录已失效。内存版服务重启后，请重新注册或登录。"
            : "登录已失效，请重新登录。",
      });
    } else {
      set({ tokens: nextTokens });
    }
  },

  isCurrent: (requestEpoch) => get().epoch === requestEpoch,
}));

// 在 HTTP 层直接回调 Zustand Store，彻底消除 window 字符串事件与同步 Ref
registerUnauthorizedHandler((failedScope, failedToken) => {
  useSessionStore.getState().handleUnauthorized(failedScope, failedToken);
});

export function useCurrentScope(): Scope {
  const version = useSessionStore((s) => s.version);
  const source = useSessionStore((s) => s.sources[s.version]);
  return { version, source };
}

export function useCurrentToken(): string | undefined {
  return useSessionStore((s) => {
    const key = scopeKey({ version: s.version, source: s.sources[s.version] });
    return s.tokens[key];
  });
}
