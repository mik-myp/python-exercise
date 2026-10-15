export const TOKEN_KEY = "memory-books.access-token";
export const SESSION_EXPIRED_EVENT = "memory-books:session-expired";

export const getToken = () => localStorage.getItem(TOKEN_KEY);
export const setToken = (token: string) => localStorage.setItem(TOKEN_KEY, token);
export const clearToken = () => localStorage.removeItem(TOKEN_KEY);
