import { useEffect, useMemo, useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Controller, useForm } from "react-hook-form";
import { useSearchParams } from "react-router-dom";
import { z } from "zod";
import {
  AlertTriangleIcon,
  ArrowLeftIcon,
  BookMarkedIcon,
  ChevronLeftIcon,
  ChevronRightIcon,
  NotebookPenIcon,
  PencilIcon,
  PlusIcon,
  SearchIcon,
  Trash2Icon,
  XIcon,
} from "lucide-react";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Field, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
} from "@/components/ui/input-group";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toast";
import { cn } from "@/lib/utils";
import { createClient } from "@/shared/api/client";
import { errorMessage, scopeKey } from "@/shared/api/http";
import type {
  EntryV2,
  NoteCreate,
  NoteFilters,
  NoteUpdate,
  ReadingNote,
  SortOrder,
} from "@/shared/api/types";
import { useCurrentScope, useCurrentToken, useSessionStore } from "@/shared/stores/session";

const PAGE_SIZE = 12;

const SORT_ITEMS: { label: string; value: SortOrder }[] = [
  { label: "最近创建", value: "created_at_desc" },
  { label: "最早创建", value: "created_at_asc" },
];

const noteSchema = z.object({
  title: z
    .string()
    .refine((v) => [...v.trim()].length >= 1, "请输入笔记标题")
    .refine((v) => [...v.trim()].length <= 200, "标题最多 200 个字符"),
  content: z.string().refine((v) => [...v.trim()].length >= 1, "请输入笔记正文"),
  entry_id: z.string().nullable(),
});

type NoteFormValues = z.infer<typeof noteSchema>;

