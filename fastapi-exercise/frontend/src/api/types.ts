export type Version = "v1" | "v2";
export type Source = "mock" | "real";
export type Status = "want" | "reading" | "finished";
export type Scope = { version: Version; source: Source };
export type User = { id: string; username: string };
export type Token = { access_token: string; token_type: "bearer"; expires_in: number };
export type Tag = { tag_id: string; name: string; created_at: string };
export type EntryV1 = {
  entry_id: string;
  book: { title: string; author: string };
  status: Status;
};
export type EntryV2 = {
  entry_id: string;
  book: { book_id: string; title: string; author: string };
  status: Status;
  rating: number | null;
  started_at: string | null;
  finished_at: string | null;
  tags: Tag[];
  created_at: string;
  updated_at: string;
};
export type Entry = EntryV1 | EntryV2;
export type Page = { items: EntryV2[]; total: number; offset: number; limit: number };
export type Credentials = { username: string; password: string };
export type EntryCreate = {
  title: string;
  author: string;
  status: Status;
  rating?: number | null;
  started_at?: string | null;
  finished_at?: string | null;
};
export type EntryUpdate = Partial<EntryCreate>;
export type Filters = {
  q?: string;
  status?: Status;
  tag_id?: string;
  sort?: "created_at_desc" | "created_at_asc";
  offset?: number;
  limit?: number;
};
export const isV2 = (entry: Entry): entry is EntryV2 => "tags" in entry;
export const statusLabels: Record<Status, string> = {
  want: "想读",
  reading: "在读",
  finished: "已读",
};
