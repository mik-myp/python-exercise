import { useState } from "react";
import { Alert, App, Button, Empty, Input, Select, Skeleton } from "antd";
import { BookOpen, Pencil, Plus, RefreshCw, Search, Trash2 } from "lucide-react";
import { useSearchParams } from "react-router";
import BookCover from "@/components/BookCover";
import BookDetailDrawer from "@/components/BookDetailDrawer";
import BookFormModal from "@/components/BookFormModal";
import { useBooks } from "@/context/books";
import type { Book as BookRecord, BookInput, BookStatus } from "@/types/api";
import { bookStatuses, isBookStatus, statusLabel } from "@/utils/books";
import { getErrorMessage } from "@/utils/request";

export default function Book() {
  const { books, loading, error, refresh, add, update, remove } = useBooks();
  const { message, modal } = App.useApp();
  const [searchParams, setSearchParams] = useSearchParams();
  const [search, setSearch] = useState("");
  const [editingBook, setEditingBook] = useState<BookRecord | undefined>();
  const [editing, setEditing] = useState(false);
  const [busyId, setBusyId] = useState<string | null>(null);
  const rawStatus = searchParams.get("status");
  const status = isBookStatus(rawStatus) ? rawStatus : "all";
  const detail = searchParams.get("detail");
  const adding = searchParams.get("add") === "1";
  const query = search.trim().toLocaleLowerCase();
  const filtered = books.filter(
    (book) =>
      (status === "all" || book.status === status) &&
      (!query ||
        book.title.toLocaleLowerCase().includes(query) ||
        book.author.toLocaleLowerCase().includes(query)),
  );

  const setParam = (key: string, value?: string) => {
    setSearchParams((current) => {
      const next = new URLSearchParams(current);
      if (value) next.set(key, value);
      else next.delete(key);
      return next;
    });
  };

  const closeForm = () => {
    if (adding) setParam("add");
    setEditing(false);
    setEditingBook(undefined);
  };

  const edit = (book: BookRecord) => {
    setParam("detail");
    setEditingBook(book);
    setEditing(true);
  };

  const save = async (input: BookInput) => {
    if (editingBook) {
      await update(editingBook.id, input);
      void message.success("书本信息已更新");
    } else {
      await add(input);
      void message.success("已添加到书架");
    }
  };

  const changeStatus = async (book: BookRecord, nextStatus: BookStatus) => {
    setBusyId(book.id);
    try {
      await update(book.id, { status: nextStatus });
      void message.success(`《${book.title}》已标记为${statusLabel(nextStatus)}`);
    } catch (cause) {
      void message.error(getErrorMessage(cause));
    } finally {
      setBusyId(null);
    }
  };

  const confirmDelete = (book: BookRecord) => {
    modal.confirm({
      title: "从书架移除这本书？",
      content: `《${book.title}》的记录将被删除，之后可以重新添加。`,
      okText: "确认移除",
      cancelText: "保留",
      okButtonProps: { danger: true },
      centered: true,
      onOk: async () => {
        setBusyId(book.id);
        try {
          await remove(book.id);
          void message.success("书本已移除");
        } catch (cause) {
          void message.error(getErrorMessage(cause));
          throw cause;
        } finally {
          setBusyId(null);
        }
      },
    });
  };

  return (
    <div className="page-books">
      <div className="page-heading">
        <div>
          <span className="eyebrow">YOUR PERSONAL LIBRARY</span>
          <h1>
            我的书架<span className="greeting-dot">。</span>
          </h1>
          <p className="section-description">想读的期待，在读的陪伴，读过的回响。</p>
        </div>
        <Button
          type="primary"
          size="large"
          icon={<Plus size={18} />}
          onClick={() => setParam("add", "1")}
        >
          添加书本
        </Button>
      </div>
      <section className="books-panel panel" aria-label="书架">
        <div className="books-toolbar">
          <div className="filter-tabs" role="group" aria-label="按阅读状态筛选">
            <button
              type="button"
              className={status === "all" ? "active" : ""}
              aria-pressed={status === "all"}
              onClick={() => setParam("status")}
            >
              全部<span>{books.length}</span>
            </button>
            {bookStatuses.map((item) => (
              <button
                type="button"
                key={item.value}
                className={status === item.value ? "active" : ""}
                aria-pressed={status === item.value}
                onClick={() => setParam("status", item.value)}
              >
                {item.label}
                <span>{books.filter((book) => book.status === item.value).length}</span>
              </button>
            ))}
          </div>
          <div className="search-tools">
            <Input
              aria-label="搜索书名或作者"
              prefix={<Search size={17} />}
              placeholder="搜索书名或作者"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              allowClear
            />
            <Button
              aria-label="刷新书架"
              title="刷新书架"
              icon={<RefreshCw size={17} />}
              loading={loading}
              onClick={refresh}
            />
          </div>
        </div>
        {error && (
          <Alert
            type="error"
            title="书架加载失败"
            description={error}
            showIcon
            action={
              <Button size="small" onClick={refresh}>
                重试
              </Button>
            }
            className="page-alert"
          />
        )}
        {loading ? (
          <div className="books-loading">
            {[1, 2, 3].map((key) => (
              <Skeleton key={key} active paragraph={{ rows: 4 }} />
            ))}
          </div>
        ) : !filtered.length ? (
          <div className="books-empty">
            <span className="empty-icon">
              <BookOpen size={36} strokeWidth={1.3} />
            </span>
            <Empty
              image={Empty.PRESENTED_IMAGE_SIMPLE}
              styles={{ image: { display: "none" } }}
              description={
                <>
                  <h3>{books.length ? "暂时没有找到这本书" : "书架的第一格，留给你的心动"}</h3>
                  <p>
                    {books.length
                      ? "试试其他书名、作者，或切换阅读状态。"
                      : "添加一本想读的书，开始你的阅读记录。"}
                  </p>
                </>
              }
            >
              {books.length ? (
                <Button
                  onClick={() => {
                    setSearch("");
                    setParam("status");
                  }}
                >
                  查看全部书本
                </Button>
              ) : (
                <Button
                  type="primary"
                  icon={<Plus size={16} />}
                  onClick={() => setParam("add", "1")}
                >
                  添加第一本书
                </Button>
              )}
            </Empty>
          </div>
        ) : (
          <>
            <div className="book-grid">
              {filtered.map((book) => (
                <article key={book.id} className="book-card">
                  <button
                    type="button"
                    className="cover-button"
                    aria-label={`查看《${book.title}》详情`}
                    onClick={() => setParam("detail", book.id)}
                  >
                    <BookCover book={book} />
                  </button>
                  <div className="book-card-info">
                    <span className={`status-badge status-${book.status}`}>
                      {statusLabel(book.status)}
                    </span>
                    <button
                      type="button"
                      className="book-title-button"
                      onClick={() => setParam("detail", book.id)}
                    >
                      <h2 title={book.title}>{book.title}</h2>
                    </button>
                    <p className="book-author" title={book.author}>
                      {book.author}
                    </p>
                  </div>
                  <div className="book-card-actions">
                    <Select<BookStatus>
                      value={book.status}
                      aria-label={`《${book.title}》的阅读状态`}
                      options={bookStatuses.map(({ value, label }) => ({ value, label }))}
                      onChange={(value) => {
                        void changeStatus(book, value);
                      }}
                      disabled={busyId !== null}
                      loading={busyId === book.id}
                      size="small"
                      variant="borderless"
                    />
                    <div>
                      <Button
                        type="text"
                        size="small"
                        aria-label={`编辑《${book.title}》`}
                        title="编辑书本"
                        icon={<Pencil size={15} />}
                        disabled={busyId !== null}
                        onClick={() => edit(book)}
                      />
                      <Button
                        type="text"
                        size="small"
                        aria-label={`移除《${book.title}》`}
                        title="移除书本"
                        icon={<Trash2 size={15} />}
                        disabled={busyId !== null}
                        onClick={() => confirmDelete(book)}
                      />
                    </div>
                  </div>
                </article>
              ))}
            </div>
            <div className="books-count">
              共 {books.length} 本藏书
              {filtered.length !== books.length ? `，当前显示 ${filtered.length} 本` : ""}
              <span>好故事，总有下一页。</span>
            </div>
          </>
        )}
      </section>
      {(adding || editing) && (
        <BookFormModal
          key={editingBook?.id ?? "new"}
          book={editingBook}
          onSave={save}
          onClose={closeForm}
        />
      )}
      {detail && (
        <BookDetailDrawer
          key={detail}
          id={detail}
          onClose={() => setParam("detail")}
          onEdit={edit}
        />
      )}
    </div>
  );
}
