import request from "@/utils/request";
import type { Book, BookInput } from "@/types/api";

export async function listBooks(signal?: AbortSignal) {
  return (await request.get<Book[]>("/books/", { signal })).data;
}

export async function getBook(id: string, signal?: AbortSignal) {
  return (await request.get<Book>(`/books/${encodeURIComponent(id)}`, { signal })).data;
}

export async function createBook(input: BookInput) {
  return (await request.post<Book>("/books/", input)).data;
}

export async function updateBook(id: string, input: Partial<BookInput>) {
  return (await request.patch<Book>(`/books/${encodeURIComponent(id)}`, input)).data;
}

export async function deleteBook(id: string) {
  await request.delete(`/books/${encodeURIComponent(id)}`);
}
