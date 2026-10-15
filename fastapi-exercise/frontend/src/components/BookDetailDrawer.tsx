import { useEffect, useState } from "react";
import { Alert, Button, Drawer, Skeleton } from "antd";
import { Pencil } from "lucide-react";
import axios from "axios";
import { getBook } from "@/api/books";
import type { Book } from "@/types/api";
import BookCover from "./BookCover";
import { statusLabel } from "@/utils/books";
import { getErrorMessage } from "@/utils/request";

export default function BookDetailDrawer({
  id,
  onClose,
  onEdit,
}: {
  id: string;
  onClose: () => void;
  onEdit: (book: Book) => void;
}) {
  const [book, setBook] = useState<Book | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    getBook(id, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setBook(data);
      })
      .catch((cause: unknown) => {
        if (!axios.isCancel(cause)) setError(getErrorMessage(cause));
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [id, attempt]);

  return (
    <Drawer
      open
      title="书本详情"
      onClose={onClose}
      destroyOnHidden
      footer={
        book && (
          <Button type="primary" block icon={<Pencil size={16} />} onClick={() => onEdit(book)}>
            编辑这本书
          </Button>
        )
      }
    >
      {loading ? (
        <Skeleton active paragraph={{ rows: 5 }} />
      ) : error ? (
        <Alert
          type="error"
          title={error}
          showIcon
          action={
            <Button
              size="small"
              onClick={() => {
                setLoading(true);
                setError(null);
                setAttempt((value) => value + 1);
              }}
            >
              重试
            </Button>
          }
        />
      ) : (
        book && (
          <div className="book-detail">
            <BookCover book={book} large />
            <span className={`status-badge status-${book.status}`}>{statusLabel(book.status)}</span>
            <h2>{book.title}</h2>
            <p className="detail-author">{book.author}</p>
            <div className="detail-divider" />
            <p className="detail-caption">
              {book.status === "want"
                ? "把心动留在书架，等一个适合翻开的时刻。"
                : book.status === "reading"
                  ? "不必急着读完，让故事按自己的节奏发生。"
                  : "故事已读完，留在心里的那一页还在继续。"}
            </p>
          </div>
        )
      )}
    </Drawer>
  );
}
