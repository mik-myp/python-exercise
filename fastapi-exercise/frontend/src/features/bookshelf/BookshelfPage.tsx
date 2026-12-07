import { useMemo, useState } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router-dom";
import {
  AlertTriangleIcon,
  BookOpenIcon,
  LayoutGridIcon,
  ListIcon,
  PlusIcon,
  SearchIcon,
  StarIcon,
  TagsIcon,
  XIcon,
} from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";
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
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
} from "@/components/ui/input-group";
import {
  Pagination,
  PaginationContent,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { toast } from "@/components/ui/toast";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { cn } from "@/lib/utils";
import { createClient } from "@/shared/api/client";
import { errorMessage, scopeKey } from "@/shared/api/http";
import {
  isV2,
  statusLabels,
  type Entry,
  type EntryCreate,
  type EntryFilters,
  type EntryUpdate,
  type SortOrder,
  type Status,
} from "@/shared/api/types";
import { ReadingStatusBadge } from "@/shared/components/StatusBadge";
import { useCurrentScope, useCurrentToken, useSessionStore } from "@/shared/stores/session";
import { EntryDetailSheet } from "./EntryDetailSheet";
import { EntryFormDialog } from "./EntryFormDialog";
import { TagManagerDialog } from "./TagManagerDialog";

const PAGE_SIZE = 8;

const STATUS_FILTER_ITEMS: { label: string; value: Status | null }[] = [
  { label: "全部状态", value: null },
  ...Object.entries(statusLabels).map(([value, label]) => ({
    label,
    value: value as Status,
  })),
];

const SORT_ITEMS: { label: string; value: SortOrder }[] = [
  { label: "最近添加", value: "created_at_desc" },
  { label: "最早添加", value: "created_at_asc" },
];

const SPINE_COLOR: Record<Status, string> = {
  want: "bg-muted-foreground/35",
  reading: "bg-primary",
  finished: "bg-brass",
};

type ViewMode = "catalog" | "grid";

export function BookshelfPage({ username, userId }: { username: string; userId: string }) {
  const scope = useCurrentScope();
  const token = useCurrentToken();
  const epoch = useSessionStore((s) => s.epoch);
  const isCurrent = useSessionStore((s) => s.isCurrent);
  const navigate = useNavigate();
  const { entryId } = useParams();
  const queryClient = useQueryClient();

  const [viewMode, setViewMode] = useState<ViewMode>("catalog");
  const [searchInput, setSearchInput] = useState("");
  const [q, setQ] = useState("");
  const [status, setStatus] = useState<Status | null>(null);
  const [tagId, setTagId] = useState<string | null>(null);
  const [sort, setSort] = useState<SortOrder>("created_at_desc");
  const [page, setPage] = useState(1);

  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<Entry>();
  const [tagOpen, setTagOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const key = scopeKey(scope);
  const dataKey = useMemo(() => ["data", key, token, userId] as const, [key, token, userId]);
  const client = useMemo(() => createClient(scope, token), [scope, token]);

  const filters: EntryFilters = {
    ...(q ? { q } : {}),
    ...(status ? { status } : {}),
    ...(tagId ? { tag_id: tagId } : {}),
    sort,
    offset: (page - 1) * PAGE_SIZE,
    limit: PAGE_SIZE,
  };

  const entries = useQuery({
    queryKey: [...dataKey, "entries", scope.version === "v2" ? filters : "all"],
    queryFn: ({ signal }) => client.entries(filters, signal),
  });

  const tags = useQuery({
    queryKey: [...dataKey, "tags"],
    queryFn: ({ signal }) => client.tags(signal),
    enabled: scope.version === "v2",
  });

  const detail = useQuery({
    queryKey: [...dataKey, "entry", entryId],
    queryFn: ({ signal }) => client.entry(entryId!, signal),
    enabled: Boolean(entryId),
  });

  const list = entries.data
    ? Array.isArray(entries.data)
      ? entries.data.filter(
          (entry) =>
            (!q || entry.book.title.includes(q) || entry.book.author.includes(q)) &&
            (!status || entry.status === status),
        )
      : entries.data.items
    : [];

  const total = entries.data ? (Array.isArray(entries.data) ? list.length : entries.data.total) : 0;

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
  const hasFilter = Boolean(q || status || tagId);

  const tagFilterItems = useMemo<{ label: string; value: string | null }[]>(
    () => [
      { label: "全部标签", value: null },
      ...(tags.data ?? []).map((t) => ({ label: t.name, value: t.tag_id })),
    ],
    [tags.data],
  );

  const refresh = () => queryClient.invalidateQueries({ queryKey: dataKey });

  async function runAction(fn: () => Promise<unknown>, successTitle: string): Promise<boolean> {
    setBusy(true);
    try {
      await fn();
      await refresh();
      if (isCurrent(epoch)) toast.add({ title: successTitle, type: "success" });
      return true;
    } catch (error) {
      if (isCurrent(epoch)) toast.add({ title: errorMessage(error), type: "error" });
      return false;
    } finally {
      if (isCurrent(epoch)) setBusy(false);
    }
  }

  async function handleSave(values: EntryCreate | EntryUpdate) {
    const ok = await runAction(
      () =>
        editing
          ? client.updateEntry(editing.entry_id, values)
          : client.createEntry(values as EntryCreate),
      editing ? "阅读记录已保存" : "已添加到书架",
    );
    if (ok && isCurrent(epoch)) {
      setFormOpen(false);
      setEditing(undefined);
      if (!editing) setPage(1);
    }
  }

  async function handleDelete(entry: Entry) {
    const ok = await runAction(() => client.deleteEntry(entry.entry_id), "已从书架删除");
    if (ok && isCurrent(epoch)) {
      navigate("/");
      if (page > 1 && list.length === 1) setPage(page - 1);
    }
  }

  function clearFilters() {
    setSearchInput("");
    setQ("");
    setStatus(null);
    setTagId(null);
    setPage(1);
  }

  return (
    <div className="flex w-full flex-col gap-6">
      {/* 书斋藏书页头：衬线主标题 + 行内数字简报 */}
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-border pb-5">
        <div className="flex flex-col gap-1.5">
          <p className="text-xs text-muted-foreground">你好，{username}</p>
          <div className="flex flex-wrap items-baseline gap-3">
            <h1 className="font-serif text-3xl font-semibold tracking-tight text-foreground">
              我的书架
            </h1>
            <span className="font-mono text-xs text-muted-foreground tabular-nums">
              {entries.isPending || entries.isError
                ? "读取中"
                : hasFilter
                  ? `符合条件 ${total} 本`
                  : `共 ${total} 本`}
            </span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {scope.version === "v2" && (
            <Button variant="outline" size="sm" onClick={() => setTagOpen(true)}>
              <TagsIcon data-icon="inline-start" />
              管理标签
            </Button>
          )}
          <Button
            size="sm"
            onClick={() => {
              setEditing(undefined);
              setFormOpen(true);
            }}
          >
            <PlusIcon data-icon="inline-start" />
            添加书籍
          </Button>
        </div>
      </header>

      {scope.version === "v2" && tags.isError && (
        <Alert>
          <AlertTriangleIcon />
          <AlertDescription className="flex flex-wrap items-center justify-between gap-2">
            <span>标签加载失败：{errorMessage(tags.error)}</span>
            <Button variant="outline" size="xs" onClick={() => void tags.refetch()}>
              重试
            </Button>
          </AlertDescription>
        </Alert>
      )}

      {/* 扁平细线筛选栏 */}
      <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
        <InputGroup className="h-9 flex-1 bg-card">
          <InputGroupAddon align="inline-start">
            <SearchIcon />
          </InputGroupAddon>
          <InputGroupInput
            aria-label="搜索书名或作者"
            value={searchInput}
            maxLength={100}
            placeholder="搜索书名或作者"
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
                aria-label="清空搜索"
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
          <InputGroupAddon align="inline-end">
            <InputGroupButton
              variant="secondary"
              onClick={() => {
                setQ(searchInput.trim());
                setPage(1);
              }}
            >
              搜索
            </InputGroupButton>
          </InputGroupAddon>
        </InputGroup>

        <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap sm:items-center">
          <Select
            items={STATUS_FILTER_ITEMS}
            value={status}
            onValueChange={(value) => {
              setStatus((value as Status | null) ?? null);
              setPage(1);
            }}
          >
            <SelectTrigger aria-label="阅读状态筛选" className="h-9 w-full bg-card sm:w-32">
              <SelectValue />
            </SelectTrigger>
            <SelectContent alignItemWithTrigger={false}>
              <SelectGroup>
                {STATUS_FILTER_ITEMS.map((item) => (
                  <SelectItem key={item.value ?? "all"} value={item.value}>
                    {item.label}
                  </SelectItem>
                ))}
              </SelectGroup>
            </SelectContent>
          </Select>

          {scope.version === "v2" && (
            <>
              <Select
                items={tagFilterItems}
                value={tagId}
                onValueChange={(value) => {
                  setTagId(value ?? null);
                  setPage(1);
                }}
              >
                <SelectTrigger aria-label="标签筛选" className="h-9 w-full bg-card sm:w-36">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent alignItemWithTrigger={false}>
                  <SelectGroup>
                    {tagFilterItems.map((item) => (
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
                <SelectTrigger aria-label="排序方式" className="h-9 w-full bg-card sm:w-32">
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
            </>
          )}

          <ToggleGroup
            aria-label="切换书架视图"
            variant="outline"
            size="sm"
            spacing={0}
            className="hidden bg-card sm:flex"
            value={[viewMode]}
            onValueChange={(next) => {
              const chosen = next[0] as ViewMode | undefined;
              if (chosen) setViewMode(chosen);
            }}
          >
            <ToggleGroupItem value="catalog" aria-label="书脊目录视图" className="h-9 px-2.5">
              <ListIcon className="size-4" />
            </ToggleGroupItem>
            <ToggleGroupItem value="grid" aria-label="书封格栅视图" className="h-9 px-2.5">
              <LayoutGridIcon className="size-4" />
            </ToggleGroupItem>
          </ToggleGroup>
        </div>
      </div>

      {/* 书架主体：默认书脊目录列表 / 可选书封格栅 */}
      {entries.isPending ? (
        <div className="divide-y divide-border overflow-hidden rounded-xl border border-border bg-card">
          {Array.from({ length: 5 }).map((_, index) => (
            <div key={index} className="flex items-center gap-4 px-5 py-4">
              <Skeleton className="h-10 w-1 rounded-full" />
              <div className="flex flex-1 flex-col gap-2">
                <Skeleton className="h-5 w-1/3" />
                <Skeleton className="h-3.5 w-1/5" />
              </div>
              <Skeleton className="h-6 w-14" />
            </div>
          ))}
        </div>
      ) : entries.isError ? (
        <Empty className="border border-border bg-card py-14">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <AlertTriangleIcon />
            </EmptyMedia>
            <EmptyTitle>书架加载失败</EmptyTitle>
            <EmptyDescription>{errorMessage(entries.error)}</EmptyDescription>
          </EmptyHeader>
          <EmptyContent>
            <Button variant="outline" onClick={() => void entries.refetch()}>
              重试
            </Button>
          </EmptyContent>
        </Empty>
      ) : list.length ? (
        viewMode === "catalog" ? (
          <div className="divide-y divide-border overflow-hidden rounded-xl border border-border bg-card">
            {list.map((entry) => {
              const v2 = isV2(entry) ? entry : null;
              const dateRange = v2
                ? v2.started_at && v2.finished_at
                  ? `${v2.started_at} → ${v2.finished_at}`
                  : v2.finished_at
                    ? `完读 ${v2.finished_at}`
                    : v2.started_at
                      ? `始读 ${v2.started_at}`
                      : null
                : null;

              return (
                <article
                  key={entry.entry_id}
                  data-book-card={entry.entry_id}
                  className="group relative flex items-center justify-between gap-4 px-4 py-4 transition-colors hover:bg-muted/35 sm:gap-6 sm:px-5"
                >
                  {/* 左侧书脊色条 */}
                  <span
                    aria-hidden="true"
                    className={cn(
                      "absolute inset-y-3 left-0 w-1 rounded-r-full",
                      SPINE_COLOR[entry.status],
                    )}
                  />

                  <div className="flex min-w-0 flex-1 flex-col gap-1.5 pl-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <Button
                        type="button"
                        variant="link"
                        onClick={() => navigate(`/entries/${entry.entry_id}`)}
                        aria-label={`查看${entry.book.title}详情`}
                        className="h-auto max-w-full justify-start truncate p-0 text-left font-serif text-lg font-semibold text-foreground no-underline hover:text-primary hover:no-underline"
                        title={entry.book.title}
                      >
                        {entry.book.title}
                      </Button>
                      <ReadingStatusBadge status={entry.status} />
                    </div>

                    <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
                      <span className="truncate">{entry.book.author}</span>
                      {v2 && (
                        <>
                          <span className="text-border" aria-hidden="true">
                            |
                          </span>
                          <span className="inline-flex items-center gap-1 font-mono tabular-nums">
                            {v2.rating ? (
                              <>
                                <StarIcon
                                  className="size-3 fill-brass text-brass"
                                  aria-hidden="true"
                                />
                                <span className="text-foreground">{v2.rating} / 5</span>
                              </>
                            ) : (
                              <span className="font-sans">未评分</span>
                            )}
                          </span>
                        </>
                      )}
                      {dateRange && (
                        <>
                          <span className="hidden text-border sm:inline" aria-hidden="true">
                            |
                          </span>
                          <span className="hidden font-mono tabular-nums sm:inline">
                            {dateRange}
                          </span>
                        </>
                      )}
                    </div>

                    {v2 && v2.tags.length > 0 && (
                      <div className="flex flex-wrap items-center gap-1.5 pt-0.5 sm:hidden">
                        {v2.tags.slice(0, 3).map((tag) => (
                          <Badge
                            key={tag.tag_id}
                            variant="secondary"
                            className="text-xs font-normal"
                          >
                            {tag.name}
                          </Badge>
                        ))}
                        {v2.tags.length > 3 && (
                          <span className="font-mono text-xs text-muted-foreground tabular-nums">
                            +{v2.tags.length - 3}
                          </span>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    {v2 && v2.tags.length > 0 && (
                      <div className="hidden flex-wrap items-center gap-1.5 sm:flex">
                        {v2.tags.slice(0, 3).map((tag) => (
                          <Badge
                            key={tag.tag_id}
                            variant="secondary"
                            className="text-xs font-normal"
                          >
                            {tag.name}
                          </Badge>
                        ))}
                        {v2.tags.length > 3 && (
                          <span className="font-mono text-xs text-muted-foreground tabular-nums">
                            +{v2.tags.length - 3}
                          </span>
                        )}
                      </div>
                    )}

                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-muted-foreground group-hover:text-primary"
                      onClick={() => navigate(`/entries/${entry.entry_id}`)}
                    >
                      档案
                    </Button>
                  </div>
                </article>
              );
            })}
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {list.map((entry) => {
              const v2 = isV2(entry) ? entry : null;
              return (
                <article
                  key={entry.entry_id}
                  data-book-card={entry.entry_id}
                  className="group relative flex flex-col justify-between gap-4 overflow-hidden rounded-xl border border-border bg-card p-5 transition-colors hover:border-primary/40"
                >
                  <span
                    aria-hidden="true"
                    className={cn("absolute inset-x-0 top-0 h-1", SPINE_COLOR[entry.status])}
                  />
                  <div className="flex flex-col gap-2 pt-1">
                    <div className="flex items-start justify-between gap-2">
                      <Button
                        type="button"
                        variant="link"
                        onClick={() => navigate(`/entries/${entry.entry_id}`)}
                        aria-label={`查看${entry.book.title}详情`}
                        className="h-auto line-clamp-2 justify-start p-0 text-left font-serif text-lg leading-snug font-semibold whitespace-normal text-foreground no-underline hover:text-primary hover:no-underline"
                      >
                        {entry.book.title}
                      </Button>
                      <ReadingStatusBadge status={entry.status} className="shrink-0" />
                    </div>
                    <p className="truncate text-sm text-muted-foreground">{entry.book.author}</p>
                  </div>

                  {v2 && (
                    <div className="flex flex-col gap-2 border-t border-border/70 pt-3">
                      <div className="flex items-center justify-between text-xs text-muted-foreground">
                        <span className="inline-flex items-center gap-1 font-mono tabular-nums">
                          {v2.rating ? (
                            <>
                              <StarIcon className="size-3 fill-brass text-brass" />
                              <span className="text-foreground">{v2.rating} / 5</span>
                            </>
                          ) : (
                            <span className="font-sans">未评分</span>
                          )}
                        </span>
                        {v2.finished_at && (
                          <span className="font-mono tabular-nums">{v2.finished_at}</span>
                        )}
                      </div>
                      {v2.tags.length > 0 && (
                        <div className="flex flex-wrap gap-1">
                          {v2.tags.slice(0, 3).map((tag) => (
                            <Badge
                              key={tag.tag_id}
                              variant="secondary"
                              className="text-xs font-normal"
                            >
                              {tag.name}
                            </Badge>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )
      ) : (
        <Empty className="border border-border bg-card py-16">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <BookOpenIcon />
            </EmptyMedia>
            <EmptyTitle>
              {hasFilter ? "没有找到符合条件的书" : page > 1 ? "这一页没有记录" : "书架还是空的"}
            </EmptyTitle>
            <EmptyDescription>
              {hasFilter
                ? "调整关键词、状态或标签筛选条件后再试试。"
                : page > 1
                  ? "返回上一页查看已有藏书。"
                  : "收录第一本书，开始建立你的个人藏书目录。"}
            </EmptyDescription>
          </EmptyHeader>
          <EmptyContent>
            {hasFilter ? (
              <Button variant="outline" onClick={clearFilters}>
                清除筛选
              </Button>
            ) : page > 1 ? (
              <Button variant="outline" onClick={() => setPage(page - 1)}>
                上一页
              </Button>
            ) : (
              <Button onClick={() => setFormOpen(true)}>
                <PlusIcon data-icon="inline-start" />
                添加书籍
              </Button>
            )}
          </EmptyContent>
        </Empty>
      )}

      {scope.version === "v2" && total > PAGE_SIZE && (
        <Pagination
          aria-label="书架分页"
          className="mx-0 flex flex-wrap items-center justify-between gap-3 pt-2 text-sm"
        >
          <span className="font-mono text-xs text-muted-foreground tabular-nums">
            共 {total} 本
          </span>
          <PaginationContent>
            <PaginationItem>
              <PaginationPrevious
                href="#prev"
                aria-disabled={page <= 1 || undefined}
                className={page <= 1 ? "pointer-events-none opacity-50" : undefined}
                onClick={(event) => {
                  event.preventDefault();
                  if (page > 1) setPage((p) => Math.max(1, p - 1));
                }}
              />
            </PaginationItem>
            {Array.from({ length: totalPages }, (_, index) => index + 1).map((pageNum) => (
              <PaginationItem key={pageNum}>
                <PaginationLink
                  href={`#page-${pageNum}`}
                  title={String(pageNum)}
                  isActive={pageNum === page}
                  className="font-mono tabular-nums"
                  onClick={(event) => {
                    event.preventDefault();
                    setPage(pageNum);
                  }}
                >
                  {pageNum}
                </PaginationLink>
              </PaginationItem>
            ))}
            <PaginationItem>
              <PaginationNext
                href="#next"
                aria-disabled={page >= totalPages || undefined}
                className={page >= totalPages ? "pointer-events-none opacity-50" : undefined}
                onClick={(event) => {
                  event.preventDefault();
                  if (page < totalPages) setPage((p) => Math.min(totalPages, p + 1));
                }}
              />
            </PaginationItem>
          </PaginationContent>
        </Pagination>
      )}

      <EntryDetailSheet
        entry={detail.data}
        loading={Boolean(entryId) && detail.isPending}
        error={entryId && detail.isError ? errorMessage(detail.error) : undefined}
        tags={tags.data ?? []}
        onClose={() => navigate("/")}
        onEdit={(entry) => {
          setEditing(entry);
          setFormOpen(true);
        }}
        onDelete={(entry) => void handleDelete(entry)}
        onAttach={(id, tId) => void runAction(() => client.attachTag(id, tId), "标签已关联")}
        onDetach={(id, tId) => void runAction(() => client.detachTag(id, tId), "标签已移除")}
      />

      <EntryFormDialog
        open={formOpen}
        entry={editing}
        version={scope.version}
        busy={busy}
        onCancel={() => {
          setFormOpen(false);
          setEditing(undefined);
        }}
        onSave={handleSave}
      />

      {scope.version === "v2" && (
        <TagManagerDialog
          open={tagOpen}
          tags={tags.data ?? []}
          onClose={() => setTagOpen(false)}
          onCreate={(name) => runAction(() => client.createTag(name), "标签已创建")}
          onRename={(id, name) => runAction(() => client.renameTag(id, name), "标签已重命名")}
          onDelete={async (id) => {
            const ok = await runAction(() => client.deleteTag(id), "标签已删除");
            if (ok && isCurrent(epoch) && tagId === id) {
              setTagId(null);
              setPage(1);
            }
          }}
        />
      )}
    </div>
  );
}
