import { http, HttpResponse } from "msw";
import type { EntryV1, EntryV2, Status, Tag, Version } from "../api/types";

type MockUser = { id: string; username: string; password: string };
type Store = {
  users: MockUser[];
  tokens: Record<string, { userId: string; expiresAt: number }>;
  entries: Record<string, (EntryV1 | EntryV2)[]>;
  tags: Record<string, Tag[]>;
  books: { book_id: string; title: string; author: string }[];
};
const stores: Record<Version, Store> = {
  v1: { users: [], tokens: {}, entries: {}, tags: {}, books: [] },
  v2: { users: [], tokens: {}, entries: {}, tags: {}, books: [] },
};
const uid = () => crypto.randomUUID();
const now = () => new Date().toISOString();
const compareCodePoint = (a: string, b: string) => (a < b ? -1 : a > b ? 1 : 0);
const fail = (status: number, detail: string) =>
  HttpResponse.json(
    { detail },
    { status, headers: status === 401 ? { "WWW-Authenticate": "Bearer" } : undefined },
  );
const invalid = (
  field: string | null,
  msg: string,
  location: "body" | "query" = "body",
  type = "value_error",
) =>
  HttpResponse.json(
    { detail: [{ loc: field ? [location, field] : [location], msg, type }] },
    { status: 422 },
  );
const rejectUnknownQuery = (url: URL, allowed: string[] = []) => {
  const unsupported = [...url.searchParams.keys()].find((key) => !allowed.includes(key));
  return unsupported !== undefined
    ? invalid(unsupported, "不支持的查询参数", "query", "extra_forbidden")
    : undefined;
};
const validText = (v: unknown, max: number): v is string =>
  typeof v === "string" && [...v.trim()].length > 0 && [...v.trim()].length <= max;
const validStatus = (value: unknown): value is Status =>
  value === "want" || value === "reading" || value === "finished";
const validDate = (value: unknown) =>
  value === null ||
  (typeof value === "string" &&
    /^\d{4}-\d{2}-\d{2}$/.test(value) &&
    !Number.isNaN(Date.parse(`${value}T00:00:00Z`)) &&
    new Date(`${value}T00:00:00Z`).toISOString().slice(0, 10) === value);
const badKeys = (body: Record<string, unknown>, allowed: string[]) =>
  Object.keys(body).some((key) => !allowed.includes(key));
const getBody = async (request: Request): Promise<Record<string, unknown>> => {
  try {
    const body: unknown = await request.json();
    return body && typeof body === "object" && !Array.isArray(body)
      ? (body as Record<string, unknown>)
      : { invalid: true };
  } catch {
    return { invalid: true };
  }
};
const publicUser = (u: MockUser) => ({ id: u.id, username: u.username });
const getStore = (version: string) =>
  version === "v1" || version === "v2" ? stores[version] : undefined;
const extractBearerToken = (request: Request) => {
  const header = request.headers.get("Authorization") ?? "";
  const match = header.match(/^bearer\s+(.+)$/i);
  return match ? match[1].trim() : "";
};
const getUser = (store: Store, request: Request) => {
  const token = extractBearerToken(request);
  return store.users.find(
    (user) =>
      user.id === store.tokens[token]?.userId && (store.tokens[token]?.expiresAt ?? 0) > Date.now(),
  );
};
const tagsFor = (store: Store, user: MockUser, entry: EntryV2) => ({
  ...entry,
  tags: entry.tags
    .map((tag) => store.tags[user.id].find((t) => t.tag_id === tag.tag_id))
    .filter((tag): tag is Tag => !!tag)
    .sort(
      (a, b) =>
        compareCodePoint(a.created_at, b.created_at) || compareCodePoint(a.tag_id, b.tag_id),
    ),
});
const sortedTags = (tags: Tag[]) =>
  [...tags].sort(
    (a, b) => compareCodePoint(a.created_at, b.created_at) || compareCodePoint(a.tag_id, b.tag_id),
  );

