import { Button, Dropdown } from "antd";
import { BookOpen, House, LogOut, ChevronDown, LibraryBig } from "lucide-react";
import { NavLink, Outlet } from "react-router";
import Brand from "@/components/Brand";
import { useAuth } from "@/context/auth";
import { useBooks } from "@/context/books";

export default function LayoutPage() {
  const { user, signOut } = useAuth();
  const { books } = useBooks();
  const reading = books.filter((book) => book.status === "reading").length;
  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link">
        跳转到主要内容
      </a>
      <aside className="sidebar">
        <NavLink to="/" className="brand-link" aria-label="一页首页">
          <Brand />
        </NavLink>
        <span className="nav-caption">我的阅读空间</span>
        <nav className="main-nav" aria-label="主要导航">
          <NavLink to="/" end>
            <House size={19} />
            阅读概览
          </NavLink>
          <NavLink to="/book">
            <LibraryBig size={19} />
            我的书架<span className="nav-count">{books.length}</span>
          </NavLink>
        </nav>
        <div className="sidebar-reading">
          <BookOpen size={25} strokeWidth={1.5} />
          <p>{reading > 0 ? `${reading} 本书，正在陪伴你` : "好故事，值得慢慢读"}</p>
          <span>
            把时间交给阅读，
            <br />
            把故事留在这里。
          </span>
        </div>
        <div className="sidebar-footer">
          <span className="small-brand-dot" />
          一页一页，读成自己的生活。
        </div>
      </aside>
      <div className="workspace">
        <header className="topbar">
          <span className="topbar-caption">阅读，是和自己相处的好方式。</span>
          <span className="mobile-wordmark">一页</span>
          <Dropdown
            menu={{
              items: [
                { key: "logout", label: "退出登录", icon: <LogOut size={16} />, onClick: signOut },
              ],
            }}
            trigger={["click"]}
          >
            <Button type="text" className="user-menu" aria-label="账户菜单">
              <span className="avatar">{user?.username.slice(0, 1).toLocaleUpperCase()}</span>
              <span className="username">{user?.username}</span>
              <ChevronDown size={14} />
            </Button>
          </Dropdown>
        </header>
        <main id="main-content" className="main-content" tabIndex={-1}>
          <Outlet />
        </main>
        <footer className="workspace-footer">
          每一次翻页，都是新的相遇。<span>一页 READING SPACE</span>
        </footer>
      </div>
    </div>
  );
}
