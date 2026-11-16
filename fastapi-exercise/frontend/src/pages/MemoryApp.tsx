import { useState } from "react";
import {
  App,
  Alert,
  Button,
  Card,
  Descriptions,
  Empty,
  Flex,
  Input,
  Layout,
  Pagination,
  Select,
  Space,
  Spin,
  Statistic,
  Typography,
} from "antd";
import { BookOutlined, PlusOutlined, SearchOutlined, TagsOutlined } from "@ant-design/icons";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useParams, Routes, Route, Navigate } from "react-router-dom";
import { createClient, errorMessage, scopeKey } from "../api/client";
import type { Entry, EntryCreate, EntryUpdate, Filters, Status } from "../api/types";
import { isV2, statusLabels } from "../api/types";
import { useSession } from "../session";
import { Chrome, ScopeNotice } from "../components/Chrome";
import { EntryForm } from "../components/EntryForm";
import { EntryDetail } from "../components/EntryDetail";
import { TagManager } from "../components/Tags";
import { Auth } from "./Auth";
import { StatusTag } from "../components/StatusTag";

const PAGE_SIZE = 8;

export function MemoryApp() {
  const { scope, token, epoch, notice, dismissNotice } = useSession();
  const me = useQuery({
    queryKey: ["data", scopeKey(scope), token, "me"],
    queryFn: ({ signal }) => createClient(scope, token).me(signal),
    enabled: !!token,
    retry: false,
  });
  return (
    <Layout className="min-h-screen">
      <Chrome username={me.data?.username} />
      <ScopeNotice />
      {notice && (
        <div className="mx-auto w-full max-w-7xl px-4 pt-4 sm:px-6">
          <Alert type="warning" showIcon title={notice} closable={{ onClose: dismissNotice }} />
        </div>
      )}
      {!token ? (
        <Auth key={epoch} />
      ) : me.isPending ? (
        <div className="flex min-h-72 flex-1 items-center justify-center">
          <Spin size="large" description="正在读取账号" />
        </div>
      ) : me.isError ? (
        <div className="flex min-h-72 flex-1 flex-col items-center justify-center gap-4">
          <Empty description={errorMessage(me.error)} />
          <Button onClick={() => void me.refetch()}>重试</Button>
        </div>
      ) : (
        <Routes>
          <Route
            path="/"
            element={
              <Shelf
                key={`${epoch}:${me.data.id}`}
                username={me.data.username}
                userId={me.data.id}
              />
            }
          />
          <Route
            path="/entries/:entryId"
            element={
              <Shelf
                key={`${epoch}:${me.data.id}`}
                username={me.data.username}
                userId={me.data.id}
              />
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      )}
    </Layout>
  );
}
function Shelf({ username, userId }: { username: string; userId: string }) {
  const { scope, token, epoch, isCurrent } = useSession();
  const navigate = useNavigate(),
    { entryId } = useParams();
  const queryClient = useQueryClient(),
    { message } = App.useApp();
  const [searchInput, setSearchInput] = useState(""),
    [q, setQ] = useState("");
  const [status, setStatus] = useState<Status>(),
    [tagId, setTagId] = useState<string>();
  const [sort, setSort] = useState<"created_at_desc" | "created_at_asc">("created_at_desc");
  const [page, setPage] = useState(1),
    [formOpen, setFormOpen] = useState(false),
    [editing, setEditing] = useState<Entry>(),
    [tagOpen, setTagOpen] = useState(false),
    [busy, setBusy] = useState(false);
  const key = scopeKey(scope),
    dataKey = ["data", key, token, userId],
    client = createClient(scope, token);
  const filters: Filters = {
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
    enabled: !!entryId,
  });
  const list = entries.data
    ? Array.isArray(entries.data)
      ? entries.data.filter(
          (e) =>
            (!q || e.book.title.includes(q) || e.book.author.includes(q)) &&
            (!status || e.status === status),
        )
      : entries.data.items
    : [];
  const total = entries.data ? (Array.isArray(entries.data) ? list.length : entries.data.total) : 0;
  const hasFilter = !!q || !!status || !!tagId;
  const refresh = () => queryClient.invalidateQueries({ queryKey: dataKey });
  async function action(fn: () => Promise<unknown>, success: string): Promise<boolean> {
    setBusy(true);
    try {
      await fn();
      await refresh();
      if (isCurrent(epoch)) message.success(success);
      return true;
    } catch (error) {
      if (isCurrent(epoch)) message.error(errorMessage(error));
      return false;
    } finally {
      if (isCurrent(epoch)) setBusy(false);
    }
  }
  async function save(values: EntryCreate | EntryUpdate) {
    const ok = await action(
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
  async function deleteEntry(entry: Entry) {
    const ok = await action(() => client.deleteEntry(entry.entry_id), "已从书架删除");
    if (ok && isCurrent(epoch)) {
      navigate("/");
      if (page > 1 && list.length === 1) setPage(page - 1);
    }
  }
  const clearFilters = () => {
    setSearchInput("");
    setQ("");
    setStatus(undefined);
    setTagId(undefined);
    setPage(1);
  };
  return (
    <Layout.Content className="mx-auto w-full max-w-7xl px-4 py-8 sm:px-6 sm:py-10">
      <main>
        <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
          <div>
            <Typography.Text type="secondary">你好，{username}</Typography.Text>
            <Typography.Title level={1}>我的书架</Typography.Title>
            <Typography.Paragraph type="secondary">整理你的阅读记录。</Typography.Paragraph>
          </div>
          <Space wrap>
            {scope.version === "v2" && (
              <Button icon={<TagsOutlined />} onClick={() => setTagOpen(true)}>
                管理标签
              </Button>
            )}
            <Button
              type="primary"
              icon={<PlusOutlined />}
              onClick={() => {
                setEditing(undefined);
                setFormOpen(true);
              }}
            >
              添加书籍
            </Button>
          </Space>
        </div>

        <Card className="mb-6">
          <Flex align="center" justify="space-between" wrap gap="middle">
            <Space size="middle">
              <BookOutlined className="text-2xl" aria-hidden="true" />
              <div>
                <Typography.Text strong>阅读记录</Typography.Text>
                <br />
                <Typography.Text type="secondary">书籍与阅读状态由当前版本管理。</Typography.Text>
              </div>
            </Space>
            <Statistic
              title={hasFilter ? "符合条件" : "书架记录"}
              value={entries.isPending || entries.isError ? "—" : total}
              suffix="本"
            />
          </Flex>
        </Card>

        <Card title="书架上的书">
          {scope.version === "v2" && tags.isError && (
            <Alert
              className="mb-4"
              type="warning"
              showIcon
              title={`标签加载失败：${errorMessage(tags.error)}`}
              action={
                <Button size="small" onClick={() => void tags.refetch()}>
                  重试
                </Button>
              }
            />
          )}
          <div className="mb-6 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-[minmax(240px,1fr)_160px_160px_160px]">
            <Space.Compact className="w-full">
              <Input
                aria-label="搜索书名或作者"
                value={searchInput}
                onChange={(event) => {
                  const value = event.target.value;
                  setSearchInput(value);
                  if (!value.trim()) {
                    setQ("");
                    setPage(1);
                  }
                }}
                onPressEnter={() => {
                  setQ(searchInput.trim());
                  setPage(1);
                }}
                placeholder="搜索书名或作者"
                prefix={<SearchOutlined />}
                allowClear
                maxLength={100}
              />
              <Button
                onClick={() => {
                  setQ(searchInput.trim());
                  setPage(1);
                }}
              >
                搜索
              </Button>
            </Space.Compact>
            <Select
              aria-label="阅读状态筛选"
              placeholder="全部状态"
              allowClear
              value={status}
              onChange={(value) => {
                setStatus(value);
                setPage(1);
              }}
              options={Object.entries(statusLabels).map(([value, label]) => ({ value, label }))}
              className="w-full"
            />
            {scope.version === "v2" && (
              <>
                <Select
                  aria-label="标签筛选"
                  placeholder="全部标签"
                  allowClear
                  value={tagId}
                  onChange={(value) => {
                    setTagId(value);
                    setPage(1);
                  }}
                  options={(tags.data || []).map((t) => ({ value: t.tag_id, label: t.name }))}
                  className="w-full"
                />
                <Select
                  aria-label="排序方式"
                  value={sort}
                  onChange={(value) => {
                    setSort(value);
                    setPage(1);
                  }}
                  options={[
                    { value: "created_at_desc", label: "最近添加" },
                    { value: "created_at_asc", label: "最早添加" },
                  ]}
                  className="w-full"
                />
              </>
            )}
          </div>
          {entries.isPending ? (
            <div className="flex min-h-48 items-center justify-center">
              <Spin description="正在读取书架" />
            </div>
          ) : entries.isError ? (
            <div className="py-8 text-center">
              <Empty description={errorMessage(entries.error)} />
              <Button onClick={() => void entries.refetch()}>重试</Button>
            </div>
          ) : list.length ? (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {list.map((entry) => (
                <Card
                  key={entry.entry_id}
                  size="small"
                  title={
                    <Typography.Text ellipsis title={entry.book.title}>
                      {entry.book.title}
                    </Typography.Text>
                  }
                  extra={<StatusTag status={entry.status} />}
                  actions={[
                    <Button
                      key="detail"
                      type="link"
                      onClick={() => navigate(`/entries/${entry.entry_id}`)}
                      aria-label={`查看${entry.book.title}详情`}
                    >
                      查看详情
                    </Button>,
                  ]}
                >
                  <Descriptions
                    column={1}
                    size="small"
                    items={[
                      { key: "author", label: "作者", children: entry.book.author },
                      ...(isV2(entry)
                        ? [
                            {
                              key: "rating",
                              label: "评分",
                              children: entry.rating ? `${entry.rating} / 5` : "未评分",
                            },
                          ]
                        : []),
                    ]}
                  />
                </Card>
              ))}
            </div>
          ) : (
            <div className="py-8 text-center">
              <Empty
                description={
                  hasFilter
                    ? "没有找到符合条件的书"
                    : page > 1
                      ? "这一页没有记录"
                      : "书架还是空的，添加第一本书吧"
                }
              />
              {hasFilter ? (
                <Button onClick={clearFilters}>清除筛选</Button>
              ) : page > 1 ? (
                <Button onClick={() => setPage(page - 1)}>上一页</Button>
              ) : (
                <Button type="primary" icon={<PlusOutlined />} onClick={() => setFormOpen(true)}>
                  添加书籍
                </Button>
              )}
            </div>
          )}
          {scope.version === "v2" && total > PAGE_SIZE && (
            <div className="mt-6 flex justify-end">
              <Pagination
                current={page}
                pageSize={PAGE_SIZE}
                total={total}
                onChange={setPage}
                showSizeChanger={false}
                showTotal={(count) => `共 ${count} 本`}
              />
            </div>
          )}
        </Card>
        <EntryDetail
          entry={detail.data}
          loading={!!entryId && detail.isPending}
          error={entryId && detail.isError ? errorMessage(detail.error) : undefined}
          tags={tags.data || []}
          onClose={() => navigate("/")}
          onEdit={(entry) => {
            setEditing(entry);
            setFormOpen(true);
          }}
          onDelete={(entry) => void deleteEntry(entry)}
          onAttach={(id, tag) => void action(() => client.attachTag(id, tag), "标签已关联")}
          onDetach={(id, tag) => void action(() => client.detachTag(id, tag), "标签已移除")}
        />
        <EntryForm
          open={formOpen}
          entry={editing}
          version={scope.version}
          busy={busy}
          onCancel={() => {
            setFormOpen(false);
            setEditing(undefined);
          }}
          onSave={save}
        />
        {scope.version === "v2" && (
          <TagManager
            open={tagOpen}
            tags={tags.data || []}
            onClose={() => setTagOpen(false)}
            onCreate={(name) => action(() => client.createTag(name), "标签已创建")}
            onRename={(id, name) => action(() => client.renameTag(id, name), "标签已重命名")}
            onDelete={async (id) => {
              const ok = await action(() => client.deleteTag(id), "标签已删除");
              if (ok && isCurrent(epoch) && tagId === id) {
                setTagId(undefined);
                setPage(1);
              }
            }}
          />
        )}
      </main>
    </Layout.Content>
  );
}
