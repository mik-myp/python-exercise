import { HttpResponse } from "msw";
import type {
  ChatMessage,
  ChatSession,
  EntryV1,
  EntryV2,
  LlmCallLog,
  ReadingNote,
  Status,
  Tag,
  Version,
} from "@/shared/api/types";

export type MockUser = { id: string; username: string; password: string };

export type MockStore = {
  users: MockUser[];
  tokens: Record<string, { userId: string; expiresAt: number }>;
  entries: Record<string, (EntryV1 | EntryV2)[]>;
  tags: Record<string, Tag[]>;
  books: { book_id: string; title: string; author: string }[];
  notes: Record<string, ReadingNote[]>;
  chatSessions: Record<string, ChatSession[]>;
  chatMessages: Record<string, ChatMessage[]>;
  llmLogs: Record<string, LlmCallLog[]>;
};

const createEmptyStore = (): MockStore => ({
  users: [],
  tokens: {},
  entries: {},
  tags: {},
  books: [],
  notes: {},
  chatSessions: {},
  chatMessages: {},
  llmLogs: {},
});

export const stores: Record<Version, MockStore> = {
  v1: createEmptyStore(),
  v2: createEmptyStore(),
};

export const uid = () => crypto.randomUUID();
export const now = () => new Date().toISOString();
export const compareCodePoint = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);

export const fail = (status: number, detail: string) =>
  HttpResponse.json(
    { detail },
    { status, headers: status === 401 ? { "WWW-Authenticate": "Bearer" } : undefined },
  );

export const invalid = (
  field: string | null,
  msg: string,
  location: "body" | "query" = "body",
  type = "value_error",
) =>
  HttpResponse.json(
    { detail: [{ loc: field ? [location, field] : [location], msg, type }] },
    { status: 422 },
  );

export const rejectUnknownQuery = (url: URL, allowed: string[] = []) => {
  const unsupported = [...url.searchParams.keys()].find((key) => !allowed.includes(key));
  return unsupported !== undefined
    ? invalid(unsupported, "不支持的查询参数", "query", "extra_forbidden")
    : undefined;
};

export const validText = (value: unknown, max: number): value is string =>
  typeof value === "string" && [...value.trim()].length > 0 && [...value.trim()].length <= max;

export const validLongText = (value: unknown): value is string =>
  typeof value === "string" && [...value.trim()].length > 0;

export const validStatus = (value: unknown): value is Status =>
  value === "want" || value === "reading" || value === "finished";

export const validDate = (value: unknown) =>
  value === null ||
  (typeof value === "string" &&
    /^\d{4}-\d{2}-\d{2}$/.test(value) &&
    !Number.isNaN(Date.parse(`${value}T00:00:00Z`)) &&
    new Date(`${value}T00:00:00Z`).toISOString().slice(0, 10) === value);

export const badKeys = (body: Record<string, unknown>, allowed: string[]) =>
  Object.keys(body).some((key) => !allowed.includes(key));

export const getBody = async (request: Request): Promise<Record<string, unknown>> => {
  try {
    const body: unknown = await request.json();
    return body && typeof body === "object" && !Array.isArray(body)
      ? (body as Record<string, unknown>)
      : { invalid: true };
  } catch {
    return { invalid: true };
  }
};

export const publicUser = (u: MockUser) => ({ id: u.id, username: u.username });

export const getStore = (version: string) =>
  version === "v1" || version === "v2" ? stores[version] : undefined;

export const getUser = (store: MockStore, request: Request) => {
  const header = request.headers.get("Authorization") ?? "";
  const match = header.match(/^bearer\s+(.+)$/i);
  const token = match ? match[1].trim() : "";
  return store.users.find(
    (user) =>
      user.id === store.tokens[token]?.userId && (store.tokens[token]?.expiresAt ?? 0) > Date.now(),
  );
};

export const tagsFor = (store: MockStore, user: MockUser, entry: EntryV2): EntryV2 => ({
  ...entry,
  tags: entry.tags
    .map((tag) => store.tags[user.id].find((t) => t.tag_id === tag.tag_id))
    .filter((tag): tag is Tag => Boolean(tag))
    .sort(
      (a, b) =>
        compareCodePoint(a.created_at, b.created_at) || compareCodePoint(a.tag_id, b.tag_id),
    ),
});

export const sortedTags = (tags: Tag[]) =>
  [...tags].sort(
    (a, b) => compareCodePoint(a.created_at, b.created_at) || compareCodePoint(a.tag_id, b.tag_id),
  );