// State lives only in this browser page; the worker intercepts only the explicit mock path.
export const handlers = [
  http.all("/__mock/:version/*", async ({ request, params }) => {
    const version = String(params.version);
    const store = getStore(version);
    if (!store) return fail(404, "版本不存在");
    const path = new URL(request.url).pathname.replace(`/__mock/${version}`, "");
    const method = request.method;
    const url = new URL(request.url);
    if (path === "/health" && method === "GET") {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      return HttpResponse.json({ status: "ok", version });
    }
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
      )
        return invalid("username", "用户名或密码格式不正确");
      const username = body.username.trim();
      const existing = store.users.find((u) => u.username === username);
      if (path.endsWith("register")) {
        if (existing) return fail(409, "用户名已存在");
        const user = { id: uid(), username, password: body.password };
        store.users.push(user);
        store.entries[user.id] = [];
        store.tags[user.id] = [];
        return HttpResponse.json(publicUser(user), { status: 201 });
      }
      if (!existing || existing.password !== body.password) return fail(401, "用户名或密码错误");
      const token = uid();
      store.tokens[token] = { userId: existing.id, expiresAt: Date.now() + 1800_000 };
      return HttpResponse.json({ access_token: token, token_type: "bearer", expires_in: 1800 });
    }
    const user = getUser(store, request);
    if (!user) return fail(401, "登录已失效，请重新登录或注册");
    if (path === "/users/me" && method === "GET") {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      return HttpResponse.json(publicUser(user));
    }
    const entries = store.entries[user.id];
    const tags = store.tags[user.id];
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
      const offsetRaw = url.searchParams.get("offset"),
        limitRaw = url.searchParams.get("limit");
      const offset = Number(offsetRaw ?? 0),
        limit = Number(limitRaw ?? 20);
      const q = url.searchParams.get("q"),
        status = url.searchParams.get("status"),
        tagId = url.searchParams.get("tag_id"),
        sort = url.searchParams.get("sort") ?? "created_at_desc";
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
      )
        return invalid("title", "书名、作者或阅读状态不正确");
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
      const title = body.title.trim(),
        author = body.author.trim();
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
    const match = path.match(/^\/entries\/([^/]+)(?:\/tags\/([^/]+))?$/);
    if (match) {
      const badQuery = rejectUnknownQuery(url);
      if (badQuery) return badQuery;
      const index = entries.findIndex((e) => e.entry_id === match[1]);
      if (index < 0) return fail(404, "书架记录不存在");
      const entry = entries[index];
      if (match[2]) {
        if (version !== "v2") return fail(404, "接口不存在");
        const rawBody = await request.text();
        if (rawBody.trim() !== "")
          return invalid(null, "该接口不接受请求体", "body", "extra_forbidden");
        const tag = tags.find((t) => t.tag_id === match[2]);
        if (!tag) return fail(404, "标签不存在");
        const v2 = entry as EntryV2,
          position = v2.tags.findIndex((t) => t.tag_id === tag.tag_id);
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
        return new HttpResponse(null, { status: 204 });
      }
      if (method === "PATCH") {
        const body = await getBody(request),
          allowed =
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
          const title = typeof body.title === "string" ? body.title.trim() : entry.book.title,
            author = typeof body.author === "string" ? body.author.trim() : entry.book.author;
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
        const started = "started_at" in body ? (body.started_at as string | null) : v2.started_at,
          finished = "finished_at" in body ? (body.finished_at as string | null) : v2.finished_at;
        if (started && finished && started > finished)
          return invalid(null, "开始日期不能晚于结束日期");
        const changed = Object.entries(body).some(
          ([key, value]) => v2[key as keyof EntryV2] !== value,
        );
        const updated = { ...v2, ...body, updated_at: changed ? now() : v2.updated_at } as EntryV2;
        entries[index] = updated;
        return HttpResponse.json(tagsFor(store, user, updated));
      }
    }
    return fail(404, "接口不存在");
  }),
];
