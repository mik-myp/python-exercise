import { http, HttpResponse } from "msw";
import type {
  ChatMessage,
  ChatSession,
  EntryV1,
  EntryV2,
  LlmCallLog,
  ReadingNote,
  Status,
} from "@/shared/api/types";
import {
  badKeys,
  compareCodePoint,
  fail,
  getBody,
  getStore,
  getUser,
  invalid,
  now,
  publicUser,
  rejectUnknownQuery,
  sortedTags,
  tagsFor,
  uid,
  validDate,
  validLongText,
  validStatus,
  validText,
} from "./store";

function buildMockReply(question: string, historyCount: number): string {
  if (historyCount > 0) {
    return `（Mock 演示 · 已携带 ${historyCount} 条历史上下文）收到你的追问「${question.slice(0, 24)}」。切换到「真实接口」后，将直接连接本地 FastAPI v2 后端与真实大模型进行流式推理并入账。`;
  }
  return `（Mock 演示回复）关于「${question.slice(0, 28)}」，建议先回到读书笔记把核心观点拆成三句自己的话，再对照书架上的相关书目做横向比较。切换到「真实接口」即可体验真实 LLM 流式回复。`;
}

export const handlers = [
  http.all("/__mock/:version/*", async ({ request, params }) => {
    const version = String(params.version);
    const store = getStore(version);
    if (!store) return fail(404, "版本不存在");

    const url = new URL(request.url);
    const path = url.pathname.replace(`/__mock/${version}`, "");
    const method = request.method;

    // 1. 健康检查
    if (path === "/health" && method === "GET") {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      return HttpResponse.json({ status: "ok", version });
    }

    // 2. 注册与登录
    if ((path === "/auth/register" || path === "/auth/login") && method === "POST") {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      const body = await getBody(request);
      if (
        badKeys(body, ["username", "password"]) ||
        !validText(body.username, 50) ||
        typeof body.password !== "string" ||
        [...body.password].length < 8 ||
        [...body.password].length > 128
      ) {
        return invalid("username", "用户名或密码格式不正确");
      }
      const username = body.username.trim();
      const existing = store.users.find((u) => u.username === username);
      if (path.endsWith("register")) {
        if (existing) return fail(409, "用户名已存在");
        const user = { id: uid(), username, password: body.password };
        store.users.push(user);
        store.entries[user.id] = [];
        store.tags[user.id] = [];
        store.notes[user.id] = [];
        store.chatSessions[user.id] = [];
        store.llmLogs[user.id] = [];
        return HttpResponse.json(publicUser(user), { status: 201 });
      }
      if (!existing || existing.password !== body.password) {
        return fail(401, "用户名或密码错误");
      }
      const token = uid();
      store.tokens[token] = { userId: existing.id, expiresAt: Date.now() + 1800_000 };
      return HttpResponse.json({ access_token: token, token_type: "bearer", expires_in: 1800 });
    }

    // 以下全部需要认证
    const user = getUser(store, request);
    if (!user) return fail(401, "登录已失效，请重新登录或注册");

    if (path === "/users/me" && method === "GET") {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      return HttpResponse.json(publicUser(user));
    }

    const entries = store.entries[user.id];
    const tags = store.tags[user.id];
    const notes = store.notes[user.id];
    const sessions = store.chatSessions[user.id];
    const logs = store.llmLogs[user.id];

    // 3. 书架列表与创建
    if (path === "/entries" && method === "GET") {
      if (version === "v1") {
        const badQuery = rejectUnknownQuery(url);
        if (badQuery) return badQuery;
        return HttpResponse.json(
          [...entries].sort((a, b) => compareCodePoint(a.entry_id, b.entry_id)),
        );
      }
      const allowed = ["offset", "limit", "q", "status", "tag_id", "sort"];
      const badQuery = rejectUnknownQuery(url, allowed);
      if (badQuery) return badQuery;
      const offsetRaw = url.searchParams.get("offset");
      const limitRaw = url.searchParams.get("limit");
      const offset = Number(offsetRaw ?? 0);
      const limit = Number(limitRaw ?? 20);
      const q = url.searchParams.get("q");
      const status = url.searchParams.get("status");
      const tagId = url.searchParams.get("tag_id");
      const sort = url.searchParams.get("sort") ?? "created_at_desc";
      if (
        (offsetRaw !== null && !/^[0-9]+$/.test(offsetRaw)) ||
        !Number.isInteger(offset) ||
        offset < 0
      )
        return invalid("offset", "查询参数不正确", "query");
      if (
        (limitRaw !== null && !/^[0-9]+$/.test(limitRaw)) ||
        !Number.isInteger(limit) ||
        limit < 1 ||
        limit > 100
      )
        return invalid("limit", "查询参数不正确", "query");
      if (q !== null && (!q.trim() || [...q.trim()].length > 100))
        return invalid("q", "查询参数不正确", "query");
      if (status !== null && !validStatus(status))
        return invalid("status", "查询参数不正确", "query");
      if (!["created_at_desc", "created_at_asc"].includes(sort))
        return invalid("sort", "查询参数不正确", "query");
      if (tagId !== null && !tags.some((t) => t.tag_id === tagId)) return fail(404, "标签不存在");

      let result = (entries as EntryV2[]).map((e) => tagsFor(store, user, e));
      if (q)
        result = result.filter(
          (e) => e.book.title.includes(q.trim()) || e.book.author.includes(q.trim()),
        );
      if (status) result = result.filter((e) => e.status === status);
      if (tagId) result = result.filter((e) => e.tags.some((t) => t.tag_id === tagId));
      result.sort(
        (a, b) =>
          (sort === "created_at_desc"
            ? compareCodePoint(b.created_at, a.created_at)
            : compareCodePoint(a.created_at, b.created_at)) ||
          compareCodePoint(a.entry_id, b.entry_id),
      );
      return HttpResponse.json({
        items: result.slice(offset, offset + limit),
        total: result.length,
        offset,
        limit,
      });
    }

    if (path === "/entries" && method === "POST") {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      const body = await getBody(request);
      const allowed =
        version === "v1"
          ? ["title", "author", "status"]
          : ["title", "author", "status", "rating", "started_at", "finished_at"];
      if (
        badKeys(body, allowed) ||
        !validText(body.title, 200) ||
        !validText(body.author, 100) ||
        (body.status !== undefined && !validStatus(body.status))
      ) {
        return invalid("title", "书名、作者或阅读状态不正确");
      }
      if (version === "v2") {
        if (
          body.rating !== undefined &&
          body.rating !== null &&
          (typeof body.rating !== "number" ||
            !Number.isInteger(body.rating) ||
            body.rating < 1 ||
            body.rating > 5)
        )
          return invalid("rating", "评分需要为 1～5 的整数");
        if (body.started_at !== undefined && !validDate(body.started_at))
          return invalid("started_at", "开始日期格式不正确");
        if (body.finished_at !== undefined && !validDate(body.finished_at))
          return invalid("finished_at", "结束日期格式不正确");
        if (
          typeof body.started_at === "string" &&
          typeof body.finished_at === "string" &&
          body.started_at > body.finished_at
        )
          return invalid(null, "开始日期不能晚于结束日期");
      }
      const title = body.title.trim();
      const author = body.author.trim();
      if (entries.some((e) => e.book.title === title && e.book.author === author))
        return fail(409, "该书已在书架中");
      const status = (body.status ?? "want") as Status;
      if (version === "v1") {
        const entry: EntryV1 = { entry_id: uid(), book: { title, author }, status };
        entries.push(entry);
        return HttpResponse.json(entry, { status: 201 });
      }
      let book = store.books.find((b) => b.title === title && b.author === author);
      if (!book) {
        book = { book_id: uid(), title, author };
        store.books.push(book);
      }
      const time = now();
      const entry: EntryV2 = {
        entry_id: uid(),
        book,
        status,
        rating: (body.rating ?? null) as number | null,
        started_at: (body.started_at ?? null) as string | null,
        finished_at: (body.finished_at ?? null) as string | null,
        tags: [],
        created_at: time,
        updated_at: time,
      };
      entries.push(entry);
      return HttpResponse.json(entry, { status: 201 });
    }

    // 4. 个人标签（v2）
    if (version === "v2" && path === "/tags") {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      if (method === "GET") return HttpResponse.json(sortedTags(tags));
      if (method === "POST") {
        const body = await getBody(request);
        if (badKeys(body, ["name"]) || !validText(body.name, 50))
          return invalid("name", "标签名称为 1～50 个字符");
        const name = body.name.trim();
        if (tags.some((t) => t.name === name)) return fail(409, "标签名称已存在");
        const tag = { tag_id: uid(), name, created_at: now() };
        tags.push(tag);
        return HttpResponse.json(tag, { status: 201 });
      }
    }

    const tagMatch = path.match(/^\/tags\/([^/]+)$/);
    if (version === "v2" && tagMatch) {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      const index = tags.findIndex((t) => t.tag_id === tagMatch[1]);
      if (index < 0) return fail(404, "标签不存在");
      if (method === "DELETE") {
        tags.splice(index, 1);
        return new HttpResponse(null, { status: 204 });
      }
      if (method === "PATCH") {
        const body = await getBody(request);
        if (badKeys(body, ["name"]) || !validText(body.name, 50))
          return invalid("name", "标签名称为 1～50 个字符");
        const name = body.name.trim();
        if (tags.some((t) => t.name === name && t.tag_id !== tagMatch[1]))
          return fail(409, "标签名称已存在");
        tags[index].name = name;
        return HttpResponse.json(tags[index]);
      }
    }

    // 5. 书架记录详情、修改、删除与关联标签
    const entryMatch = path.match(/^\/entries\/([^/]+)(?:\/tags\/([^/]+))?$/);
    if (entryMatch) {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      const index = entries.findIndex((e) => e.entry_id === entryMatch[1]);
      if (index < 0) return fail(404, "书架记录不存在");
      const entry = entries[index];
      if (entryMatch[2]) {
        if (version !== "v2") return fail(404, "接口不存在");
        const rawBody = await request.text();
        if (rawBody.trim() !== "")
          return invalid(null, "该接口不接受请求体", "body", "extra_forbidden");
        const tag = tags.find((t) => t.tag_id === entryMatch[2]);
        if (!tag) return fail(404, "标签不存在");
        const v2 = entry as EntryV2;
        const position = v2.tags.findIndex((t) => t.tag_id === tag.tag_id);
        if (method === "PUT") {
          if (position >= 0) return fail(409, "标签已关联");
          v2.tags.push(tag);
          return new HttpResponse(null, { status: 204 });
        }
        if (method === "DELETE") {
          if (position < 0) return fail(404, "标签关联不存在");
          v2.tags.splice(position, 1);
          return new HttpResponse(null, { status: 204 });
        }
        return fail(405, "方法不允许");
      }
      if (method === "GET")
        return HttpResponse.json(version === "v2" ? tagsFor(store, user, entry as EntryV2) : entry);
      if (method === "DELETE") {
        entries.splice(index, 1);
        // 模拟 reading_notes.entry_id ON DELETE SET NULL
        for (const note of notes) {
          if (note.entry_id === entry.entry_id) note.entry_id = null;
        }
        return new HttpResponse(null, { status: 204 });
      }
      if (method === "PATCH") {
        const body = await getBody(request);
        const allowed =
          version === "v1"
            ? ["title", "author", "status"]
            : ["status", "rating", "started_at", "finished_at"];
        if (
          badKeys(body, allowed) ||
          ("status" in body && !validStatus(body.status)) ||
          ("title" in body && !validText(body.title, 200)) ||
          ("author" in body && !validText(body.author, 100))
        )
          return invalid(null, "提交的字段不正确");
        if (version === "v1") {
          const title = typeof body.title === "string" ? body.title.trim() : entry.book.title;
          const author = typeof body.author === "string" ? body.author.trim() : entry.book.author;
          if (
            entries.some(
              (e) =>
                e.entry_id !== entry.entry_id && e.book.title === title && e.book.author === author,
            )
          )
            return fail(409, "该书已在书架中");
          const updated: EntryV1 = {
            ...entry,
            book: { title, author },
            status: (body.status ?? entry.status) as Status,
          };
          entries[index] = updated;
          return HttpResponse.json(updated);
        }
        const v2 = entry as EntryV2;
        if (
          "rating" in body &&
          body.rating !== null &&
          (typeof body.rating !== "number" ||
            !Number.isInteger(body.rating) ||
            body.rating < 1 ||
            body.rating > 5)
        )
          return invalid("rating", "评分需要为 1～5 的整数");
        if ("started_at" in body && !validDate(body.started_at))
          return invalid("started_at", "开始日期格式不正确");
        if ("finished_at" in body && !validDate(body.finished_at))
          return invalid("finished_at", "结束日期格式不正确");
        const started = "started_at" in body ? (body.started_at as string | null) : v2.started_at;
        const finished =
          "finished_at" in body ? (body.finished_at as string | null) : v2.finished_at;
        if (started && finished && started > finished)
          return invalid(null, "开始日期不能晚于结束日期");
        const changed = Object.entries(body).some(([k, v]) => v2[k as keyof EntryV2] !== v);
        const updated = { ...v2, ...body, updated_at: changed ? now() : v2.updated_at } as EntryV2;
        entries[index] = updated;
        return HttpResponse.json(tagsFor(store, user, updated));
      }
    }

    // 6. 读书笔记（v2）
    if (version === "v2" && path === "/notes") {
      if (method === "GET") {
        const allowed = ["offset", "limit", "q", "entry_id", "sort"];
        const badQuery = rejectUnknownQuery(url, allowed);
        if (badQuery) return badQuery;
        const offset = Number(url.searchParams.get("offset") ?? 0);
        const limit = Number(url.searchParams.get("limit") ?? 20);
        const q = url.searchParams.get("q");
        const entryId = url.searchParams.get("entry_id");
        const sort = url.searchParams.get("sort") ?? "created_at_desc";
        if (entryId && !entries.some((e) => e.entry_id === entryId)) {
          return fail(404, "书架记录不存在");
        }
        let result = [...notes];
        if (entryId) result = result.filter((n) => n.entry_id === entryId);
        if (q)
          result = result.filter((n) => n.title.includes(q.trim()) || n.content.includes(q.trim()));
        result.sort(
          (a, b) =>
            (sort === "created_at_asc"
              ? compareCodePoint(a.created_at, b.created_at)
              : compareCodePoint(b.created_at, a.created_at)) ||
            compareCodePoint(a.note_id, b.note_id),
        );
        return HttpResponse.json({
          items: result.slice(offset, offset + limit),
          total: result.length,
          offset,
          limit,
        });
      }
      if (method === "POST") {
        const badQuery = rejectUnknownQuery(url);
        if (badQuery) return badQuery;
        const body = await getBody(request);
        if (
          badKeys(body, ["title", "content", "entry_id"]) ||
          !validText(body.title, 200) ||
          !validLongText(body.content)
        ) {
          return invalid("title", "标题或正文不能为空");
        }
        const entryId = (body.entry_id ?? null) as string | null;
        if (entryId !== null && !entries.some((e) => e.entry_id === entryId)) {
          return fail(404, "书架记录不存在");
        }
        const time = now();
        const note: ReadingNote = {
          note_id: uid(),
          entry_id: entryId,
          title: body.title.trim(),
          content: body.content.trim(),
          created_at: time,
          updated_at: time,
        };
        notes.push(note);
        return HttpResponse.json(note, { status: 201 });
      }
    }

    const noteMatch = path.match(/^\/notes\/([^/]+)$/);
    if (version === "v2" && noteMatch) {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      const index = notes.findIndex((n) => n.note_id === noteMatch[1]);
      if (index < 0) return fail(404, "笔记不存在");
      if (method === "GET") return HttpResponse.json(notes[index]);
      if (method === "DELETE") {
        notes.splice(index, 1);
        return new HttpResponse(null, { status: 204 });
      }
      if (method === "PATCH") {
        const body = await getBody(request);
        if (
          badKeys(body, ["title", "content", "entry_id"]) ||
          ("title" in body && !validText(body.title, 200)) ||
          ("content" in body && !validLongText(body.content))
        ) {
          return invalid("title", "笔记字段格式不正确");
        }
        if ("entry_id" in body && body.entry_id !== null) {
          if (!entries.some((e) => e.entry_id === body.entry_id)) {
            return fail(404, "书架记录不存在");
          }
        }
        const current = notes[index];
        const next: ReadingNote = {
          ...current,
          title: typeof body.title === "string" ? body.title.trim() : current.title,
          content: typeof body.content === "string" ? body.content.trim() : current.content,
          entry_id: "entry_id" in body ? (body.entry_id as string | null) : current.entry_id,
        };
        const changed =
          next.title !== current.title ||
          next.content !== current.content ||
          next.entry_id !== current.entry_id;
        if (changed) next.updated_at = now();
        notes[index] = next;
        return HttpResponse.json(next);
      }
    }

    // 7. 聊天会话（v2）
    if (version === "v2" && path === "/chat/sessions") {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      if (method === "GET") {
        const sorted = [...sessions].sort(
          (a, b) =>
            compareCodePoint(b.updated_at, a.updated_at) ||
            compareCodePoint(a.session_id, b.session_id),
        );
        return HttpResponse.json({ items: sorted });
      }
      if (method === "POST") {
        const body = await getBody(request);
        if (badKeys(body, ["title"])) return invalid("title", "不支持的字段");
        if (body.title !== undefined && body.title !== null && !validText(body.title, 200)) {
          return invalid("title", "会话标题为 1～200 个字符");
        }
        const time = now();
        const session: ChatSession = {
          session_id: uid(),
          title: typeof body.title === "string" ? body.title.trim() : "新对话",
          created_at: time,
          updated_at: time,
        };
        sessions.push(session);
        store.chatMessages[session.session_id] = [];
        return HttpResponse.json(session, { status: 201 });
      }
    }

    const chatMsgMatch = path.match(/^\/chat\/sessions\/([^/]+)\/messages(\/stream)?$/);
    if (version === "v2" && chatMsgMatch) {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      const sessionId = chatMsgMatch[1];
      const isStream = Boolean(chatMsgMatch[2]);
      const session = sessions.find((s) => s.session_id === sessionId);
      if (!session) return fail(404, "会话不存在");
      const history = store.chatMessages[sessionId] ?? [];

      if (method === "GET" && !isStream) {
        return HttpResponse.json({ items: [...history].sort((a, b) => a.seq - b.seq) });
      }

      if (method === "POST") {
        const body = await getBody(request);
        if (badKeys(body, ["content"]) || !validLongText(body.content)) {
          return invalid("content", "请输入对话内容");
        }
        const question = body.content.trim();
        const lastSeq = history.length ? history[history.length - 1].seq : 0;
        const replyText = buildMockReply(question, history.length);
        const promptTokens = 24 + history.length * 18 + Math.ceil(question.length * 1.1);
        const completionTokens = Math.ceil(replyText.length * 1.1);

        const persistTurn = (latencyMs: number) => {
          const ts = now();
          const userMessage: ChatMessage = {
            message_id: uid(),
            session_id: sessionId,
            seq: lastSeq + 1,
            role: "user",
            content: question,
            created_at: ts,
          };
          const assistantMessage: ChatMessage = {
            message_id: uid(),
            session_id: sessionId,
            seq: lastSeq + 2,
            role: "assistant",
            content: replyText,
            created_at: ts,
          };
          history.push(userMessage, assistantMessage);
          store.chatMessages[sessionId] = history;
          session.updated_at = ts;
          const log: LlmCallLog = {
            log_id: uid(),
            session_id: sessionId,
            assistant_message_id: assistantMessage.message_id,
            req_model: "mock/memory-assistant",
            res_model: "mock/memory-assistant-v1",
            status: "ok",
            finish_reason: "stop",
            prompt_tokens: promptTokens,
            completion_tokens: completionTokens,
            latency_ms: latencyMs,
            error_message: null,
            created_at: ts,
          };
          logs.push(log);
          return { userMessage, assistantMessage };
        };

        if (!isStream) {
          const { userMessage, assistantMessage } = persistTurn(320);
          return HttpResponse.json(
            { user_message: userMessage, assistant_message: assistantMessage },
            { status: 201 },
          );
        }

        // 真实模拟 SSE 分片吐字
        const encoder = new TextEncoder();
        const started = performance.now();
        const stream = new ReadableStream({
          async start(controller) {
            const chunks = replyText.match(/.{1,4}/gu) ?? [replyText];
            for (const piece of chunks) {
              await new Promise((resolve) => setTimeout(resolve, 25));
              controller.enqueue(
                encoder.encode(`data: ${JSON.stringify({ type: "delta", content: piece })}\n\n`),
              );
            }
            const { userMessage, assistantMessage } = persistTurn(
              Math.max(50, Math.round(performance.now() - started)),
            );
            controller.enqueue(
              encoder.encode(
                `data: ${JSON.stringify({
                  type: "done",
                  user_message_id: userMessage.message_id,
                  assistant_message_id: assistantMessage.message_id,
                })}\n\n`,
              ),
            );
            controller.close();
          },
        });
        return new HttpResponse(stream, {
          status: 200,
          headers: {
            "Content-Type": "text/event-stream; charset=utf-8",
            "Cache-Control": "no-cache",
          },
        });
      }
    }

    // 8. LLM 调用账本（v2）
    if (version === "v2" && path === "/llm-logs" && method === "GET") {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      const sorted = [...logs].sort(
        (a, b) =>
          compareCodePoint(b.created_at, a.created_at) || compareCodePoint(a.log_id, b.log_id),
      );
      return HttpResponse.json({ items: sorted });
    }

    return fail(404, "接口不存在");
  }),
];
