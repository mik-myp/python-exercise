import { useEffect, useRef, useState } from "react";
import type { ReactNode } from "react";
import axios from "axios";
import * as api from "@/api/books";
import { BooksContext } from "@/context/books";
import type { Book, BookInput } from "@/types/api";
import { getErrorMessage } from "@/utils/request";

const sortBooks = (books: Book[]) => [...books].sort((a, b) => a.id.localeCompare(b.id));

export default function BooksProvider({ children }: { children: ReactNode }) {
  const [books, setBooks] = useState<Book[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const generation = useRef(0);

  useEffect(() => {
    const controller = new AbortController();
    const version = ++generation.current;
    api
      .listBooks(controller.signal)
      .then((data) => {
        if (version === generation.current) setBooks(data);
      })
      .catch((cause: unknown) => {
        if (!axios.isCancel(cause) && version === generation.current)
          setError(getErrorMessage(cause));
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [attempt]);

  const add = async (input: BookInput) => {
    const book = await api.createBook(input);
    generation.current++;
    setBooks((current) => sortBooks([...current, book]));
    // A create can finish before the initial list; reload the complete library.
    setLoading(true);
    setError(null);
    setAttempt((value) => value + 1);
  };

  const update = async (id: string, input: Partial<BookInput>) => {
    const book = await api.updateBook(id, input);
    generation.current++;
    setBooks((current) => current.map((item) => (item.id === id ? book : item)));
  };

  const remove = async (id: string) => {
    await api.deleteBook(id);
    generation.current++;
    setBooks((current) => current.filter((item) => item.id !== id));
  };

  return (
    <BooksContext.Provider
      value={{
        books,
        loading,
        error,
        refresh: () => {
          setLoading(true);
          setError(null);
          setAttempt((value) => value + 1);
        },
        add,
        update,
        remove,
      }}
    >
      {children}
    </BooksContext.Provider>
  );
}
