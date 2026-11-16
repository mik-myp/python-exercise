import axios from "axios";
import type {
  Credentials,
  Entry,
  EntryCreate,
  EntryUpdate,
  Filters,
  Page,
  Scope,
  Tag,
  Token,
  User,
} from "./types";

export const scopeKey = (scope: Scope) => `${scope.version}:${scope.source}`;
const baseUrl = (scope: Scope) =>
  scope.source === "mock"
    ? `/__mock/${scope.version}`
    : (scope.version === "v1"
        ? import.meta.env.VITE_V1_API_URL
        : import.meta.env.VITE_V2_API_URL) ||
      `http://127.0.0.1:${scope.version === "v1" ? 8001 : 8002}/api/${scope.version}`;

export function createClient(scope: Scope, token?: string) {
  const http = axios.create({
    baseURL: baseUrl(scope),
    timeout: 10000,
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
  });
  http.interceptors.response.use(
    (response) => response,
    (error) => {
      if (token && axios.isAxiosError(error) && error.response?.status === 401)
        window.dispatchEvent(new CustomEvent("memory:unauthorized", { detail: { scope, token } }));
      return Promise.reject(error);
    },
  );
  return {
    health: (signal?: AbortSignal) =>
      http.get<{ status: string; version: string }>("/health", { signal }).then((r) => r.data),
    register: (body: Credentials) => http.post<User>("/auth/register", body).then((r) => r.data),
    login: (body: Credentials) => http.post<Token>("/auth/login", body).then((r) => r.data),
    me: (signal?: AbortSignal) => http.get<User>("/users/me", { signal }).then((r) => r.data),
    entries: (filters: Filters, signal?: AbortSignal) =>
      http
        .get<Entry[] | Page>("/entries", {
          params: scope.version === "v2" ? filters : undefined,
          signal,
        })
        .then((r) => r.data),
    entry: (id: string, signal?: AbortSignal) =>
      http.get<Entry>(`/entries/${id}`, { signal }).then((r) => r.data),
    createEntry: (body: EntryCreate) => http.post<Entry>("/entries", body).then((r) => r.data),
    updateEntry: (id: string, body: EntryUpdate) =>
      http.patch<Entry>(`/entries/${id}`, body).then((r) => r.data),
    deleteEntry: (id: string) => http.delete(`/entries/${id}`),
    tags: (signal?: AbortSignal) => http.get<Tag[]>("/tags", { signal }).then((r) => r.data),
    createTag: (name: string) => http.post<Tag>("/tags", { name }).then((r) => r.data),
    renameTag: (id: string, name: string) =>
      http.patch<Tag>(`/tags/${id}`, { name }).then((r) => r.data),
    deleteTag: (id: string) => http.delete(`/tags/${id}`),
    attachTag: (entryId: string, tagId: string) => http.put(`/entries/${entryId}/tags/${tagId}`),
    detachTag: (entryId: string, tagId: string) => http.delete(`/entries/${entryId}/tags/${tagId}`),
  };
}

type ValidationItem = { loc?: (string | number)[]; msg?: string };
export function errorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) return "操作未完成，请重试。";
  if (!error.response) return "无法连接服务，请确认服务地址和运行状态。";
  const detail: unknown = error.response.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail))
    return (
      (detail as ValidationItem[])
        .map((item) => item.msg)
        .filter(Boolean)
        .join("；") || "提交的数据不符合要求。"
    );
  return error.response.status >= 500
    ? "服务暂时不可用，请稍后重试。"
    : "请求未完成，请检查后重试。";
}
