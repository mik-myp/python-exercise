import { createContext, useContext } from "react";
import type { Credentials, User } from "@/types/api";

interface AuthContextValue {
  user: User | null;
  loading: boolean;
  error: string | null;
  signIn: (credentials: Credentials) => Promise<void>;
  signOut: () => void;
  retry: () => void;
}

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth requires AuthProvider");
  return context;
}
