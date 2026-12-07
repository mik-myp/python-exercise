import type { Scope } from "./types";

export type ValidationItem = {
  loc?: (string | number)[];
  msg?: string;
  type?: string;
};

export class ApiError extends Error {
  readonly status?: number;
  readonly detail?: string | ValidationItem[];
  readonly isNetwork: boolean;

  constructor(
    message: string,
    options?: {
      status?: number;
      detail?: string | ValidationItem[];
      isNetwork?: boolean;
    },
  ) {
    super(message);
    this.name = "ApiError";
    this.status = options?.status;
    this.detail = options?.detail;
    this.isNetwork = options?.isNetwork ?? false;
  }
}

export const scopeKey = (scope: Scope) => `${scope.version}:${scope.source}`;

export function baseUrlFor(scope: Scope): string {
  if (scope.source === "mock") return `/__mock/${scope.version}`;
  const envUrl =
    scope.version === "v1" ? import.meta.env.VITE_V1_API_URL : import.meta.env.VITE_V2_API_URL;
  return envUrl || `http://127.0.0.1:${scope.version === "v1" ? 8001 : 8002}/api/${scope.version}`;
}

type UnauthorizedHandler = (scope: Scope, token: string) => void;
let onUnauthorized: UnauthorizedHandler | null = null;

export function registerUnauthorizedHandler(handler: UnauthorizedHandler) {
  onUnauthorized = handler;
}

function buildUrl(
  base: string,
  path: string,
  params?: Record<string, string | number | undefined>,
): string {
  const url = `${base}${path}`;
  if (!params) return url;
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== "") {
      search.set(key, String(value));
    }
  }
  const query = search.toString();
  return query ? `${url}?${query}` : url;
}

async function parseErrorResponse(response: Response): Promise<ApiError> {
  let detail: string | ValidationItem[] | undefined;
  try {
    const data = (await response.json()) as { detail?: string | ValidationItem[] };
    detail = data?.detail;
  } catch {
    detail = undefined;
  }
  const message =
    typeof detail === "string"
      ? detail
      : Array.isArray(detail)
        ? detail
            .map((item) => item.msg)
            .filter(Boolean)
            .join("；") || "提交的数据不符合要求。"
        : response.status >= 500
          ? "服务暂时不可用，请稍后重试。"
          : "请求未完成，请检查后重试。";

  return new ApiError(message, { status: response.status, detail });
}

export async function requestJson<T>(
  scope: Scope,
  token: string | undefined,
  path: string,
  options?: {
    method?: "GET" | "POST" | "PATCH" | "PUT" | "DELETE";
    params?: Record<string, string | number | undefined>;
    body?: unknown;
    signal?: AbortSignal;
    timeoutMs?: number;
  },
): Promise<T> {
  const method = options?.method ?? "GET";
  const url = buildUrl(baseUrlFor(scope), path, options?.params);
  const headers: Record<string, string> = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (options?.body !== undefined) headers["Content-Type"] = "application/json";

  const controller = new AbortController();
  const timeoutMs = options?.timeoutMs ?? 15_000;
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  const onExternalAbort = () => controller.abort();
  if (options?.signal) {
    if (options.signal.aborted) controller.abort();
    else options.signal.addEventListener("abort", onExternalAbort, { once: true });
  }

  let response: Response;
  try {
    response = await fetch(url, {
      method,
      headers,
      body: options?.body !== undefined ? JSON.stringify(options.body) : undefined,
      signal: controller.signal,
    });
  } catch (error) {
    if (options?.signal?.aborted) throw error;
    throw new ApiError("无法连接服务，请确认服务地址和运行状态。", { isNetwork: true });
  } finally {
    window.clearTimeout(timer);
    options?.signal?.removeEventListener("abort", onExternalAbort);
  }

  if (response.status === 401 && token) {
    onUnauthorized?.(scope, token);
  }

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

export async function postSse<TEvent>(
  scope: Scope,
  token: string | undefined,
  path: string,
  body: unknown,
  onEvent: (event: TEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const url = `${baseUrlFor(scope)}${path}`;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    Accept: "text/event-stream",
  };
  if (token) headers.Authorization = `Bearer ${token}`;

  let response: Response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers,
      body: JSON.stringify(body),
      signal,
    });
  } catch {
    if (signal?.aborted) return;
    throw new ApiError("无法连接服务，请确认服务地址和运行状态。", { isNetwork: true });
  }

  if (response.status === 401 && token) {
    onUnauthorized?.(scope, token);
  }

  if (!response.ok) {
    throw await parseErrorResponse(response);
  }

  if (!response.body) {
    throw new ApiError("服务端未返回可读的流式响应。");
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";

  const flushFrame = (frame: string) => {
    const dataLines = frame
      .split(/\r?\n/)
      .filter((line) => line.startsWith("data:"))
      .map((line) => line.slice(5).trim());
    if (!dataLines.length) return;
    const raw = dataLines.join("\n");
    if (!raw || raw === "[DONE]") return;
    onEvent(JSON.parse(raw) as TEvent);
  };

  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const parts = buffer.split(/\r?\n\r?\n/);
      buffer = parts.pop() ?? "";
      for (const frame of parts) {
        flushFrame(frame);
      }
    }
    buffer += decoder.decode();
    if (buffer.trim()) flushFrame(buffer);
  } catch (error) {
    if (signal?.aborted) return;
    throw error;
  } finally {
    reader.releaseLock();
  }
}

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  if (error instanceof Error && error.message) return error.message;
  return "操作未完成，请重试。";
}

export function extractFieldErrors(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError) || !Array.isArray(error.detail)) return {};
  const result: Record<string, string> = {};
  for (const item of error.detail) {
    if (!item.msg || !item.loc?.length) continue;
    const field = item.loc.length >= 2 ? String(item.loc[1]) : "_root";
    if (!result[field]) result[field] = item.msg;
  }
  return result;
}
