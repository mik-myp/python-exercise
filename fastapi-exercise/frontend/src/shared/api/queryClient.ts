import { QueryClient } from "@tanstack/react-query";
import { ApiError } from "./http";

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (count, error) => {
        if (error instanceof ApiError && error.status !== undefined && error.status < 500) {
          return false;
        }
        return count < 1;
      },
      staleTime: 10_000,
    },
    mutations: { retry: false },
  },
});
