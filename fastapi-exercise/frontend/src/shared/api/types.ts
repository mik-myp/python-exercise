export type Version = "v1" | "v2";
export type Source = "mock" | "real";
export type Status = "want" | "reading" | "finished";
export type SortOrder = "created_at_desc" | "created_at_asc";
export type Scope = { version: Version; source: Source };

export type HealthResponse = {
  status: string;
  version: string;
};

export type User = {
  id: string;
  username: string;
};

export type Credentials = {
  username: string;
  password: string;
};

export type Token = {
  access_token: string;
  token_type: "bearer";
  expires_in: number;
};

export type Tag = {
  tag_id: string;
  name: string;
  created_at: string;
};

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

export type EntryPage = {
  items: EntryV2[];
  total: number;
  offset: number;
  limit: number;
};

export type EntryCreate = {
  title: string;
  author: string;
  status: Status;
  rating?: number | null;
  started_at?: string | null;
  finished_at?: string | null;
};

export type EntryUpdate = Partial<EntryCreate>;

export type EntryFilters = {
  q?: string;
  status?: Status;
  tag_id?: string;
  sort?: SortOrder;
  offset?: number;
  limit?: number;
};

export type ReadingNote = {
  note_id: string;
  entry_id: string | null;
  title: string;
  content: string;
  created_at: string;
  updated_at: string;
};

export type NotePage = {
  items: ReadingNote[];
  total: number;
  offset: number;
  limit: number;
};

export type NoteCreate = {
  title: string;
  content: string;
  entry_id?: string | null;
};

export type NoteUpdate = Partial<NoteCreate>;

export type NoteFilters = {
  q?: string;
  entry_id?: string;
  sort?: SortOrder;
  offset?: number;
  limit?: number;
};

export type ChatSession = {
  session_id: string;
  title: string;
  created_at: string;
  updated_at: string;
};

export type ChatMessage = {
  message_id: string;
  session_id: string;
  seq: number;
  role: "system" | "user" | "assistant" | "tool";
  content: string;
  created_at: string;
};

export type ChatTurn = {
  user_message: ChatMessage;
  assistant_message: ChatMessage;
};

export type ChatStreamEvent =
  | { type: "delta"; content: string }
  | { type: "done"; user_message_id: string; assistant_message_id: string }
  | { type: "error"; detail: string };

export type LlmCallLog = {
  log_id: string;
  session_id: string | null;
  assistant_message_id: string | null;
  req_model: string;
  res_model: string | null;
  status: "ok" | "error";
  finish_reason: string | null;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  latency_ms: number;
  error_message: string | null;
  created_at: string;
};

export const isV2 = (entry: Entry): entry is EntryV2 => "tags" in entry;

export const statusLabels: Record<Status, string> = {
  want: "想读",
  reading: "在读",
  finished: "已读",
};
