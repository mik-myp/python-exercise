import { createContext, useContext } from "react";
import type { Book, BookInput } from "@/types/api";

interface BooksContextValue {
  books: Book[];
  loading: boolean;
  error: string | null;
  refresh: () => void;
  add: (input: BookInput) => Promise<void>;
  update: (id: string, input: Partial<BookInput>) => Promise<void>;
  remove: (id: string) => Promise<void>;
}

export const BooksContext = createContext<BooksContextValue | null>(null);

export function useBooks() {
  const context = useContext(BooksContext);
  if (!context) throw new Error("useBooks requires BooksProvider");
  return context;
}
