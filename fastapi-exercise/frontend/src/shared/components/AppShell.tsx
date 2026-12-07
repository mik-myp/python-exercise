import { useState, type ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import {
  AlertCircleIcon,
  BookMarkedIcon,
  BookOpenIcon,
  LogOutIcon,
  MenuIcon,
  MessageSquareTextIcon,
  NotebookPenIcon,
  ScrollTextIcon,
  XIcon,
} from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { cn } from "@/lib/utils";
import { useCurrentScope, useSessionStore } from "@/shared/stores/session";
import { EnvironmentDock } from "./EnvironmentDock";

const V2_NAV_ITEMS = [
  { to: "/", label: "我的书架", icon: BookMarkedIcon, end: true },
  { to: "/notes", label: "读书笔记", icon: NotebookPenIcon, end: false },
  { to: "/chat", label: "AI 阅读助手", icon: MessageSquareTextIcon, end: false },
  { to: "/logs", label: "调用账本", icon: ScrollTextIcon, end: false },
] as const;

export function AppShell({ username, children }: { username?: string; children: ReactNode }) {
  const scope = useCurrentScope();
  const logout = useSessionStore((s) => s.logout);
  const notice = useSessionStore((s) => s.notice);
  const dismissNotice = useSessionStore((s) => s.dismissNotice);
  const navigate = useNavigate();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navItems = scope.version === "v2" ? V2_NAV_ITEMS : [V2_NAV_ITEMS[0]];

  const handleLogout = () => {
    setMobileMenuOpen(false);
    navigate("/");
    logout();
  };

  const renderRailContent = (onNavigate?: () => void) => (
    <div className="flex h-full flex-col justify-between gap-6">
      <div className="flex flex-col gap-6">
        <div className="flex items-center gap-3 px-1">
          <div className="flex size-8 shrink-0 items-center justify-center rounded-md bg-folio text-folio-foreground">
            <BookOpenIcon className="size-4" aria-hidden="true" />
          </div>
          <div className="flex min-w-0 flex-col">
            <span className="font-serif text-base font-semibold tracking-tight text-foreground">
              Memory
            </span>
            <span className="text-[11px] text-muted-foreground">静默书斋 · 阅读工作台</span>
          </div>
        </div>

        <nav aria-label="工作区导航" className="flex flex-col gap-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={onNavigate}
                className={({ isActive }) =>
                  cn(
                    buttonVariants({ variant: "ghost" }),
                    "relative w-full justify-start gap-2.5 px-3 py-2 text-sm font-medium",
                    isActive
                      ? "bg-sidebar-accent text-sidebar-accent-foreground before:absolute before:inset-y-1.5 before:left-0 before:w-0.5 before:rounded-full before:bg-primary hover:bg-sidebar-accent hover:text-sidebar-accent-foreground"
                      : "text-muted-foreground hover:bg-sidebar-accent/60 hover:text-foreground",
                  )
                }
              >
                <Icon className="size-4 shrink-0" aria-hidden="true" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        {scope.version === "v1" && (
          <p className="px-3 text-xs leading-relaxed text-muted-foreground">
            当前为 v1 内存版，仅开放基础书架。切至 v2 数据库版可使用读书笔记、AI 伴读与调用账本。
          </p>
        )}
      </div>

      <div className="flex flex-col gap-3">
        <EnvironmentDock tone="sidebar" />

        <Separator />

        <div className="flex items-center justify-between gap-2 px-1">
          <div className="flex min-w-0 flex-col">
            <span className="truncate text-sm font-medium text-foreground">
              {username || "读者"}
            </span>
            <span className="text-[11px] text-muted-foreground">当前登录账号</span>
          </div>
          <Button
            variant="ghost"
            size="icon-sm"
            onClick={handleLogout}
            aria-label="退出当前账号"
            title="退出当前账号"
          >
            <LogOutIcon />
          </Button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      {/* 桌面端：全高左侧书斋导览栏 */}
      <aside
        aria-label="书斋侧边栏"
        className="sticky top-0 hidden h-screen w-64 shrink-0 border-r border-sidebar-border bg-sidebar px-4 py-5 lg:flex lg:flex-col"
      >
        {renderRailContent()}
      </aside>

      {/* 右侧主画布区 */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* 移动端轻量顶栏（桌面端完全隐藏，不占主画布高度） */}
        <header className="sticky top-0 z-30 flex items-center justify-between gap-2 border-b border-border bg-card/90 px-4 py-2.5 backdrop-blur-sm lg:hidden">
          <div className="flex items-center gap-2.5">
            <Sheet open={mobileMenuOpen} onOpenChange={setMobileMenuOpen}>
              <SheetTrigger
                render={<Button variant="ghost" size="icon-sm" aria-label="打开导航菜单" />}
              >
                <MenuIcon />
              </SheetTrigger>
              <SheetContent side="left" className="w-72 bg-sidebar p-4">
                <SheetHeader className="sr-only">
                  <SheetTitle>书斋导航与环境设置</SheetTitle>
                  <SheetDescription>切换工作区、接口版本、数据来源或退出账号</SheetDescription>
                </SheetHeader>
                {renderRailContent(() => setMobileMenuOpen(false))}
              </SheetContent>
            </Sheet>
            <span className="font-serif text-base font-semibold">Memory</span>
          </div>

          <div className="flex items-center gap-2">
            <Badge
              variant="outline"
              className={cn(
                "text-[11px]",
                scope.source === "real"
                  ? "border-brass/40 bg-brass-soft text-brass"
                  : "border-border bg-muted text-muted-foreground",
              )}
            >
              {scope.version} · {scope.source === "mock" ? "Mock" : "真实"}
            </Badge>
            <Button variant="ghost" size="icon-sm" onClick={handleLogout} aria-label="退出当前账号">
              <LogOutIcon />
            </Button>
          </div>
        </header>

        {notice && (
          <div className="px-4 pt-4 sm:px-8">
            <Alert variant="destructive" className="py-2.5">
              <AlertCircleIcon />
              <AlertDescription className="flex items-center justify-between gap-3">
                <span>{notice}</span>
                <Button
                  variant="ghost"
                  size="icon-xs"
                  onClick={dismissNotice}
                  aria-label="关闭提示"
                >
                  <XIcon />
                </Button>
              </AlertDescription>
            </Alert>
          </div>
        )}

        <main className="flex min-w-0 flex-1 flex-col px-4 py-5 sm:px-6 sm:py-6 lg:px-8">
          {children}
        </main>
      </div>
    </div>
  );
}
