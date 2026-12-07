import { lazy, Suspense, useEffect } from "react";
import { useQuery } from "@tanstack/react-query";
import { Navigate, Route, Routes } from "react-router-dom";
import { AlertTriangleIcon } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Spinner } from "@/components/ui/spinner";
import { AuthPage } from "@/features/auth/AuthPage";
import { BookshelfPage } from "@/features/bookshelf/BookshelfPage";
import { createClient } from "@/shared/api/client";
import { errorMessage, scopeKey } from "@/shared/api/http";
import { AppShell } from "@/shared/components/AppShell";
import { useCurrentScope, useCurrentToken, useSessionStore } from "@/shared/stores/session";
import { useThemeStore } from "@/shared/stores/theme";

const NotesPage = lazy(() =>
  import("@/features/notes/NotesPage").then((m) => ({ default: m.NotesPage })),
);
const ChatPage = lazy(() =>
  import("@/features/chat/ChatPage").then((m) => ({ default: m.ChatPage })),
);
const LlmLogsPage = lazy(() =>
  import("@/features/logs/LlmLogsPage").then((m) => ({ default: m.LlmLogsPage })),
);

function RouteLoading() {
  return (
    <div className="flex min-h-60 flex-1 items-center justify-center gap-2 text-sm text-muted-foreground">
      <Spinner />
      <span>正在加载页面</span>
    </div>
  );
}

export function App() {
  const scope = useCurrentScope();
  const token = useCurrentToken();
  const epoch = useSessionStore((s) => s.epoch);
  const initTheme = useThemeStore((s) => s.init);

  useEffect(() => {
    initTheme();
  }, [initTheme]);

  const me = useQuery({
    queryKey: ["data", scopeKey(scope), token, "me"],
    queryFn: ({ signal }) => createClient(scope, token).me(signal),
    enabled: Boolean(token),
    retry: false,
  });

  if (!token) {
    return <AuthPage key={epoch} />;
  }

  const user = me.data;
  const userKey = user ? `${epoch}:${user.id}` : String(epoch);

  return (
    <AppShell username={user?.username}>
      {me.isPending ? (
        <div className="flex min-h-72 flex-1 items-center justify-center gap-2 text-sm text-muted-foreground">
          <Spinner />
          <span>正在读取账号</span>
        </div>
      ) : me.isError || !user ? (
        <Empty className="my-auto py-16">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <AlertTriangleIcon />
            </EmptyMedia>
            <EmptyTitle>账号校验失败</EmptyTitle>
            <EmptyDescription>{errorMessage(me.error)}</EmptyDescription>
          </EmptyHeader>
          <EmptyContent>
            <Button variant="outline" onClick={() => void me.refetch()}>
              重试
            </Button>
          </EmptyContent>
        </Empty>
      ) : (
        <Suspense fallback={<RouteLoading />}>
          <Routes>
            <Route
              path="/"
              element={<BookshelfPage key={userKey} username={user.username} userId={user.id} />}
            />
            <Route
              path="/entries/:entryId"
              element={<BookshelfPage key={userKey} username={user.username} userId={user.id} />}
            />
            <Route
              path="/notes"
              element={
                scope.version === "v2" ? (
                  <NotesPage key={userKey} userId={user.id} />
                ) : (
                  <Navigate to="/" replace />
                )
              }
            />
            <Route
              path="/chat"
              element={
                scope.version === "v2" ? (
                  <ChatPage key={userKey} userId={user.id} />
                ) : (
                  <Navigate to="/" replace />
                )
              }
            />
            <Route
              path="/chat/:sessionId"
              element={
                scope.version === "v2" ? (
                  <ChatPage key={userKey} userId={user.id} />
                ) : (
                  <Navigate to="/" replace />
                )
              }
            />
            <Route
              path="/logs"
              element={
                scope.version === "v2" ? (
                  <LlmLogsPage key={userKey} userId={user.id} />
                ) : (
                  <Navigate to="/" replace />
                )
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </Suspense>
      )}
    </AppShell>
  );
}
