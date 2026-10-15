import request from "@/utils/request";
import type { Credentials, Token, User } from "@/types/api";

export async function registerUser(credentials: Credentials) {
  return (await request.post<User>("/user/register", credentials)).data;
}

export async function loginUser(credentials: Credentials) {
  const body = new URLSearchParams({
    username: credentials.username.trim(),
    password: credentials.password,
  });
  return (await request.post<Token>("/user/login", body)).data;
}

export async function getCurrentUser(signal?: AbortSignal) {
  return (await request.get<User>("/user/me", { signal })).data;
}
