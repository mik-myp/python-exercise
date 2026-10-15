import axios from "axios";
import { clearToken, getToken, SESSION_EXPIRED_EVENT } from "./session";

const request = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "/api",
  timeout: 10_000,
});

request.interceptors.request.use((config) => {
  const token = getToken();
  if (token && !["/user/login", "/user/register"].includes(config.url ?? "")) {
    config.headers.set("Authorization", `Bearer ${token}`);
  }
  return config;
});

request.interceptors.response.use(
  (response) => response,
  (error: unknown) => {
    if (axios.isAxiosError(error) && error.response?.status === 401) {
      const token = getToken();
      if (token && error.config?.headers.get("Authorization") === `Bearer ${token}`) {
        clearToken();
        window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT));
      }
    }
    return Promise.reject(error);
  },
);

interface ValidationIssue {
  loc?: (string | number)[];
  msg?: string;
}

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError<{ detail?: string | ValidationIssue[] }>(error)) {
    const detail = error.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
      return detail
        .map((issue) => `${issue.loc?.slice(1).join(".") || "输入"}：${issue.msg || "格式不正确"}`)
        .join("；");
    }
    if (error.code === "ECONNABORTED" || error.code === "ETIMEDOUT") {
      return "请求超时，请稍后重试。";
    }
    if (!error.response || error.response.status === 502 || error.response.status === 504) {
      return "暂时连接不上服务，请确认后端已启动后重试。";
    }
    return `请求未成功（${error.response.status}），请稍后重试。`;
  }
  return "操作未完成，请稍后重试。";
}

export default request;