export function NotesPage({ userId }: { userId: string }) {
  const scope = useCurrentScope();
  const token = useCurrentToken();
  const epoch = useSessionStore((s) => s.epoch);
  const isCurrent = useSessionStore((s) => s.isCurrent);
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();

  const initialEntryId = searchParams.get("entry_id");
  const [entryFilter, setEntryFilter] = useState<string | null>(initialEntryId);
  const [searchInput, setSearchInput] = useState("");
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<SortOrder>("created_at_desc");
  const [page, setPage] = useState(1);

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [editorMode, setEditorMode] = useState<"read" | "create" | "edit">("read");
  const [mobileDetailOpen, setMobileDetailOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const key = scopeKey(scope);
  const dataKey = useMemo(() => ["data", key, token, userId] as const, [key, token, userId]);
  const client = useMemo(() => createClient(scope, token), [scope, token]);

  const filters: NoteFilters = {
    ...(q ? { q } : {}),
    ...(entryFilter ? { entry_id: entryFilter } : {}),
    sort,
    offset: (page - 1) * PAGE_SIZE,
    limit: PAGE_SIZE,
  };

  const notesQuery = useQuery({
    queryKey: [...dataKey, "notes", filters],
    queryFn: ({ signal }) => client.notes(filters, signal),
  });

  const entriesQuery = useQuery({
    queryKey: [...dataKey, "entries", { limit: 100, offset: 0, sort: "created_at_desc" }],
    queryFn: ({ signal }) =>
      client.entries({ limit: 100, offset: 0, sort: "created_at_desc" }, signal),
  });

  const entriesList: EntryV2[] =
    entriesQuery.data && !Array.isArray(entriesQuery.data) ? entriesQuery.data.items : [];

  const entryMap = useMemo(
    () => new Map(entriesList.map((entry) => [entry.entry_id, entry])),
    [entriesList],
  );

  const entryFilterItems = useMemo<{ label: string; value: string | null }[]>(
    () => [
      { label: "全部关联书籍", value: null },
      ...entriesList.map((entry) => ({ label: entry.book.title, value: entry.entry_id })),
    ],
    [entriesList],
  );

  const entryBindItems = useMemo<{ label: string; value: string | null }[]>(
    () => [
      { label: "不关联书架记录", value: null },
      ...entriesList.map((entry) => ({
        label: `${entry.book.title} — ${entry.book.author}`,
        value: entry.entry_id,
      })),
    ],
    [entriesList],
  );

  const items = notesQuery.data?.items ?? [];
  const total = notesQuery.data?.total ?? 0;
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const hasFilter = Boolean(q || entryFilter);

  const activeNote: ReadingNote | undefined =
    items.find((n) => n.note_id === selectedId) ?? items[0];

  const {
    register,
    control,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<NoteFormValues>({
    resolver: zodResolver(noteSchema),
    defaultValues: { title: "", content: "", entry_id: null },
  });

  useEffect(() => {
    if (editorMode === "create") {
      reset({ title: "", content: "", entry_id: entryFilter ?? null });
    } else if (editorMode === "edit" && activeNote) {
      reset({
        title: activeNote.title,
        content: activeNote.content,
        entry_id: activeNote.entry_id,
      });
    }
  }, [activeNote, editorMode, entryFilter, reset]);

  const refresh = () => queryClient.invalidateQueries({ queryKey: [...dataKey, "notes"] });

  async function onSubmit(values: NoteFormValues) {
    setBusy(true);
    try {
      const title = values.title.trim();
      const content = values.content.trim();
      const entry_id = values.entry_id ?? null;

      if (editorMode === "create") {
        const created = await client.createNote({ title, content, entry_id } as NoteCreate);
        await refresh();
        if (isCurrent(epoch)) {
          toast.add({ title: "笔记已保存", type: "success" });
          setSelectedId(created.note_id);
          setEditorMode("read");
          setPage(1);
        }
      } else if (editorMode === "edit" && activeNote) {
        const changed: NoteUpdate = {};
        if (title !== activeNote.title) changed.title = title;
        if (content !== activeNote.content) changed.content = content;
        if (entry_id !== activeNote.entry_id) changed.entry_id = entry_id;
        await client.updateNote(activeNote.note_id, changed);
        await refresh();
        if (isCurrent(epoch)) {
          toast.add({ title: "笔记已更新", type: "success" });
          setEditorMode("read");
        }
      }
    } catch (error) {
      if (isCurrent(epoch)) toast.add({ title: errorMessage(error), type: "error" });
    } finally {
      if (isCurrent(epoch)) setBusy(false);
    }
  }

  async function handleDelete(noteId: string) {
    setBusy(true);
    try {
      await client.deleteNote(noteId);
      await refresh();
      if (isCurrent(epoch)) {
        toast.add({ title: "笔记已删除", type: "success" });
        setSelectedId(null);
        setEditorMode("read");
        setMobileDetailOpen(false);
        if (page > 1 && items.length === 1) setPage(page - 1);
      }
    } catch (error) {
      if (isCurrent(epoch)) toast.add({ title: errorMessage(error), type: "error" });
    } finally {
      if (isCurrent(epoch)) setBusy(false);
    }
  }

  function updateEntryFilter(next: string | null) {
    setEntryFilter(next);
    setPage(1);
    if (next) setSearchParams({ entry_id: next });
    else setSearchParams({});
  }

  function clearFilters() {
    setSearchInput("");
    setQ("");
    updateEntryFilter(null);
  }

  function startCreate() {
    setEditorMode("create");
    setMobileDetailOpen(true);
  }

  const linkedBook = activeNote?.entry_id ? entryMap.get(activeNote.entry_id) : undefined;

  return (
    <div className="flex w-full flex-1 flex-col gap-5">
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-border pb-4">
        <div className="flex flex-col gap-1">
          <p className="text-xs text-muted-foreground">双栏手稿台 · 长篇书摘与思考</p>
          <div className="flex items-baseline gap-3">
            <h1 className="font-serif text-3xl font-semibold tracking-tight text-foreground">
              读书笔记
            </h1>
            <span className="font-mono text-xs text-muted-foreground tabular-nums">
              {notesQuery.isPending || notesQuery.isError ? "读取中" : `共 ${total} 篇`}
            </span>
          </div>
        </div>

        <Button size="sm" onClick={startCreate}>
          <PlusIcon data-icon="inline-start" />
          新建笔记
        </Button>
      </header>

      <div className="grid min-h-[560px] flex-1 grid-cols-1 overflow-hidden rounded-xl border border-border bg-card lg:grid-cols-[340px_1fr] xl:grid-cols-[380px_1fr]">
        {/* 左栏：手稿索引目录 */}
        <section
          aria-label="笔记索引目录"
          className={cn(
            "flex flex-col border-border bg-sidebar/35 lg:border-r",
            mobileDetailOpen ? "hidden lg:flex" : "flex",
          )}
        >
          <div className="flex flex-col gap-2 border-b border-border p-3">
            <InputGroup className="h-8 bg-card">
              <InputGroupAddon align="inline-start">
                <SearchIcon />
              </InputGroupAddon>
              <InputGroupInput
                aria-label="搜索笔记标题或正文"
                value={searchInput}
                maxLength={100}
                placeholder="字面搜索标题或正文"
                className="text-xs"
                onChange={(event) => {
                  const value = event.target.value;
                  setSearchInput(value);
                  if (!value.trim()) {
                    setQ("");
                    setPage(1);
                  }
                }}
                onKeyDown={(event) => {
                  if (event.key === "Enter") {
                    setQ(searchInput.trim());
                    setPage(1);
                  }
                }}
              />
              {searchInput && (
                <InputGroupAddon align="inline-end">
                  <InputGroupButton
                    size="icon-xs"
                    aria-label="清空笔记搜索"
                    onClick={() => {
                      setSearchInput("");
                      setQ("");
                      setPage(1);
                    }}
                  >
                    <XIcon />
                  </InputGroupButton>
                </InputGroupAddon>
              )}
            </InputGroup>

            <div className="grid grid-cols-2 gap-2">
              <Select
                items={entryFilterItems}
                value={entryFilter}
                onValueChange={(value) => updateEntryFilter(value ?? null)}
              >
                <SelectTrigger
                  aria-label="按书架记录筛选"
                  size="sm"
                  className="w-full bg-card text-xs"
                >
                  <SelectValue />
                </SelectTrigger>
                <SelectContent alignItemWithTrigger={false}>
                  <SelectGroup>
                    {entryFilterItems.map((item) => (
                      <SelectItem key={item.value ?? "all"} value={item.value}>
                        {item.label}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>

              <Select
                items={SORT_ITEMS}
                value={sort}
                onValueChange={(value) => {
                  if (value) {
                    setSort(value as SortOrder);
                    setPage(1);
                  }
                }}
              >
                <SelectTrigger aria-label="笔记排序" size="sm" className="w-full bg-card text-xs">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent alignItemWithTrigger={false}>
                  <SelectGroup>
                    {SORT_ITEMS.map((item) => (
                      <SelectItem key={item.value} value={item.value}>
                        {item.label}
                      </SelectItem>
                    ))}
                  </SelectGroup>
                </SelectContent>
              </Select>
            </div>
          </div>

          <ScrollArea className="flex-1">
            {notesQuery.isPending ? (
              <div className="flex flex-col gap-3 p-3">
                {Array.from({ length: 4 }).map((_, idx) => (
                  <div key={idx} className="flex flex-col gap-1.5">
                    <Skeleton className="h-4 w-3/4" />
                    <Skeleton className="h-3 w-full" />
                  </div>
                ))}
              </div>
            ) : notesQuery.isError ? (
              <div className="flex flex-col items-center gap-3 p-6 text-center text-xs text-muted-foreground">
                <AlertTriangleIcon className="size-5 text-destructive" />
                <p>{errorMessage(notesQuery.error)}</p>
                <Button variant="outline" size="xs" onClick={() => void notesQuery.refetch()}>
                  重试
                </Button>
              </div>
            ) : items.length ? (
              <ul className="divide-y divide-border/70">
                {items.map((note) => {
                  const isActive = editorMode !== "create" && activeNote?.note_id === note.note_id;
                  const noteBook = note.entry_id ? entryMap.get(note.entry_id) : undefined;
                  return (
                    <li key={note.note_id}>
                      <Button
                        type="button"
                        variant="ghost"
                        onClick={() => {
                          setSelectedId(note.note_id);
                          setEditorMode("read");
                          setMobileDetailOpen(true);
                        }}
                        className={cn(
                          "relative flex h-auto w-full flex-col items-stretch gap-1.5 rounded-none px-4 py-3.5 text-left font-normal whitespace-normal",
                          isActive ? "bg-pine-soft/75 hover:bg-pine-soft/85" : "hover:bg-muted/50",
                        )}
                      >
                        {isActive && (
                          <span
                            aria-hidden="true"
                            className="absolute inset-y-2 left-0 w-0.5 rounded-r-full bg-primary"
                          />
                        )}
                        <span className="line-clamp-1 font-serif text-sm font-semibold text-foreground">
                          {note.title}
                        </span>
                        <span className="line-clamp-2 text-xs leading-relaxed text-muted-foreground">
                          {note.content}
                        </span>
                        <div className="flex items-center justify-between gap-2 pt-0.5 text-[11px] text-muted-foreground">
                          <span className="truncate">
                            {noteBook ? noteBook.book.title : "独立笔记"}
                          </span>
                          <span className="shrink-0 font-mono tabular-nums">
                            {note.updated_at.slice(0, 10)}
                          </span>
                        </div>
                      </Button>
                    </li>
                  );
                })}
              </ul>
            ) : (
              <div className="flex flex-col items-center gap-3 px-4 py-12 text-center">
                <NotebookPenIcon className="size-5 text-muted-foreground" />
                <p className="text-xs text-muted-foreground">
                  {hasFilter ? "没有匹配的笔记" : "还没有读书笔记"}
                </p>
                {hasFilter && (
                  <Button variant="outline" size="xs" onClick={clearFilters}>
                    清除筛选
                  </Button>
                )}
              </div>
            )}
          </ScrollArea>

          {total > PAGE_SIZE && (
            <div className="flex items-center justify-between border-t border-border px-3 py-2 text-xs text-muted-foreground">
              <span className="font-mono tabular-nums">
                {page} / {totalPages}
              </span>
              <div className="flex items-center gap-1">
                <Button
                  variant="ghost"
                  size="icon-xs"
                  aria-label="上一页"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  <ChevronLeftIcon />
                </Button>
                <Button
                  variant="ghost"
                  size="icon-xs"
                  aria-label="下一页"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                >
                  <ChevronRightIcon />
                </Button>
              </div>
            </div>
          )}
        </section>

        {/* 右栏：纸感手稿阅读与直接写作画布 */}
        <section
          aria-label="手稿阅读与编辑区"
          className={cn(
            "flex min-w-0 flex-col bg-card",
            mobileDetailOpen ? "flex" : "hidden lg:flex",
          )}
        >
          <div className="flex items-center justify-between border-b border-border px-4 py-2.5 lg:hidden">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setMobileDetailOpen(false);
                setEditorMode("read");
              }}
            >
              <ArrowLeftIcon data-icon="inline-start" />
              返回目录
            </Button>
          </div>

          {editorMode === "create" || editorMode === "edit" ? (
            <form
              onSubmit={handleSubmit(onSubmit)}
              className="flex w-full flex-1 flex-col gap-5 px-6 py-7 lg:px-10"
              noValidate
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-medium text-primary">
                  {editorMode === "create" ? "新稿撰写" : "修订手稿"}
                </span>
                <div className="flex items-center gap-2">
                  <Button
                    type="button"
                    variant="ghost"
                    size="sm"
                    onClick={() => setEditorMode("read")}
                  >
                    取消
                  </Button>
                  <Button type="submit" size="sm" disabled={busy}>
                    {busy && <Spinner data-icon="inline-start" />}
                    保存
                  </Button>
                </div>
              </div>

              <FieldGroup>
                <Field data-invalid={Boolean(errors.title) || undefined}>
                  <FieldLabel htmlFor="manuscript-title">标题</FieldLabel>
                  <Input
                    id="manuscript-title"
                    placeholder="为这篇读书笔记拟定标题"
                    className="h-10 font-serif text-lg font-semibold"
                    aria-invalid={Boolean(errors.title) || undefined}
                    {...register("title")}
                  />
                  <FieldError errors={[errors.title]} />
                </Field>

                <Field>
                  <FieldLabel htmlFor="manuscript-entry">关联书架记录</FieldLabel>
                  <Controller
                    control={control}
                    name="entry_id"
                    render={({ field }) => (
                      <Select
                        items={entryBindItems}
                        value={field.value}
                        onValueChange={(value) => field.onChange(value ?? null)}
                      >
                        <SelectTrigger
                          id="manuscript-entry"
                          className="w-full"
                          aria-label="关联书架记录"
                        >
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent alignItemWithTrigger={false}>
                          <SelectGroup>
                            {entryBindItems.map((item) => (
                              <SelectItem key={item.value ?? "none"} value={item.value}>
                                {item.label}
                              </SelectItem>
                            ))}
                          </SelectGroup>
                        </SelectContent>
                      </Select>
                    )}
                  />
                </Field>

                <Field data-invalid={Boolean(errors.content) || undefined}>
                  <FieldLabel htmlFor="manuscript-content">正文与书摘</FieldLabel>
                  <Textarea
                    id="manuscript-content"
                    rows={14}
                    placeholder="写下你的摘录、批注与思考..."
                    className="min-h-[300px] leading-7"
                    aria-invalid={Boolean(errors.content) || undefined}
                    {...register("content")}
                  />
                  <FieldError errors={[errors.content]} />
                </Field>
              </FieldGroup>
            </form>
          ) : activeNote ? (
            <article className="flex w-full flex-1 flex-col gap-6 px-6 py-8 lg:px-10">
              <div className="flex flex-col gap-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    {linkedBook ? (
                      <Badge variant="outline" className="gap-1 bg-pine-soft/75 text-primary">
                        <BookMarkedIcon className="size-3" />
                        <span>{linkedBook.book.title}</span>
                      </Badge>
                    ) : (
                      <Badge variant="secondary" className="font-normal">
                        独立手稿
                      </Badge>
                    )}
                    <span className="font-mono text-xs text-muted-foreground tabular-nums">
                      更新于 {new Date(activeNote.updated_at).toLocaleString("zh-CN")}
                    </span>
                  </div>

                  <div className="flex items-center gap-1">
                    <Button variant="ghost" size="sm" onClick={() => setEditorMode("edit")}>
                      <PencilIcon data-icon="inline-start" />
                      编辑
                    </Button>

                    <AlertDialog>
                      <AlertDialogTrigger
                        render={
                          <Button
                            variant="ghost"
                            size="sm"
                            className="text-destructive hover:text-destructive"
                          />
                        }
                      >
                        <Trash2Icon data-icon="inline-start" />
                        删除
                      </AlertDialogTrigger>
                      <AlertDialogContent>
                        <AlertDialogHeader>
                          <AlertDialogTitle>删除这篇读书笔记？</AlertDialogTitle>
                          <AlertDialogDescription>
                            删除后正文无法恢复，关联的书架记录不会受影响。
                          </AlertDialogDescription>
                        </AlertDialogHeader>
                        <AlertDialogFooter>
                          <AlertDialogCancel>取消</AlertDialogCancel>
                          <AlertDialogAction
                            variant="destructive"
                            onClick={() => void handleDelete(activeNote.note_id)}
                          >
                            删除
                          </AlertDialogAction>
                        </AlertDialogFooter>
                      </AlertDialogContent>
                    </AlertDialog>
                  </div>
                </div>

                <h2 className="font-serif text-2xl leading-snug font-semibold text-foreground sm:text-3xl">
                  {activeNote.title}
                </h2>
              </div>

              <Separator />

              <div className="whitespace-pre-wrap text-[15px] leading-8 text-foreground/90">
                {activeNote.content}
              </div>
            </article>
          ) : (
            <Empty className="my-auto py-16">
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <NotebookPenIcon />
                </EmptyMedia>
                <EmptyTitle>书案正空</EmptyTitle>
                <EmptyDescription>
                  点击「新建笔记」直接在这里落笔写下书摘与批注，后续 Stage 3 也将作为 RAG 检索语料。
                </EmptyDescription>
              </EmptyHeader>
              <EmptyContent>
                <Button onClick={startCreate}>
                  <PlusIcon data-icon="inline-start" />
                  写第一篇笔记
                </Button>
              </EmptyContent>
            </Empty>
          )}
        </section>
      </div>
    </div>
  );
}
