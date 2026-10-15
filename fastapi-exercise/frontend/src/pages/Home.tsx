import { Alert, Button, Skeleton } from "antd";
import { ArrowRight, BookOpen, Bookmark, CheckCheck, LibraryBig, Plus } from "lucide-react";
import { Link, useNavigate } from "react-router";
import BookCover from "@/components/BookCover";
import { useAuth } from "@/context/auth";
import { useBooks } from "@/context/books";
import { bookStatuses, statusLabel } from "@/utils/books";

const statusIcons = { want: Bookmark, reading: BookOpen, finished: CheckCheck };

export default function Home() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const { books, loading, error, refresh } = useBooks();
  const reading = books.filter((book) => book.status === "reading");
  const finished = books.filter((book) => book.status === "finished").length;
  return (
    <div className="page-home">
      <div className="page-heading">
        <div>
          <span className="eyebrow">MY READING SPACE</span>
          <h1>
            你好，{user?.username}
            <span className="greeting-dot">。</span>
          </h1>
          <p className="section-description">今天，也为自己留一点阅读时间。</p>
        </div>
        <Button
          type="primary"
          size="large"
          icon={<Plus size={18} />}
          onClick={() => {
            void navigate("/book?add=1");
          }}
        >
          添加书本
        </Button>
      </div>
      {error && (
        <Alert
          type="error"
          title="书架暂时没有加载成功"
          description={error}
          showIcon
          action={<Button onClick={refresh}>重新加载</Button>}
          className="page-alert"
        />
      )}
      <section className="overview-stats" aria-label="阅读统计">
        <Link to="/book" className="stat-card stat-total">
          <span className="stat-label">
            <LibraryBig size={19} />
            全部藏书
          </span>
          <div className="stat-value">
            {loading ? "—" : books.length}
            <small>本</small>
          </div>
          <span className="stat-hint">
            属于你的阅读地图
            <ArrowRight size={16} />
          </span>
        </Link>
        {bookStatuses.map(({ value, label, description }) => {
          const Icon = statusIcons[value];
          return (
            <Link to={`/book?status=${value}`} key={value} className={`stat-card stat-${value}`}>
              <span className="stat-label">
                <Icon size={19} />
                {label}
              </span>
              <div className="stat-value">
                {loading ? "—" : books.filter((book) => book.status === value).length}
                <small>本</small>
              </div>
              <span className="stat-hint">
                {description}
                <ArrowRight size={16} />
              </span>
            </Link>
          );
        })}
      </section>
      <section className="reading-section">
        <div className="section-heading">
          <div>
            <span className="eyebrow">KEEP READING</span>
            <h2>此刻，正在读</h2>
          </div>
          <Link className="text-link" to="/book?status=reading">
            查看在读书本
            <ArrowRight size={16} />
          </Link>
        </div>
        {loading ? (
          <div className="panel loading-panel">
            <Skeleton active paragraph={{ rows: 3 }} />
          </div>
        ) : reading.length ? (
          <div className="reading-grid">
            {reading.slice(0, 3).map((book) => (
              <Link
                key={book.id}
                className="reading-card"
                to={`/book?detail=${encodeURIComponent(book.id)}`}
              >
                <BookCover book={book} />
                <div className="reading-card-copy">
                  <span className={`status-badge status-${book.status}`}>
                    {statusLabel(book.status)}
                  </span>
                  <h3>{book.title}</h3>
                  <p>{book.author}</p>
                  <span className="reading-card-action">
                    打开这本书
                    <ArrowRight size={15} />
                  </span>
                </div>
              </Link>
            ))}
          </div>
        ) : (
          <div className="reading-empty panel">
            <span className="empty-icon">
              <BookOpen size={30} strokeWidth={1.4} />
            </span>
            <div>
              <h3>下一段故事，从这里开始</h3>
              <p>把书标记为“在读”，让它出现在这里。</p>
            </div>
            <Button
              className="empty-shelf-link"
              icon={<ArrowRight size={16} />}
              iconPlacement="end"
              onClick={() => {
                void navigate("/book");
              }}
            >
              去我的书架
            </Button>
          </div>
        )}
      </section>
      <section className="reading-summary panel">
        <div>
          <span className="eyebrow">ONE PAGE AT A TIME</span>
          <h2>
            读书不必赶路，
            <br />
            每一页都有自己的风景。
          </h2>
          <p>
            {finished
              ? `你已经读完了 ${finished} 本书。把读过的故事，留作下次出发的底气。`
              : "从一本想读的书开始，慢慢建立属于自己的阅读世界。"}
          </p>
        </div>
        <div className="summary-illustration" aria-hidden="true">
          <span />
          <span />
          <span />
          <BookOpen size={62} strokeWidth={1} />
        </div>
      </section>
    </div>
  );
}
