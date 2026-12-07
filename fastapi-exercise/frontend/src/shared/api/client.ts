import { postSse, requestJson } from "./http";
import type {
  ChatMessage,
  ChatSession,
  ChatStreamEvent,
  ChatTurn,
  Credentials,
  Entry,
  EntryCreate,
  EntryFilters,
  EntryPage,
  EntryUpdate,
  HealthResponse,
  LlmCallLog,
  NoteCreate,
  NoteFilters,
  NotePage,
  NoteUpdate,
  ReadingNote,
  Scope,
  Tag,
  Token,
  User,
} from "./types";

export function createClient(scope: Scope, token?: string) {
  return {
    // 公共与认证
    health: (signal?: AbortSignal) =>
      requestJson<HealthResponse>(scope, undefined, "/health", { signal }),
    register: (body: Credentials) =>
      requestJson<User>(scope, undefined, "/auth/register", { method: "POST", body }),
    login: (body: Credentials) =>
      requestJson<Token>(scope, undefined, "/auth/login", { method: "POST", body }),
    me: (signal?: AbortSignal) => requestJson<User>(scope, token, "/users/me", { signal }),

    // 书架记录
    entries: (filters: EntryFilters, signal?: AbortSignal) =>
      requestJson<Entry[] | EntryPage>(scope, token, "/entries", {
        params: scope.version === "v2" ? filters : undefined,
        signal,
      }),
    entry: (id: string, signal?: AbortSignal) =>
      requestJson<Entry>(scope, token, `/entries/${id}`, { signal }),
    createEntry: (body: EntryCreate) =>
      requestJson<Entry>(scope, token, "/entries", { method: "POST", body }),
    updateEntry: (id: string, body: EntryUpdate) =>
      requestJson<Entry>(scope, token, `/entries/${id}`, { method: "PATCH", body }),
    deleteEntry: (id: string) =>
      requestJson<void>(scope, token, `/entries/${id}`, { method: "DELETE" }),

    // 个人标签（v2）
    tags: (signal?: AbortSignal) => requestJson<Tag[]>(scope, token, "/tags", { signal }),
    createTag: (name: string) =>
      requestJson<Tag>(scope, token, "/tags", { method: "POST", body: { name } }),
    renameTag: (id: string, name: string) =>
      requestJson<Tag>(scope, token, `/tags/${id}`, { method: "PATCH", body: { name } }),
    deleteTag: (id: string) => requestJson<void>(scope, token, `/tags/${id}`, { method: "DELETE" }),
    attachTag: (entryId: string, tagId: string) =>
      requestJson<void>(scope, token, `/entries/${entryId}/tags/${tagId}`, { method: "PUT" }),
    detachTag: (entryId: string, tagId: string) =>
      requestJson<void>(scope, token, `/entries/${entryId}/tags/${tagId}`, { method: "DELETE" }),

    // 读书笔记（v2）
    notes: (filters: NoteFilters, signal?: AbortSignal) =>
      requestJson<NotePage>(scope, token, "/notes", { params: filters, signal }),
    note: (id: string, signal?: AbortSignal) =>
      requestJson<ReadingNote>(scope, token, `/notes/${id}`, { signal }),
    createNote: (body: NoteCreate) =>
      requestJson<ReadingNote>(scope, token, "/notes", { method: "POST", body }),
    updateNote: (id: string, body: NoteUpdate) =>
      requestJson<ReadingNote>(scope, token, `/notes/${id}`, { method: "PATCH", body }),
    deleteNote: (id: string) =>
      requestJson<void>(scope, token, `/notes/${id}`, { method: "DELETE" }),

    // 多轮聊天（v2，含同步与 SSE 流式）
    chatSessions: (signal?: AbortSignal) =>
      requestJson<{ items: ChatSession[] }>(scope, token, "/chat/sessions", { signal }).then(
        (res) => res.items,
      ),
    createChatSession: (title?: string | null) =>
      requestJson<ChatSession>(scope, token, "/chat/sessions", {
        method: "POST",
        body: title ? { title } : {},
      }),
    chatMessages: (sessionId: string, signal?: AbortSignal) =>
      requestJson<{ items: ChatMessage[] }>(scope, token, `/chat/sessions/${sessionId}/messages`, {
        signal,
      }).then((res) => res.items),
    sendChatMessage: (sessionId: string, content: string, signal?: AbortSignal) =>
      requestJson<ChatTurn>(scope, token, `/chat/sessions/${sessionId}/messages`, {
        method: "POST",
        body: { content },
        signal,
        timeoutMs: 65_000,
      }),
    streamChatMessage: (
      sessionId: string,
      content: string,
      onEvent: (event: ChatStreamEvent) => void,
      signal?: AbortSignal,
    ) =>
      postSse<ChatStreamEvent>(
        scope,
        token,
        `/chat/sessions/${sessionId}/messages/stream`,
        { content },
        onEvent,
        signal,
      ),

    // LLM 调用账本（v2）
    llmLogs: (signal?: AbortSignal) =>
      requestJson<{ items: LlmCallLog[] }>(scope, token, "/llm-logs", { signal }).then(
        (res) => res.items,
      ),
  };
}
